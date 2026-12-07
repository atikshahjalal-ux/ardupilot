#!/usr/bin/env python3
"""Dump ALL MSG messages from a .BIN log (no deduplication)."""
import sys
from pymavlink import mavutil

mlog = mavutil.mavlink_connection(sys.argv[1])
count = 0
while True:
    m = mlog.recv_msg()
    if m is None:
        break
    if m.get_type() == "MSG":
        txt = m.Message.strip()
        count += 1
        print("MSG[%d]: %s" % (count, txt))
print("Total MSG: %d" % count)
