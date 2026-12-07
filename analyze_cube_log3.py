# AP_FLAKE8_CLEAN
# Diagnostic #3: does the 'Scripting' thread persist in STAK across the whole log?
import sys

from pymavlink import mavutil

path = sys.argv[1] if len(sys.argv) > 1 else "/mnt/e/Masters_Project_Thesis/Result data/Cube Black/00000001.BIN"

m = mavutil.mavlink_connection(path)
scripting_sightings = []
all_stak_times = []

while True:
    msg = m.recv_match(blocking=False)
    if msg is None:
        break
    if msg.get_type() == 'STAK':
        tus = msg.TimeUS
        all_stak_times.append(tus)
        if msg.Name == 'Scripting':
            scripting_sightings.append((tus, msg.Free, msg.Total))

print(f"Total STAK messages: {len(all_stak_times)}")
print(f"'Scripting' thread sightings: {len(scripting_sightings)}")
if scripting_sightings:
    print(f"  first: {scripting_sightings[0][0]/1e6:.1f}s  last: {scripting_sightings[-1][0]/1e6:.1f}s")
    frees = [s[1] for s in scripting_sightings]
    print(f"  stack free min/max: {min(frees)}/{max(frees)} of {scripting_sightings[0][2]}")
    # print a few samples spread over time
    for s in scripting_sightings[:3] + scripting_sightings[-3:]:
        print(f"    t={s[0]/1e6:8.1f}s free={s[1]} total={s[2]}")
if all_stak_times:
    print(f"STAK time range: {min(all_stak_times)/1e6:.1f}s .. {max(all_stak_times)/1e6:.1f}s")
