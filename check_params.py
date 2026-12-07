# check_params.py -- read param values from a DataFlash .BIN
import sys
from pymavlink import mavutil

WANT = ("SCR_ENABLE", "CAN_P1_DRIVER", "CAN_P1_BITRATE",
        "LOG_DISARMED", "CAN_D1_PROTOCOL")

mlog = mavutil.mavlink_connection(sys.argv[1])
found = {}
while True:
    m = mlog.recv_msg()
    if m is None:
        break
    if m.get_type() == "PARM" and m.Name in WANT:
        found[m.Name] = m.Value
print("PARAM VALUES:", found)
