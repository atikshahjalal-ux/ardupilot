# CAN EMI Test Platform — Handoff Prompt (v3)

## Project Goal
3-node CAN EMI test platform:
- **L431 (Matek CAN node)** = PRBS31 transmitter — **COMPLETE & WORKING**
- **Cube Black (Pixhawk F427)** = receiver that logs bxCAN error registers (TEC/REC/LEC/bus-state) per frame to SD-card DataFlash
- **Approach**: C++ patch exposing bxCAN ESR to Lua → Lua script logging per-frame → Python parser to CSV

## What's DONE & VERIFIED

### SITL (Software In The Loop) — ✅ FULLY WORKING
- C++ patch compiles for both SITL (x86) and CubeBlack (ARM) HALs
- Lua bindings present: `scripting:get_tec/get_rec/get_lec/get_bus_state`
- Lua script `can_esr_logger.lua` runs correctly in SITL:
  - `CAN:get_device(25)` returns valid handle
  - Receives PRBS31 frames from vcan0
  - Logs per-frame CANF + 1 Hz CANS to DataFlash .bin
  - **Verified: 19,839 CANF rows + 23 CANS rows**
  - TEC/REC/LEC/ST = 0 (expected — no bxCAN silicon in SITL)

### Bugs Already Fixed
1. **CAN_D1_PROTOCOL=10** (Scripting), NOT 1 (DroneCAN) — Protocol 10 = Scripting
2. **SIM_CAN_TYPE1=2** (SocketCAN) — SITL CAN transport must be SocketCAN to bind to vcan0
3. **Duplicate TimeUS label** — `logger:write()` auto-prepends TimeUS; removed from label strings
4. **CRLF line endings** — All scripts fixed to LF
5. **pymavlink installed in WSL** (Python 3.14, user-level install)

## Current Blocker: Cube Black Hardware — ❌ SCRIPTING NOT STARTING

### What's Confirmed Working on Hardware
- Cube Black boots stably — no boot-looping (verified via COM6)
- All parameters correct: SCR_ENABLE=1, CAN_D1_PROTOCOL=10, CAN_P1_DRIVER=1, CAN_P1_BITRATE=1000000, LOG_DISARMED=1
- Putty shows TEC=0, REC=0 when CAN cable plugged in — CAN driver IS alive, ESR reads work
- Memory OK — 30KB free heap, SCR_HEAP_SIZE reduced to 16384
- C++ patch has null checks (`if (can_ == nullptr) return 0;`)
- Script IS on SD card at `/APM/scripts/can_esr_logger.lua` (confirmed via MAVFTP)

### What's NOT Working
- **Scripting engine not initializing** — NO Lua-related STATUSTEXT messages in the log
- **Even simplest test.lua fails** — `gcs:send_text(6, "Lua test script loaded!")` produces NO output
- **Silent failure** — No error messages at all (not even "Scripting: failed to start" or "Unable to allocate memory")

### Diagnostic Results (from COM6 connection)
| Check | Result | Interpretation |
|-------|--------|----------------|
| SCR_ENABLE parameter exists | Yes (=1) | Scripting IS compiled in |
| SCR_HEAP_SIZE | 16384 (reduced from 66560) | Memory fix applied |
| SCR_DIR_DISABLE | 0 | Scripts directory enabled |
| scripting.init() called | Yes (in AP_Vehicle.cpp) | Init IS called |
| Lua messages in log | **None** | **Scripting not starting** |
| Error messages | **None** | **Silent failure** |

### Root Cause Analysis
The scripting engine IS compiled in and IS being initialized, but failing silently. The code has error messages for every failure path:
- Thread creation failure → "Scripting: failed to start"
- Memory allocation failure → "Scripting: Unable to allocate memory"
- Lua VM death → "Scripting: stopped"

**None of these messages appear**, which means the scripting thread is either:
1. Not being created (but no error message)
2. Crashing before it can send any messages
3. Messages are being sent but not received

### Memory Issue (Partially Ruled Out)
- **SCR_HEAP_SIZE was 66560** (65KB) > total heap 60768 (60KB) — this WAS a problem
- **Reduced to 16384** (16KB) — should fit in 30KB free heap
- **But scripting still doesn't start** — memory is NOT the only issue

## Immediate Next Steps

### Step 1: Force-enable scripting in build
Add to `libraries/AP_HAL_ChibiOS/hwdef/CubeBlack/hwdef.dat`:
```
define AP_SCRIPTING_ENABLED 1
```

