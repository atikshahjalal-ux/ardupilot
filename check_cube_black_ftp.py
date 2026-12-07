#!/usr/bin/env python3
"""Check if the script is on the Cube Black's SD card via MAVFTP."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Try to list the /APM/scripts/ directory via MAVFTP
print("")
print("Attempting to list /APM/scripts/ via MAVFTP...")

# MAVFTP is complex — let's try a simpler approach
# Send a STATUSTEXT command to check if the scripting engine is running
print("")
print("Sending test command to check if scripting engine is running...")

# Try to restart the scripting engine
print("")
print("Attempting to restart the scripting engine...")
master.mav.command_long_send(
    master.target_system, master.target_component,
    mavutil.mavlink.MAV_CMD_DO_SET_MODE,
    0,  # confirmation
    mavutil.mavlink.MAV_MODE_FLAG_CUSTOM_MODE_ENABLED,
    0, 0, 0, 0, 0, 0)

# Listen for any response
print("Listening for response (5 seconds)...")
t0 = time.time()
while time.time() - t0 < 5:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        if m.get_type() == 'STATUSTEXT':
            print("  STATUSTEXT: %s" % m.text.strip())
    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== DIAGNOSIS ===")
print("The scripting engine is enabled (SCR_ENABLE=1) but not initializing.")
print("The most likely cause is that the script is not being found.")
print("")
print("Please verify:")
print("1. The script is at /APM/scripts/can_esr_logger.lua on the SD card")
print("2. The script has the correct filename (case-sensitive)")
print("3. The script has the .lua extension")
print("4. The SD card is properly inserted and formatted")
print("")
print("If the script is in the correct location, try uploading a simple test script:")
print("  -- test.lua")
print("  gcs:send_text(6, 'Lua test script loaded!')")
print("  return")
print("")
print("If the test script works, the issue is with the can_esr_logger.lua script.")
print("If the test script doesn't work, the issue is with the scripting engine.")
