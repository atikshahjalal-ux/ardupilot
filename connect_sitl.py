#!/usr/bin/env python3
"""Simple MAVLink connection holder for SITL testing."""
from pymavlink import mavutil
import time
import sys

DURATION = int(sys.argv[1]) if len(sys.argv) > 1 else 30

print('Connecting to tcp:127.0.0.1:5760...')
master = mavutil.mavlink_connection('tcp:127.0.0.1:5760', autoreconnect=True)
print('Connected, waiting for heartbeat...')
master.wait_heartbeat(timeout=10)
print('Heartbeat OK from sys=%u comp=%u' % (master.target_system, master.target_component))
print('Holding for %d seconds...' % DURATION)
t0 = time.time()
n = 0
while time.time() - t0 < DURATION:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is not None:
            n += 1
            if m.get_type() == 'STATUSTEXT':
                print('STATUSTEXT: %s' % m.text)
    except Exception as e:
        print('recv error: %s' % e)
        break
print('Done, %d messages received' % n)
