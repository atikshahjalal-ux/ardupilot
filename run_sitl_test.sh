#!/bin/bash
# run_sitl_test.sh -- self-contained SITL CAN-ESR logger test (fixed script).
# Uses hold_connection.py (robust pymavlink) to keep SITL booted.
# The DataFlash .bin persists on ext4 even if the WSL VM recycles.

set -u
ARDUPLANE=~/ardupilot/build/sitl/bin/arduplane
RUN=~/sitl_run
DEFAULTS=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/sitl_defaults.parm
INJECTOR=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/prbs31_injector.py
HOLDER=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/hold_connection.py

cd "$RUN"
pkill -f arduplane 2>/dev/null; sleep 1

echo "=== [1/4] starting SITL ==="
"$ARDUPLANE" --model plane --speedup 1 --defaults "$DEFAULTS" > "$RUN/sitl.log" 2>&1 &
SITL_PID=$!
for i in $(seq 1 20); do
  ss -tln 2>/dev/null | grep -q 5760 && break
  sleep 0.5
done
echo "SITL listening: $(ss -tln 2>/dev/null | grep 5760 || echo 'NOT LISTENING')"

echo "=== [2/4] holding connection (SITL boots, script loads) ==="
python3 "$HOLDER" 40 > "$RUN/hold.log" 2>&1 &
HOLD_PID=$!
sleep 10
echo "--- script load ---"
grep -i "CAN-ESR\|Lua\|script" "$RUN/sitl.log" | head -8

echo "=== [3/4] injecting PRBS31 for 25 s ==="
python3 "$INJECTOR" > "$RUN/injector.log" 2>&1 &
INJ_PID=$!
sleep 25
kill $INJ_PID 2>/dev/null
echo "injector: $(tail -1 "$RUN/injector.log")"

echo "=== [4/4] CAN-ESR heartbeat + logs ==="
grep -i "CAN-ESR" "$RUN/sitl.log" | head -12
kill $INJ_PID $HOLD_PID $SITL_PID 2>/dev/null; sleep 1
ls -la "$RUN"/logs/ 2>/dev/null | tail -4
echo "=== TEST COMPLETE ==="
