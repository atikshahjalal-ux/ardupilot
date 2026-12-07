#!/usr/bin/env python3
"""Check Cube Black SYS_STATUS for scripting engine errors."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Listen for SYS_STATUS and STATUSTEXT
print("Listening for 20 seconds...")
t0 = time.time()
sys_status = None
statustext_msgs = []

while time.time() - t0 < 20:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue

        if m.get_type() == 'SYS_STATUS':
            sys_status = m
        elif m.get_type() == 'STATUSTEXT':
            statustext_msgs.append(m.text.strip())

    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== SYS_STATUS ===")
if sys_status:
    print("  Voltage: %.2f V" % (sys_status.voltage_battery / 1000.0))
    print("  Current: %.2f A" % (sys_status.current_battery / 100.0))
    print("  Battery remaining: %d%%" % sys_status.battery_remaining)
    print("  Drop rate: %d" % sys_status.drop_rate_comm)
    print("  Errors: %d" % sys_status.errors_comm)
    print("  Errors count1: %d" % sys_status.errors_count1)
    print("  Errors count2: %d" % sys_status.errors_count2)
    print("  Errors count3: %d" % sys_status.errors_count3)
    print("  Errors count4: %d" % sys_status.errors_count4)
else:
    print("  No SYS_STATUS received")

print("")
print("=== STATUSTEXT MESSAGES (%d) ===" % len(statustext_msgs))
for msg in statustext_msgs:
    print("  %s" % msg)

# Check for scripting-related messages
print("")
print("=== SCRIPTING STATUS ===")
scripting_msgs = [m for m in statustext_msgs if 'lua' in m.lower() or 'script' in m.lower() or 'CAN-ESR' in m or 'error' in m.lower() or 'fail' in m.lower()]
if scripting_msgs:
    print("Found %d scripting/error messages:" % len(scripting_msgs))
    for msg in scripting_msgs:
        print("  %s" % msg)
else:
    print("No scripting/error messages found.")
    print("")
    print("The scripting engine is enabled (SCR_ENABLE=1) but not initializing.")
    print("Possible causes:")
    print("1. Script has a syntax error (check with luac -p)")
    print("2. Scripting engine crashed during initialization")
    print("3. SD card not mounted or readable")
    print("4. Script not in /APM/scripts/ directory")
    print("")
    print("Try: Upload a simple test script to verify the scripting engine works:")
    print("  -- test.lua")
    print("  gcs:send_text(6, 'Lua test script loaded!')")
    print("  return")
