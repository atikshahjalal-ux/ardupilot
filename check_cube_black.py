#!/usr/bin/env python3
"""Check Cube Black status via MAVLink — detects boot-looping and script loading."""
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

print("Connected. Listening for 15 seconds...")
print("(If the Cube Black is boot-looping, you'll see repeated boot messages)")
print("")

boot_count = 0
script_loaded = False
can_esr_started = False
last_boot_time = 0
t0 = time.time()
msg_count = 0

while time.time() - t0 < 15:
    try:
        m = master.recv_match(blocking=True, timeout=1)
        if m is None:
            continue
        msg_count += 1

        if m.get_type() == 'STATUSTEXT':
            txt = m.text.strip()
            # Detect boot messages
            if 'ArduPlane V' in txt:
                boot_count += 1
                last_boot_time = time.time() - t0
                print("[%.1fs] BOOT #%d: %s" % (last_boot_time, boot_count, txt))
            elif 'CAN-ESR' in txt:
                can_esr_started = True
                print("[%.1fs] CAN-ESR: %s" % (time.time() - t0, txt))
            elif 'Lua' in txt or 'script' in txt.lower():
                script_loaded = True
                print("[%.1fs] SCRIPT: %s" % (time.time() - t0, txt))
            elif 'PreArm' in txt:
                pass  # skip PreArm spam
            else:
                print("[%.1fs] MSG: %s" % (time.time() - t0, txt))

        elif m.get_type() == 'HEARTBEAT':
            pass  # skip heartbeat spam

    except Exception as e:
        print("recv error: %s" % e)
        break

print("")
print("=== SUMMARY ===")
print("Total messages: %d" % msg_count)
print("Boot count: %d" % boot_count)
print("Script loaded: %s" % script_loaded)
print("CAN-ESR started: %s" % can_esr_started)

if boot_count > 2:
    print("")
    print("*** BOOT-LOOPING DETECTED ***")
    print("The Cube Black rebooted %d times in 15 seconds." % boot_count)
    print("The scripting engine never initializes.")
elif can_esr_started:
    print("")
    print("*** SUCCESS ***")
    print("The CAN-ESR logger is running!")
elif script_loaded:
    print("")
    print("*** SCRIPT LOADED BUT CAN-ESR NOT STARTED ***")
    print("The script loaded but CAN:get_device() may have returned nil.")
else:
    print("")
    print("*** NO SCRIPT ACTIVITY ***")
    print("The scripting engine may not be initialized, or the script was not found.")
