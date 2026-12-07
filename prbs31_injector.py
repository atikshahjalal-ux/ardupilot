# prbs31_injector.py
# Injects a PRBS31 stream into vcan0, mimicking the L431 transmitter node.
# Used to feed the SITL CAN-ESR logger test with real frames.
#
# Requires: pip install python-can
#           vcan0 must exist (sudo modprobe vcan; sudo ip link add dev vcan0 type vcan; sudo ip link set vcan0 up)

import can
import time

PRBS_SEED = 0xABCDE123   # MUST match can_esr_logger.lua and the L431 firmware
CAN_ID = 0x123           # standard 11-bit ID, same as the L431 stream
FPS = 1000.0             # frames per second (SITL/Lua can't sustain 5000)

_lfsr = PRBS_SEED


def prbs31_next_byte():
    """One byte of the PRBS31 sequence (x^31 + x^28 + 1), identical to the
    L431 firmware's Fibonacci LFSR: taps at bits 30 and 27, masked to 31 bits."""
    global _lfsr
    out = 0
    for _ in range(8):
        fb = ((_lfsr >> 30) ^ (_lfsr >> 27)) & 1
        _lfsr = ((_lfsr << 1) | fb) & 0x7FFFFFFF
        out = (out << 1) | fb
    return out


def main():
    bus = can.interface.Bus(channel="vcan0", bustype="socketcan")
    period = 1.0 / FPS
    print(f"Injecting PRBS31: vcan0 id=0x{CAN_ID:03X} @ {FPS:.0f} FPS (Ctrl+C to stop)")

    next_t = time.time()
    count = 0
    try:
        while True:
            payload = bytes(prbs31_next_byte() for _ in range(8))
            bus.send(can.Message(arbitration_id=CAN_ID, data=payload,
                                 is_extended_id=False))
            count += 1
            next_t += period
            delay = next_t - time.time()
            if delay > 0:
                time.sleep(delay)
            else:
                next_t = time.time()   # fell behind: resync, don't burst
    except KeyboardInterrupt:
        print(f"\nStopped after {count} frames")


if __name__ == "__main__":
    main()
