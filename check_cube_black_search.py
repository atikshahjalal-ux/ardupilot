#!/usr/bin/env python3
"""Search for SCR and LOG parameters on the Cube Black."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

print("Requesting all parameters...")
master.mav.param_request_list_send(master.target_system, master.target_component)

t0 = time.time()
params = {}
while time.time() - t0 < 15:
    m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=1)
    if m is not None:
        params[m.param_id] = m.param_value

print("Received %d parameters" % len(params))

# Search for SCR and LOG parameters
print("")
print("SCR parameters:")
for p in sorted(params.keys()):
    if "SCR" in p:
        print("  %s = %s" % (p, params[p]))

print("")
print("LOG parameters:")
for p in sorted(params.keys()):
    if "LOG" in p:
        print("  %s = %s" % (p, params[p]))

print("")
print("CAN parameters:")
for p in sorted(params.keys()):
    if "CAN" in p:
        print("  %s = %s" % (p, params[p]))
