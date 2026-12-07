#!/usr/bin/env python3
"""Check Cube Black MEMINFO for memory issues."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Listen for MEMINFO
print("Listening for MEMINFO...")
t0 = time.time()
meminfo = None

while time.time() - t0 < 10:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        if m.get_type() == 'MEMINFO':
            meminfo = m
            break
    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
if meminfo:
    print("=== MEMINFO ===")
    print("  Free heap: %d bytes" % meminfo.freemem)
    print("  Total heap: %d bytes" % (meminfo.freemem + meminfo.freemem32))
    print("  Free heap32: %d bytes" % meminfo.freemem32)
    print("")
    if meminfo.freemem < 10000:
        print("*** WARNING: Very low free heap (%d bytes) ***" % meminfo.freemem)
        print("The scripting engine may not have enough memory to initialize.")
    else:
        print("Free heap looks OK (%d bytes)" % meminfo.freemem)
else:
    print("No MEMINFO received")

# Check SCR_HEAP_SIZE
print("")
print("Requesting SCR_HEAP_SIZE...")
master.mav.param_request_read_send(master.target_system, master.target_component, b"SCR_HEAP_SIZE", -1)
m = master.recv_match(type='PARAM_VALUE', blocking=True, timeout=5)
if m:
    print("SCR_HEAP_SIZE = %d bytes" % m.param_value)
    if m.param_value < 65536:
        print("*** WARNING: SCR_HEAP_SIZE is very small (%d bytes) ***" % m.param_value)
        print("The script may not fit in the heap.")
else:
    print("No response")