### Step 2: Rebuild
```bash
cd ~/ardupilot
./waf configure --board CubeBlack
./waf plane
```

### Step 3: Flash & test with test.lua
Upload `test.lua` to SD card, power cycle, check for "Lua test script loaded!" in Mission Planner.

### Step 4: If test.lua works, deploy can_esr_logger.lua
Full logging should work once scripting is enabled.

### Step 5: If still no Lua messages, add debug output
Add to `AP_Scripting::init()`:
```cpp
GCS_SEND_TEXT(MAV_SEVERITY_INFO, "Scripting: init called, _enable=%d", _enable);
```

Add to `AP_Scripting::thread()`:
```cpp
GCS_SEND_TEXT(MAV_SEVERITY_INFO, "Scripting: thread started");
```

## Key Files & Locations
- **Windows repo**: `e:\Masters_Project_Thesis\Coding_Project\ardupilot`
- **WSL native copy**: `~/ardupilot`
- **SITL binary**: `~/ardupilot/build/sitl/bin/arduplane`
- **CubeBlack binary**: `~/ardupilot/build/CubeBlack/bin/arduplane.apj`
- **Lua script (FIXED)**: `ArduPlane/scripts/can_esr_logger.lua`
- **Lua scripts (user's copy)**: `E:\Masters_Project_Thesis\Coding_Project\Pixhawk_logging_scripts\`
- **Cube Black log**: `E:\Masters_Project_Thesis\Result data\Cube Black\00000001.BIN`
- **Test helpers**: `prbs31_injector.py`, `connect_sitl.py`, `dump_msgs.py`, `dump_all_msgs.py`, `parse_can_esr_logs.py`
- **SITL run dir**: `~/sitl_run`
- **Block diagrams**: `diagram_sitl_boot_flow.png`, `diagram_hardware_broken_flow.png`
- **Hardware guide**: `HARDWARE_EXPERIMENT_GUIDE.md`
- **Force-enable guide**: `force_enable_scripting.md`

## Environment Gotchas
- **WSL VM recycles every ~2 min** — persistent foreground sessions, `-j2` for builds
- **pymavlink TCP to SITL is flaky** — use `connect_sitl.py`
- **CRLF line endings break everything** — use `tr -d '\r'`
- **MAVFTP API has complex signature** — use Mission Planner for file uploads
- **Python 3.14 in WSL requires `--break-system-packages`** for pip installs

## Parameter Reference
| Parameter | Value | Notes |
|-----------|-------|-------|
| SCR_ENABLE | 1 | Lua scripting |
| SCR_HEAP_SIZE | 16384 | Reduced from 66560 |
| SCR_DIR_DISABLE | 0 | Scripts directory enabled |
| CAN_P1_DRIVER | 1 | CAN1 enabled |
| CAN_P1_BITRATE | 1000000 | 1 Mbps |
| CAN_D1_PROTOCOL | 10 | Scripting (NOT 1=DroneCAN) |
| CAN_D2_PROTOCOL | 10 | Scripting (for CAN2, optional) |
| LOG_DISARMED | 1 | Log when disarmed |
| SIM_CAN_TYPE1 | 2 | SocketCAN (SITL only) |

## CAN Protocol Values (CRITICAL)
- 0=Disabled, 1=DroneCAN, 10=Scripting, 12=Scripting2

## L431 Connection Question
**Q: With CAN_D1_PROTOCOL=10, how do I know the L431 is connected?**

**A:** DroneCAN is NOT running with protocol=10. The L431 won't be discovered by Mission Planner. To verify connection:
1. **Once scripting works**, the Lua script receives CAN frames via `driver:read_frame()`
2. **Use SLCAN** — Cube Black has `HAL_OTG2_PROTOCOL = SerialProtocol_SLCAN` in hwdef.dat
3. **Check TEC/REC values** — If L431 is transmitting, TEC/REC should stay at 0 (clean bus)

The L431 not being discovered is **EXPECTED behavior** with CAN_D1_PROTOCOL=10.

## Two Block Diagrams Generated
1. **diagram_sitl_boot_flow.png** — SITL boot-to-ESR flow (working path, all green)
2. **diagram_hardware_broken_flow.png** — Custom ArduPilot flow (broken path, red gap at scripting init)

Both saved in repo root.

## Start Here
**The scripting engine is compiled in but not starting. Force-enable AP_SCRIPTING_ENABLED in hwdef.dat, rebuild, and test with test.lua. If still no Lua messages, add debug output to AP_Scripting::init() and thread() to diagnose the silent failure.**
