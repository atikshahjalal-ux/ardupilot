#!/usr/bin/env python3
"""Send a command to the Cube Black and check the response."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
try:
    master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
except Exception as e:
    print("FATAL: Cannot open %s: %s" % (PORT, e))
    sys.exit(1)

print("Connected. Waiting for heartbeat...")
master.wait_heartbeat(timeout=10)
print("Heartbeat OK from sys=%u comp=%u" % (master.target_system, master.target_component))

# Request parameters
print("")
print("Requesting parameters...")
master.mav.param_request_list_send(master.target_system, master.target_component)

t0 = time.time()
params = {}
while time.time() - t0 < 10:
    m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=1)
    if m is not None:
        params[m.param_id] = m.param_value

print("Received %d parameters" % len(params))

# Check key parameters
check = ["SCR_ENABLE", "CAN_D1_PROTOCOL", "CAN_P1_DRIVER", "CAN_P1_BITRATE", "LOG_DISARMED"]
print("")
print("Key parameters:")
for p in check:
    if p in params:
        print("  %s = %s" % (p, params[p]))
    else:
        print("  %s: NOT FOUND" % p)

# Check if scripting is running by looking at SCR_ENABLE
if "SCR_ENABLE" in params and params["SCR_ENABLE"] == 1.0:
    print("")
    print("SCR_ENABLE=1, scripting should be enabled.")
    print("But no STATUSTEXT messages received — the scripting engine may not be initializing.")
    print("")
    print("Possible causes:")
    print("1. Script not on SD card at /APM/scripts/can_esr_logger.lua")
    print("2. Script has a syntax error")
    print("3. Scripting engine crashed during initialization")
    print("4. SD card not mounted or readable")
