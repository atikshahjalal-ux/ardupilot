#!/bin/bash
# run_sitl_test_v2.sh — SITL CAN-ESR logger test with proper connection handling
set -u

ARDUPLANE=~/ardupilot/build/sitl/bin/arduplane
RUN=~/sitl_run
DEFAULTS=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/sitl_defaults.parm
INJECTOR=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/prbs31_injector.py
CONNECT=/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot/connect_sitl.py

cd "$RUN"
pkill -f arduplane 2>/dev/null || true
sleep 1

echo "=== [1/5] Starting SITL ==="
"$ARDUPLANE" --model plane --speedup 1 --defaults "$DEFAULTS" > "$RUN/sitl.log" 2>&1 &
SITL_PID=$!
echo "SITL PID: $SITL_PID"

# Wait for SITL to listen
for i in $(seq 1 30); do
    if ss -tln 2>/dev/null | grep -q 5760; then
        echo "SITL listening on 5760"
        break
    fi
    sleep 0.5
done

echo "=== [2/5] Connecting MAVLink (triggers boot + script load) ==="
python3 "$CONNECT" 45 > "$RUN/connect.log" 2>&1 &
CONN_PID=$!
echo "Connection PID: $CONN_PID"

# Wait for script to load (check for Lua messages in SITL log)
echo "Waiting for script to load..."
for i in $(seq 1 20); do
    if grep -q "CAN-ESR" "$RUN/sitl.log" 2>/dev/null; then
        echo "Script loaded!"
        break
    fi
    sleep 1
done

echo "=== [3/5] SITL log (Lua/script messages) ==="
grep -i "CAN-ESR\|Lua\|script\|error\|nil" "$RUN/sitl.log" 2>/dev/null || echo "(no Lua messages yet)"

echo "=== [4/5] Injecting PRBS31 for 20 seconds ==="
python3 "$INJECTOR" > "$RUN/injector.log" 2>&1 &
INJ_PID=$!
echo "Injector PID: $INJ_PID"
sleep 20
kill $INJ_PID 2>/dev/null || true
echo "Injector stopped"

echo "=== [5/5] Checking results ==="
echo "--- SITL log (CAN-ESR) ---"
grep -i "CAN-ESR" "$RUN/sitl.log" 2>/dev/null || echo "(no CAN-ESR messages)"
echo "--- Connect log ---"
cat "$RUN/connect.log" 2>/dev/null | head -20
echo "--- Latest .BIN ---"
ls -la "$RUN"/logs/*.BIN 2>/dev/null | tail -3

# Cleanup
kill $CONN_PID $SITL_PID 2>/dev/null || true
sleep 1
echo "=== TEST COMPLETE ==="
