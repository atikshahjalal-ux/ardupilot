#!/usr/bin/env python3
"""Check message types in a .BIN log file."""
from pymavlink import mavutil
import sys

if len(sys.argv) < 2:
    print("Usage: check_bin_types.py <log.BIN>")
    sys.exit(1)

m = mavutil.mavlink_connection(sys.argv[1])
msg_types = {}
while True:
    msg = m.recv_match(blocking=False)
    if msg is None:
        break
    t = msg.get_type()
    msg_types[t] = msg_types.get(t, 0) + 1

print("Message types in log (count):")
for t in sorted(msg_types.keys()):
    print("  %s: %d" % (t, msg_types[t]))
