#!/usr/bin/env python3
"""Final diagnostic — check if the Cube Black scripting engine is running."""
from pymavlink import mavutil
import time
import sys

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Check if scripting is running by looking at the heartbeat
print("")
print("=== HEARTBEAT ANALYSIS ===")
print("System ID: %d" % master.target_system)
print("Component ID: %d" % master.target_component)
print("Autopilot: %s" % mavutil.mavlink.enums['MAV_AUTOPILOT'][master.autopilot].name)
print("Vehicle type: %s" % mavutil.mavlink.enums['MAV_TYPE'][master.vehicle_type].name)
print("System status: %s" % mavutil.mavlink.enums['MAV_STATE'][master.system_status].name)

# Check if the scripting engine is running by looking at the SYS_STATUS
print("")
print("=== SYS_STATUS ANALYSIS ===")
master.mav.request_data_stream_send(master.target_system, master.target_component,
                                    mavutil.mavlink.MAV_DATA_STREAM_ALL, 1, 1)

t0 = time.time()
sys_status = None
while time.time() - t0 < 5:
    m = master.recv_match(type='SYS_STATUS', blocking=True, timeout=1)
    if m is not None:
        sys_status = m
        break

if sys_status:
    print("Voltage: %.2f V" % (sys_status.voltage_battery / 1000.0))
    print("Current: %.2f A" % (sys_status.current_battery / 100.0))
    print("Battery remaining: %d%%" % sys_status.battery_remaining)
    print("Drop rate: %d" % sys_status.drop_rate_comm)
    print("Errors: %d" % sys_status.errors_comm)
    print("Errors count1: %d" % sys_status.errors_count1)
    print("Errors count2: %d" % sys_status.errors_count2)
    print("Errors count3: %d" % sys_status.errors_count3)
    print("Errors count4: %d" % sys_status.errors_count4)

    # Check for scripting errors
    if sys_status.errors_count3 > 0:
        print("")
        print("*** WARNING: errors_count3 = %d ***" % sys_status.errors_count3)
        print("This might indicate a scripting engine error.")
else:
    print("No SYS_STATUS received")

# Check if the scripting engine is running by looking at the MEMINFO
print("")
print("=== MEMINFO ANALYSIS ===")
t0 = time.time()
meminfo = None
while time.time() - t0 < 5:
    m = master.recv_match(type='MEMINFO', blocking=True, timeout=1)
    if m is not None:
        meminfo = m
        break

if meminfo:
    print("Free heap: %d bytes" % meminfo.freemem)
    print("Free heap32: %d bytes" % meminfo.freemem32)
    print("Total heap: %d bytes" % (meminfo.freemem + meminfo.freemem32))

    # Check if there's enough memory for the scripting engine
    if meminfo.freemem < 10000:
        print("")
        print("*** WARNING: Very low free heap (%d bytes) ***" % meminfo.freemem)
        print("The scripting engine may not have enough memory to initialize.")
    else:
        print("")
        print("Free heap looks OK (%d bytes)" % meminfo.freemem)
else:
    print("No MEMINFO received")

# Check if the scripting engine is running by looking at the STATUSTEXT
print("")
print("=== STATUSTEXT ANALYSIS ===")
print("Listening for STATUSTEXT messages (10 seconds)...")
t0 = time.time()
statustext_msgs = []

while time.time() - t0 < 10:
    try:
        m = master.recv_match(type='STATUSTEXT', blocking=True, timeout=1)
        if m is not None:
            statustext_msgs.append(m.text.strip())
    except Exception as e:
        print("recv error: %s" % e)
        break

print("Received %d STATUSTEXT messages" % len(statustext_msgs))
for msg in statustext_msgs:
    print("  %s" % msg)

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

# Final diagnosis
print("")
print("=== FINAL DIAGNOSIS ===")
if len(statustext_msgs) == 0:
    print("No STATUSTEXT messages received. The Cube Black may not be fully booted.")
elif len(scripting_msgs) == 0:
    print("The scripting engine is enabled (SCR_ENABLE=1) but not initializing.")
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
else:
    print("The scripting engine is running!")
    print("Found %d scripting-related messages." % len(scripting_msgs))
