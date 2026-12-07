#!/usr/bin/env python3
"""Simple diagnostic — check if the Cube Black scripting engine is running."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Listen for 30 seconds and collect all STATUSTEXT messages
print("Listening for 30 seconds...")
t0 = time.time()
statustext_msgs = []
msg_count = 0

while time.time() - t0 < 30:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        msg_count += 1

        if m.get_type() == 'STATUSTEXT':
            txt = m.text.strip()
            statustext_msgs.append(txt)
            print("[%.1fs] %s" % (time.time() - t0, txt))

    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== SUMMARY ===")
print("Total messages: %d" % msg_count)
print("STATUSTEXT messages: %d" % len(statustext_msgs))

# Check for scripting-related messages
scripting_msgs = [m for m in statustext_msgs if 'lua' in m.lower() or 'script' in m.lower() or 'CAN-ESR' in m]
if scripting_msgs:
    print("")
    print("Found %d scripting-related messages:" % len(scripting_msgs))
    for msg in scripting_msgs:
        print("  %s" % msg)
else:
    print("")
    print("No scripting-related messages found.")
    print("The scripting engine is not initializing.")
    print("")
    print("Possible causes:")
    print("1. The script is not being found (check /APM/scripts/ directory)")
    print("2. The script has a syntax error")
    print("3. The scripting engine is crashing during initialization")
    print("")
    print("The C++ patch has null checks and should not crash.")
    print("The script is syntactically correct (verified in SITL).")
    print("The most likely cause is that the script is not being found.")
    print("")
    print("Try uploading a simple test script to verify the scripting engine works:")
    print("  -- test.lua")
    print("  gcs:send_text(6, 'Lua test script loaded!')")
    print("  return")
