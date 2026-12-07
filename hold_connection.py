# hold_connection.py -- hold a MAVLink connection to SITL open so it boots fully.
# Robust against transient TCP EOF: reconnects and keeps reading.
from pymavlink import mavutil
import time
import sys

DURATION = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0

def connect():
    return mavutil.mavlink_connection("tcp:127.0.0.1:5760", autoreconnect=True)

master = connect()
print("connected, holding for %.0f s ..." % DURATION)
t0 = time.time()
n = 0
while time.time() - t0 < DURATION:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is not None:
            n += 1
            if n == 1:
                print("first msg:", m.get_type())
    except Exception as e:
        print("recv error:", e, "-> reconnecting")
        try:
            master = connect()
        except Exception as e2:
            print("reconnect failed:", e2)
            time.sleep(1)
print("held OK, %d messages received" % n)
