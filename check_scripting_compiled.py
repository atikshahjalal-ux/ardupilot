#!/usr/bin/env python3
"""Check if scripting is actually compiled into the Cube Black firmware."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Check if SCR_ENABLE parameter exists
print("\nChecking if SCR_ENABLE parameter exists...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_ENABLE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_ENABLE = %d" % m.param_value)
    print("Scripting IS compiled in (parameter exists)")
else:
    print("SCR_ENABLE parameter NOT found")
    print("Scripting is NOT compiled in!")

# Check SCR_HEAP_SIZE
print("\nChecking SCR_HEAP_SIZE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_HEAP_SIZE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_HEAP_SIZE = %d bytes" % m.param_value)
else:
    print("SCR_HEAP_SIZE parameter NOT found")

# Check SCR_DIR_DISABLE
print("\nChecking SCR_DIR_DISABLE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_DIR_DISABLE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_DIR_DISABLE = %d" % m.param_value)
    if m.param_value & 2:
        print("WARNING: /APM/scripts/ directory is DISABLED!")
    else:
        print("/APM/scripts/ directory is enabled")
else:
    print("SCR_DIR_DISABLE parameter NOT found")

# Check all SCR_ parameters
print("\nRequesting all SCR_ parameters...")
master.mav.param_request_list_send(master.target_system, master.target_component)
t0 = time.time()
scr_params = {}
while time.time() - t0 < 10:
    m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=1)
    if m is None:
        continue
    name = m.param_id
    if name.startswith('SCR_'):
        scr_params[name] = m.param_value

print("\nAll SCR_ parameters:")
for name, value in sorted(scr_params.items()):
    print("  %s = %s" % (name, value))

if not scr_params:
    print("  No SCR_ parameters found!")
    print("  This confirms scripting is NOT compiled in.")
