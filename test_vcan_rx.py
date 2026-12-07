#!/usr/bin/env python3
"""Test receiver for vcan0 — verifies frames are being sent."""
import can
import time
import sys

bus = can.interface.Bus(channel="vcan0", interface="socketcan")
print("Listening on vcan0 for 5 seconds...")
count = 0
t0 = time.time()
while time.time() - t0 < 5:
    msg = bus.recv(timeout=1)
    if msg:
        count += 1
        if count <= 3:
            print("Frame: id=0x%03X dlc=%d data=%s" % (msg.arbitration_id, msg.dlc, msg.data.hex()))
print("Received %d frames in 5s" % count)
sys.exit(0 if count > 0 else 1)
