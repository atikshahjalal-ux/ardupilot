#!/usr/bin/env python3
"""Check parameters from a .BIN log file."""
from pymavlink import mavutil
import sys

if len(sys.argv) < 2:
    print("Usage: check_bin_params.py <log.BIN>")
    sys.exit(1)

m = mavutil.mavlink_connection(sys.argv[1])
params = {}
while True:
    msg = m.recv_match(type="PARAM_VALUE", blocking=False)
    if msg is None:
        break
    params[msg.param_id] = msg.param_value

check = ["SCR_ENABLE", "CAN_D1_PROTOCOL", "CAN_D2_PROTOCOL", "CAN_P1_DRIVER",
         "CAN_P2_DRIVER", "CAN_P1_BITRATE", "CAN_P2_BITRATE", "LOG_DISARMED",
         "LOG_BACKEND_TYPE", "SCR_DEBUG_OPTS"]
for p in check:
    if p in params:
        print("%s = %s" % (p, params[p]))
    else:
        print("%s: NOT FOUND" % p)
