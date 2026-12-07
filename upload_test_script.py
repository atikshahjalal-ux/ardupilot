#!/usr/bin/env python3
"""Upload test.lua to the Cube Black via MAVFTP and verify it loads."""
from pymavlink import mavutil
from pymavlink.mavutil import mavlink
import time
import sys
import os

PORT = sys.argv[1] if len(sys.argv) > 1 else "COM6"
BAUD = int(sys.argv[2]) if len(sys.argv) > 2 else 115200
SCRIPT_PATH = r"E:\Masters_Project_Thesis\Coding_Project\Pixhawk_logging_scripts\test.lua"
REMOTE_PATH = "/APM/scripts/test.lua"

print("Connecting to %s @ %d..." % (PORT, BAUD))
master = mavutil.mavlink_connection(PORT, baud=BAUD, autoreconnect=True)
master.wait_heartbeat(timeout=10)
print("Heartbeat OK")

# Read the script file
with open(SCRIPT_PATH, 'rb') as f:
    script_data = f.read()
print("Script size: %d bytes" % len(script_data))

# MAVFTP upload
print("")
print("Uploading %s to %s..." % (SCRIPT_PATH, REMOTE_PATH))

# MAVFTP opcodes
OP_None = 0
OP_TerminateSession = 1
OP_ResetSessions = 2
OP_ListDirectory = 3
OP_OpenFileRO = 4
OP_ReadFile = 5
OP_CreateFile = 6
OP_WriteFile = 7
OP_RemoveFile = 8
OP_CreateDirectory = 9
OP_RemoveDirectory = 10
OP_OpenFileWO = 11
OP_TruncateFile = 12
OP_Rename = 13
OP_CalcFileCRC32 = 14
OP_BurstReadFile = 15
OP_Ack = 128
OP_Nack = 129

# FTP session
session = 0
seq = 0

def send_ftp(opcode, data=b'', size=0, offset=0):
    global seq
    payload = bytearray()
    payload.append(seq & 0xFF)
    payload.append(session)
    payload.append(opcode)
    payload.append(0)  # flags
    payload.append(0)  # padding
    payload.extend(offset.to_bytes(4, 'little'))
    payload.extend(size.to_bytes(4, 'little'))
    payload.extend(data)
    # Pad to 251 bytes (MAVLink FILE_TRANSFER_PROTOCOL fixed payload size)
    while len(payload) < 251:
        payload.append(0)
    master.mav.file_transfer_protocol_send(
        0, master.target_system, master.target_component,
        bytes(payload[:251]))
    seq += 1

def wait_ftp_ack(timeout=5):
    t0 = time.time()
    while time.time() - t0 < timeout:
        m = master.recv_match(type='FILE_TRANSFER_PROTOCOL', blocking=True, timeout=1)
        if m is not None:
            payload = m.payload
            if len(payload) >= 12:
                seq_rx = payload[0]
                session_rx = payload[1]
                opcode_rx = payload[2]
                if opcode_rx == OP_Ack:
                    return True, payload[12:]
                elif opcode_rx == OP_Nack:
                    error_code = payload[12] if len(payload) > 12 else 0
                    return False, bytes([error_code])
    return False, b''

# Reset sessions
print("Resetting FTP sessions...")
send_ftp(OP_ResetSessions)
time.sleep(0.5)

# Open file for writing
print("Opening file for writing...")
path_bytes = REMOTE_PATH.encode('utf-8') + b'\x00'
send_ftp(OP_OpenFileWO, path_bytes, len(path_bytes))
ack, data = wait_ftp_ack()
if not ack:
    print("Failed to open file: error %d" % (data[0] if data else 0))
    sys.exit(1)
print("File opened")

# Write file in chunks
CHUNK_SIZE = 200
offset = 0
while offset < len(script_data):
    chunk = script_data[offset:offset+CHUNK_SIZE]
    send_ftp(OP_WriteFile, chunk, len(chunk), offset)
    ack, data = wait_ftp_ack()
    if not ack:
        print("Failed to write at offset %d: error %d" % (offset, data[0] if data else 0))
        sys.exit(1)
    offset += len(chunk)
    print("  Wrote %d/%d bytes" % (offset, len(script_data)))

# Close file
print("Closing file...")
send_ftp(OP_TerminateSession)
time.sleep(0.5)

print("")
print("Upload complete!")
print("")
print("Now power cycle the Cube Black and check Mission Planner Messages for:")
print("  'Lua test script loaded!'")
print("")
print("If you see the message, the scripting engine is working.")
print("If you don't see the message, the scripting engine is not working.")
