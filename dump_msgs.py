# dump_msgs.py -- dump all MSG (STATUSTEXT) messages from a DataFlash .BIN
import sys
from pymavlink import mavutil

mlog = mavutil.mavlink_connection(sys.argv[1])
seen = set()
while True:
    m = mlog.recv_msg()
    if m is None:
        break
    if m.get_type() == "MSG":
        txt = m.Message.strip()
        if txt not in seen:
            seen.add(txt)
            print("MSG:", txt)
