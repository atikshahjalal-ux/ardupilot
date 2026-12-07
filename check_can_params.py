#!/usr/bin/env python3
"""Probe CAN EMI logger parameters via MAVLink.

This script is intentionally narrow: it tests whether CAN_EMI_ENABLE exists,
whether a PARAM_SET is accepted by the firmware, and whether the value can be
read back. That lets us separate a Mission Planner UI issue from a true
firmware-side write rejection.
"""

from pymavlink import mavutil
import math
import sys
import time


PARAMS = [
    "CAN_D1_PROTOCOL",
    "CAN_P1_DRIVER",
    "CAN_P1_BITRATE",
    "CAN_EMI_ENABLE",
    "LOG_DISARMED",
]


def recv_until_param(master, wanted_name, timeout=5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        m = master.recv_match(blocking=True, timeout=0.5)
        if m is None:
            continue
        if m.get_type() == "STATUSTEXT":
            print(f"STATUSTEXT: {m.text}")
            continue
        if m.get_type() != "PARAM_VALUE":
            continue
        name = m.param_id.decode("utf-8", errors="ignore") if isinstance(m.param_id, bytes) else str(m.param_id)
        name = name.rstrip("\x00")
        if name == wanted_name:
            return m
    return None


def read_param(master, name, timeout=5):
    master.mav.param_request_read_send(
        master.target_system,
        master.target_component,
        name.encode("utf-8"),
        -1,
    )
    return recv_until_param(master, name, timeout=timeout)


def set_param(master, name, value, timeout=5):
    master.mav.param_set_send(
        master.target_system,
        master.target_component,
        name.encode("utf-8"),
        float(value),
        mavutil.mavlink.MAV_PARAM_TYPE_REAL32,
    )
    return recv_until_param(master, name, timeout=timeout)


def same_value(a, b, tol=1e-3):
    return math.isfinite(a) and math.isfinite(b) and abs(a - b) <= tol


def main():
    target_value = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0

    master = mavutil.mavlink_connection("tcp:127.0.0.1:5760", autoreconnect=True)
    master.wait_heartbeat(timeout=10)
    print("Heartbeat OK")

    print("\n=== Baseline parameter read ===")
    for name in PARAMS:
        m = read_param(master, name)
        if m is None:
            print(f"{name}: no response")
        else:
            print(f"{name} = {m.param_value}")

    print("\n=== CAN_EMI_ENABLE write test ===")
    before = read_param(master, "CAN_EMI_ENABLE")
    if before is None:
        print("CAN_EMI_ENABLE: parameter not found or no response")
        sys.exit(2)

    print(f"Before write: CAN_EMI_ENABLE = {before.param_value}")
    after_set = set_param(master, "CAN_EMI_ENABLE", target_value)
    if after_set is None:
        print("No PARAM_VALUE echo after PARAM_SET for CAN_EMI_ENABLE")
        sys.exit(3)

    print(f"PARAM_SET echo: CAN_EMI_ENABLE = {after_set.param_value}")
    after_read = read_param(master, "CAN_EMI_ENABLE")
    if after_read is None:
        print("No readback response after PARAM_SET")
        sys.exit(4)

    print(f"Readback: CAN_EMI_ENABLE = {after_read.param_value}")

    if same_value(after_read.param_value, target_value):
        print("RESULT: firmware accepted CAN_EMI_ENABLE write")
        sys.exit(0)

    print("RESULT: firmware did not apply requested CAN_EMI_ENABLE value")
    sys.exit(5)


if __name__ == "__main__":
    main()
