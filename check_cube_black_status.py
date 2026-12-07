#!/usr/bin/env python3
"""Check Cube Black system status — look for scripting engine initialization."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Listen for 30 seconds and collect all message types
print("Listening for 30 seconds...")
t0 = time.time()
msg_types = {}
statustext_msgs = []

while time.time() - t0 < 30:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        t = m.get_type()
        msg_types[t] = msg_types.get(t, 0) + 1

        if t == 'STATUSTEXT':
            statustext_msgs.append(m.text.strip())

    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== MESSAGE TYPES ===")
for t in sorted(msg_types.keys()):
    print("  %s: %d" % (t, msg_types[t]))

print("")
print("=== STATUSTEXT MESSAGES (%d) ===" % len(statustext_msgs))
for msg in statustext_msgs:
    print("  %s" % msg)

# Check for scripting-related messages
print("")
print("=== SCRIPTING STATUS ===")
scripting_msgs = [m for m in statustext_msgs if 'lua' in m.lower() or 'script' in m.lower() or 'CAN-ESR' in m]
if scripting_msgs:
    print("Found %d scripting-related messages:" % len(scripting_msgs))
    for msg in scripting_msgs:
        print("  %s" % msg)
else:
    print("No scripting-related messages found.")
    print("The scripting engine may not be initializing.")
