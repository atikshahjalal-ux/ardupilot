#!/usr/bin/env python3
"""Check if the Cube Black scripting engine is running and finding the script."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Check SCR_ENABLE
print("")
print("Checking SCR_ENABLE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_ENABLE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_ENABLE = %d" % m.param_value)
    if m.param_value != 1:
        print("*** SCR_ENABLE is not 1! Scripting is disabled. ***")
        sys.exit(1)
else:
    print("No response for SCR_ENABLE")
    sys.exit(1)

# Check SCR_DIR_DISABLE
print("")
print("Checking SCR_DIR_DISABLE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_DIR_DISABLE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_DIR_DISABLE = %d" % m.param_value)
    if m.param_value != 0:
        print("*** SCR_DIR_DISABLE is not 0! Script directories are disabled. ***")
        print("  Bit 0: ROMFS, Bit 1: SCRIPTS")
        print("  Value %d means: %s" % (m.param_value, "ROMFS disabled" if m.param_value & 1 else "ROMFS enabled"))
        print("  Value %d means: %s" % (m.param_value, "SCRIPTS disabled" if m.param_value & 2 else "SCRIPTS enabled"))
else:
    print("No response for SCR_DIR_DISABLE")

# Listen for any scripting-related messages
print("")
print("Listening for scripting messages (10 seconds)...")
t0 = time.time()
scripting_msgs = []

while time.time() - t0 < 10:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        if m.get_type() == 'STATUSTEXT':
            txt = m.text.strip()
            if 'lua' in txt.lower() or 'script' in txt.lower() or 'CAN-ESR' in txt:
                scripting_msgs.append(txt)
                print("  SCRIPTING: %s" % txt)
    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
if scripting_msgs:
    print("Found %d scripting messages" % len(scripting_msgs))
else:
    print("No scripting messages found.")
    print("")
    print("The scripting engine is enabled but not producing any output.")
    print("This could mean:")
    print("1. The script is not being found (check /APM/scripts/ directory)")
    print("2. The script has a syntax error (check with luac -p)")
    print("3. The scripting engine is crashing during initialization")
    print("")
    print("Try uploading a simple test script:")
    print("  -- test.lua")
    print("  gcs:send_text(6, 'Lua test script loaded!')")
    print("  return")
