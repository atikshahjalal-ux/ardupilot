#!/usr/bin/env python3
"""Fix SCR_HEAP_SIZE on Cube Black - reduce from 66560 to 16384 bytes."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Read current SCR_HEAP_SIZE
print("\nReading current SCR_HEAP_SIZE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_HEAP_SIZE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("Current SCR_HEAP_SIZE = %d bytes" % m.param_value)
else:
    print("Failed to read SCR_HEAP_SIZE")
    sys.exit(1)

# Set new SCR_HEAP_SIZE
NEW_HEAP = 16384  # 16KB - safe for 30KB free heap
print("\nSetting SCR_HEAP_SIZE to %d bytes..." % NEW_HEAP)
master.mav.param_set_send(master.target_system, master.target_component, b"SCR_HEAP_SIZE", NEW_HEAP, mavutil.mavlink.MAV_PARAM_TYPE_UINT32)

# Verify the change
time.sleep(0.5)
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_HEAP_SIZE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("New SCR_HEAP_SIZE = %d bytes" % m.param_value)
    if m.param_value == NEW_HEAP:
        print("SUCCESS: SCR_HEAP_SIZE changed to %d" % NEW_HEAP)
    else:
        print("WARNING: SCR_HEAP_SIZE is %d, expected %d" % (m.param_value, NEW_HEAP))
else:
    print("Failed to verify SCR_HEAP_SIZE")

# Send reboot command
print("\nSending reboot command...")
print("The Cube Black will reboot in 3 seconds...")
print("After reboot, check for Lua messages in Mission Planner.")
master.mav.command_long_send(master.target_system, master.target_component,
    mavutil.mavlink.MAV_CMD_PREFLIGHT_REBOOT_SHUTDOWN, 0,
    1, 0, 0, 0, 0, 0, 0)  # param1=1 means reboot autopilot

print("\nReboot command sent. Waiting 5 seconds for reboot...")
time.sleep(5)
print("Done. Check Mission Planner for Lua messages after reboot.")
