# AP_FLAKE8_CLEAN
# One-off diagnostic: dump MSG/PARM/VER/FMT info from a Cube Black DataFlash .BIN
import sys

from pymavlink import mavutil

path = sys.argv[1] if len(sys.argv) > 1 else "/mnt/e/Masters_Project_Thesis/Result data/Cube Black/00000001.BIN"

m = mavutil.mavlink_connection(path)
msgs = {}
parms = {}
msg_texts = []
ver = None
fmt_names = {}

while True:
    msg = m.recv_match(blocking=False)
    if msg is None:
        break
    t = msg.get_type()
    msgs[t] = msgs.get(t, 0) + 1
    if t == 'MSG':
        msg_texts.append(msg.Message)
    elif t == 'PARM':
        parms[msg.Name] = msg.Value
    elif t == 'VER':
        ver = msg
    elif t == 'FMT':
        fmt_names[msg.Type] = msg.Name

print("=== Message type counts (top 25) ===")
for t, c in sorted(msgs.items(), key=lambda kv: -kv[1])[:25]:
    print(f"  {t}: {c}")

print()
print("=== VER message ===")
if ver is not None:
    print(ver.to_dict())
else:
    print("  (none)")

print()
print(f"=== MSG texts ({len(msg_texts)} total) ===")
seen = {}
for s in msg_texts:
    seen[s] = seen.get(s, 0) + 1
for s, c in seen.items():
    print(f"  [{c}x] {s!r}")

print()
print("=== SCR_/CAN_/LOG_/BRD_ params ===")
for k, v in sorted(parms.items()):
    if any(x in k for x in ['SCR', 'CAN_', 'LOG_', 'BRD_']):
        print(f"  {k} = {v}")

print()
print("=== Any CANF/CANS FMT definitions? ===")
canf = [n for n in fmt_names.values() if n in ('CANF', 'CANS')]
print(f"  {canf if canf else 'NONE - Lua script never logged'}")
