# AP_FLAKE8_CLEAN
# Diagnostic #2: STAK thread list + boot banner timestamps from Cube Black .BIN
import sys

from pymavlink import mavutil

path = sys.argv[1] if len(sys.argv) > 1 else "/mnt/e/Masters_Project_Thesis/Result data/Cube Black/00000001.BIN"

m = mavutil.mavlink_connection(path)
stak_names = {}
banner_times = []
msg_times = []
first_us = None
last_us = None

while True:
    msg = m.recv_match(blocking=False)
    if msg is None:
        break
    t = msg.get_type()
    tus = getattr(msg, 'TimeUS', None)
    if tus is not None:
        if first_us is None:
            first_us = tus
        last_us = tus
    if t == 'STAK':
        d = msg.to_dict()
        # STAK fields: Id, Name, Pri, StkFree, StkSize (names may vary)
        name = d.get('Name', None)
        if name is not None:
            if name not in stak_names:
                stak_names[name] = d
    elif t == 'MSG':
        if 'ArduPlane' in msg.Message or 'Scripting' in msg.Message or 'Lua' in msg.Message:
            banner_times.append((tus, msg.Message))

print("=== STAK thread names seen (with stack info from first sighting) ===")
for name, d in sorted(stak_names.items()):
    print(f"  {name!r}: {d}")

print()
print("=== Banner/Scripting MSG timestamps (TimeUS) ===")
for tus, txt in banner_times:
    print(f"  {tus:>14} us ({tus/1e6:8.3f}s): {txt!r}")

print()
if first_us is not None and last_us is not None:
    print(f"Log span: {(last_us - first_us)/1e6:.1f}s  (first={first_us}, last={last_us})")
