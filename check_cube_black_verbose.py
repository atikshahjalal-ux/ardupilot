#!/usr/bin/env python3
"""Verbose Cube Black status check — shows ALL STATUSTEXT messages."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
try:
    master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
except Exception as e:
    print("FATAL: Cannot open %s: %s" % (PORT, e))
    sys.exit(1)

print("Connected. Listening for 20 seconds...")
print("")

t0 = time.time()
msg_count = 0
statustext_count = 0

while time.time() - t0 < 20:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        msg_count += 1

        if m.get_type() == 'STATUSTEXT':
            statustext_count += 1
            txt = m.text.strip()
            print("[%.1fs] %s" % (time.time() - t0, txt))

    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== SUMMARY ===")
print("Total messages: %d" % msg_count)
print("STATUSTEXT messages: %d" % statustext_count)
