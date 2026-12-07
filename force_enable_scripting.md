# Force-Enable Scripting in CubeBlack Build

## Problem
The scripting engine is compiled in (SCR_ENABLE parameter exists) but not starting. No Lua messages appear in the log.

## Solution: Force-enable scripting in hwdef.dat

Add this line to `libraries/AP_HAL_ChibiOS/hwdef/CubeBlack/hwdef.dat`:

```
define AP_SCRIPTING_ENABLED 1
```

This forces AP_SCRIPTING_ENABLED to 1 regardless of HAL_PROGRAM_SIZE_LIMIT_KB.

## Rebuild Steps (in WSL)

```bash
cd ~/ardupilot
./waf configure --board CubeBlack
./waf plane
```

The new firmware will be at `~/ardupilot/build/CubeBlack/bin/arduplane.apj`.

## Flash and Test

1. Flash the new .apj to the Cube Black via Mission Planner
2. Upload test.lua to /APM/scripts/ on the SD card
3. Power cycle the Cube Black
4. Check for "Lua test script loaded!" in Mission Planner Messages

## If Still No Lua Messages

The issue is likely a runtime crash in the scripting thread. Possible causes:

1. **Stack overflow** — SCRIPTING_STACK_SIZE is 17KB, which might not be enough
2. **Lua VM crash** — The lua_scripts constructor might be crashing
3. **C++ patch bug** — The CAN ESR patch might be causing a crash

## Debug Steps

1. **Check if the scripting thread is running:**
   - Look for "Scripting" thread in the thread list
   - Use a debugger to check if the thread is alive

2. **Add debug output to AP_Scripting::init():**
   ```cpp
   void AP_Scripting::init(void) {
       GCS_SEND_TEXT(MAV_SEVERITY_INFO, "Scripting: init called, _enable=%d", _enable);
       if (!_enable) {
           return;
       }
       // ...
   }
   ```

3. **Add debug output to AP_Scripting::thread():**
   ```cpp
   void AP_Scripting::thread(void) {
       GCS_SEND_TEXT(MAV_SEVERITY_INFO, "Scripting: thread started");
       while (true) {
           // ...
       }
   }
   ```

4. **Check for stack overflow:**
   - Increase SCRIPTING_STACK_SIZE to 32KB
   - Add stack canary checking

## Alternative: Use SITL for Development

Since SITL works perfectly, you can develop and test the Lua script in SITL, then deploy to hardware once the scripting issue is resolved.

## L431 Connection Verification

With CAN_D1_PROTOCOL=10, DroneCAN is NOT running. To verify the L431 is connected:

1. **Once scripting works**, the Lua script will receive CAN frames via `driver:read_frame()`
2. **Use SLCAN** — Connect a CAN bus analyzer to the second USB port
3. **Check TEC/REC values** — If the L431 is transmitting, TEC/REC should stay at 0 (clean bus)

The L431 not being discovered by Mission Planner is EXPECTED behavior with CAN_D1_PROTOCOL=10.
