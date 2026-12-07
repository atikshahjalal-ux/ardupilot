# parse_can_esr_logs.py
# AP_FLAKE8_CLEAN
#
# Extracts CAN error-status log messages from a DataFlash .BIN into CSV files
# for MATLAB/Python analysis.
#
# Supported sources:
#   * CEMF/CEMO - the C++ ISR-level logger (AP_CANEmiLogger, CAN_EMI_ENABLE=1).
#     CEMF carries the bxCAN error-status register (TEC/REC/LEC + EWGF/EPVF/BOFF
#     flags) sampled in the RX interrupt, the full frame, and a DWT cycle-counter
#     timestamp (TCyc) that this script unwraps against TimeUS into a
#     sub-microsecond HiResUS column.
#   * CANF/CANS - the legacy Lua script records (TEC/REC/LEC/ST/BER), and the
#     stock AP_CANManager CANF (frame only, no error state). Both are parsed so
#     older logs remain readable; the C++ logger is the primary path.
#
# Usage:
#   python parse_can_esr_logs.py [path-to-log.BIN] [--cpu-mhz 168] [--fps 5000]
# If no path is given, the newest .BIN in ./ArduPlane/logs/, ./logs/ or the
# current directory is used.
#
#   --cpu-mhz  CPU clock in MHz, used to unwrap TCyc (CubeBlack = 168).
#   --fps      expected CAN frame rate; enables the zero-loss cross-check.
#
# Requires: pip install pymavlink

import argparse
import csv
import glob
import os
import sys

from pymavlink import mavutil

# CEMF/CEMO flag bits (mirrors libraries/AP_CANEmiLogger/AP_CANEmiLogger.h)
FLAG_EWGF = 0x01
FLAG_EPVF = 0x02
FLAG_BOFF = 0x04
FLAG_IDE = 0x08
FLAG_RTR = 0x10
FLAG_FIFO1 = 0x20
FLAG_ERROR = 0x40

DEFAULT_PRBS_ID = 0x1075302A
PRBS31_MASK = 0x7FFFFFFF
PRBS31_SEED = 0xABCDE123

LEC_NAMES = ["None", "Stuff", "Form", "Ack", "BitRecessive", "BitDominant", "CRC", "Sw"]


def newest_bin(search_dirs):
    files = []
    for d in search_dirs:
        files += glob.glob(os.path.join(d, "*.BIN"))
        files += glob.glob(os.path.join(d, "*.bin"))
    return max(files, key=os.path.getctime) if files else None


def bus_state_from_flags(flags):
    """Map EWGF/EPVF/BOFF flags onto the 0..3 state convention used by the L431
    transmitter (0=error active, 1=warning, 2=passive, 3=bus-off)."""
    if flags & FLAG_BOFF:
        return 3
    if flags & FLAG_EPVF:
        return 2
    if flags & FLAG_EWGF:
        return 1
    return 0


def make_unwrapper(cpu_mhz):
    """Return f(time_us, t_cyc) -> absolute cycle count as float-microseconds.

    TCyc is the 32-bit DWT cycle counter (wraps every 2**32 cycles). TimeUS is
    the coarse 64-bit microsecond stamp taken in the same interrupt, so the true
    cycle count is TimeUS*cpu_mhz corrected by the signed 32-bit delta to TCyc
    (which absorbs both the wrap and the sub-microsecond offset between the two
    reads).
    """
    cycles_per_us = float(cpu_mhz)

    def unwrap(time_us, t_cyc):
        est = time_us * cycles_per_us          # coarse cycle estimate
        delta = (t_cyc - (int(est) & 0xFFFFFFFF)) & 0xFFFFFFFF
        if delta >= 0x80000000:
            delta -= 0x100000000               # int32 wrap-safe delta
        return (est + delta) / cycles_per_us   # high-resolution microseconds

    return unwrap


def parse_args():
    p = argparse.ArgumentParser(description="Extract CAN ESR/EMI logs to CSV")
    p.add_argument("log", nargs="?", help="path to the .BIN log")
    p.add_argument("--cpu-mhz", type=float, default=168.0,
                   help="CPU (DWT) clock in MHz, CubeBlack = 168")
    p.add_argument("--fps", type=float, default=0.0,
                   help="expected CAN frame rate for the zero-loss cross-check")
    p.add_argument("--id", type=lambda value: int(value, 0), default=DEFAULT_PRBS_ID,
                   help="target extended CAN ID (default: 0x1075302A)")
    p.add_argument("--check-prbs-seed", action="store_true",
                   help="check PRBS bytes from the configured seed; reset the Matek after Cube logging starts")
    p.add_argument("--output-dir",
                   help="CSV destination (default: directory containing the BIN log)")
    return p.parse_args()


def prbs31_bytes(state, length):
    """Generate the Matek firmware's MSB-first PRBS31 byte sequence."""
    output = []
    for _ in range(length):
        value = 0
        for _ in range(8):
            bit = ((state >> 30) ^ (state >> 27)) & 1
            state = ((state << 1) | bit) & PRBS31_MASK
            value = (value << 1) | bit
        output.append(value)
    return state, output


def main():
    args = parse_args()

    log_path = args.log
    if not log_path:
        log_path = newest_bin(["./ArduPlane/logs/", "./logs/", "."])
    if not log_path or not os.path.exists(log_path):
        print("No .BIN log found. Pass the path explicitly:")
        print("  python parse_can_esr_logs.py path/to/00000042.BIN")
        return

    log_path = os.path.abspath(log_path)
    base = os.path.splitext(os.path.basename(log_path))[0]
    output_dir = os.path.abspath(args.output_dir or os.path.dirname(log_path))
    os.makedirs(output_dir, exist_ok=True)
    out_cemf = os.path.join(output_dir, f"cemf_{base}.csv")
    out_cano = os.path.join(output_dir, f"cano_{base}.csv")
    out_canf = os.path.join(output_dir, f"canf_{base}.csv")
    out_cans = os.path.join(output_dir, f"cans_{base}.csv")

    unwrap = make_unwrapper(args.cpu_mhz)

    print(f"Parsing : {log_path}")
    mlog = mavutil.mavlink_connection(log_path)

    n_cemf = n_cano = n_canf = n_cans = 0
    n_target = target_bad_dlc = target_bad_ide = target_bad_tail = 0
    target_tid_gaps = target_error_rows = target_prbs_errors = 0
    target_first_us = target_last_us = None
    target_max_tec = target_max_rec = 0
    target_lec = [0] * 7
    last_target_tid = None
    prbs_state = PRBS31_SEED & PRBS31_MASK
    first_us = last_us = None
    last_dropped = 0
    max_highwater = 0

    f_cemf = open(out_cemf, "w", newline="")
    f_cano = open(out_cano, "w", newline="")
    f_canf = open(out_canf, "w", newline="")
    f_cans = open(out_cans, "w", newline="")
    try:
        w_cemf = csv.writer(f_cemf)
        w_cano = csv.writer(f_cano)
        w_canf = csv.writer(f_canf)
        w_cans = csv.writer(f_cans)

        w_cemf.writerow(["TimeUS", "HiResUS", "Id", "IdHex", "Bus", "DLC",
                         "B0", "B1", "B2", "B3", "B4", "B5", "B6", "B7",
                         "B0Hex", "B1Hex", "B2Hex", "B3Hex",
                         "B4Hex", "B5Hex", "B6Hex", "B7Hex", "TailTID",
                         "TEC", "REC", "LEC", "LECName", "ST",
                         "Flags", "FlagsHex", "ErrorEvent",
                         "EWGF", "EPVF", "BOFF", "IDE", "RTR", "FIFO1", "TCyc"])
        w_cano.writerow(["TimeUS", "Dropped", "Highwater", "Backlog",
                         "TEC", "REC", "LEC", "ST", "Flags", "FlagsHex"])
        w_canf.writerow(["TimeUS", "Id", "B0", "B1", "B2", "B3", "B4", "B5",
                         "B6", "B7", "TEC", "REC", "LEC", "ST", "BER"])
        w_cans.writerow(["TimeUS", "Frames", "Logged", "Berr",
                         "TEC", "REC", "LEC", "ST"])

        while True:
            m = mlog.recv_msg()
            if m is None:
                break
            t = m.get_type()

            if t == "CEMF":
                d0 = m.D0
                d1 = m.D1
                b = [(d0 >> (8 * i)) & 0xFF for i in range(4)]
                b += [(d1 >> (8 * i)) & 0xFF for i in range(4)]
                fl = m.Flags
                us = m.TimeUS
                if first_us is None:
                    first_us = us
                last_us = us
                byte_hex = [f"0x{value:02X}" for value in b]
                tail_tid = (b[7] & 0x1F) if m.DLC == 8 and not (fl & FLAG_ERROR) else ""
                w_cemf.writerow([us, f"{unwrap(us, m.TCyc):.3f}", m.Id,
                                 f"0x{m.Id:08X}", m.Bus, m.DLC] + b + byte_hex +
                                [tail_tid, m.TEC, m.REC, m.LEC,
                                               LEC_NAMES[m.LEC & 0x7],
                                               bus_state_from_flags(fl),
                                               fl, f"0x{fl:02X}",
                                               int(bool(fl & FLAG_ERROR)),
                                               int(bool(fl & FLAG_EWGF)),
                                               int(bool(fl & FLAG_EPVF)),
                                               int(bool(fl & FLAG_BOFF)),
                                               int(bool(fl & FLAG_IDE)),
                                               int(bool(fl & FLAG_RTR)),
                                               int(bool(fl & FLAG_FIFO1)),
                                               m.TCyc])
                n_cemf += 1

                if m.Id == args.id and not (fl & FLAG_ERROR):
                    n_target += 1
                    if target_first_us is None:
                        target_first_us = us
                    target_last_us = us
                    target_bad_dlc += int(m.DLC != 8)
                    target_bad_ide += int(not bool(fl & FLAG_IDE))
                    target_max_tec = max(target_max_tec, m.TEC)
                    target_max_rec = max(target_max_rec, m.REC)
                    if 0 <= m.LEC <= 6:
                        target_lec[m.LEC] += 1
                    if m.TEC or m.REC or m.LEC or (fl & (FLAG_EWGF | FLAG_EPVF | FLAG_BOFF)):
                        target_error_rows += 1

                    tail = b[7]
                    if (tail & 0xE0) != 0xC0:
                        target_bad_tail += 1
                    tid = tail & 0x1F
                    if last_target_tid is not None and tid != ((last_target_tid + 1) & 0x1F):
                        target_tid_gaps += 1
                    last_target_tid = tid

                    if args.check_prbs_seed:
                        prbs_state, expected = prbs31_bytes(prbs_state, 7)
                        target_prbs_errors += sum(
                            bin(actual ^ wanted).count("1") for actual, wanted in zip(b[:7], expected)
                        )
            elif t == "CEMO":
                st = bus_state_from_flags(m.Flags)
                w_cano.writerow([m.TimeUS, m.Dropped, m.Highwater, m.Backlog,
                                 m.TEC, m.REC, m.LEC, st, m.Flags,
                                 f"0x{m.Flags:02X}"])
                last_dropped = m.Dropped
                max_highwater = max(max_highwater, m.Highwater)
                n_cano += 1
            elif t == "CANF":
                if hasattr(m, "TEC"):
                    # legacy Lua schema: frame + error state + bit errors
                    w_canf.writerow([m.TimeUS, m.Id, m.B0, m.B1, m.B2, m.B3,
                                     m.B4, m.B5, m.B6, m.B7,
                                     m.TEC, m.REC, m.LEC, m.ST, m.BER])
                else:
                    # stock AP_CANManager schema: frame only, no error state
                    w_canf.writerow([m.TimeUS, m.Id, m.B0, m.B1, m.B2, m.B3,
                                     m.B4, m.B5, m.B6, m.B7,
                                     "", "", "", "", ""])
                n_canf += 1
            elif t == "CANS":
                # CANS is also used by ArduPilot's stock CAN statistics.  Only
                # decode the legacy Lua record when its complete schema is
                # present; otherwise leave the stock message alone.
                legacy_fields = ("Frames", "Logged", "Berr", "TEC", "REC", "LEC", "ST")
                if all(hasattr(m, field) for field in legacy_fields):
                    w_cans.writerow([m.TimeUS, m.Frames, m.Logged, m.Berr,
                                     m.TEC, m.REC, m.LEC, m.ST])
                    n_cans += 1
    finally:
        for f in (f_cemf, f_cano, f_canf, f_cans):
            f.close()

    print(f"CEMF rows : {n_cemf}  -> {out_cemf}  (C++ ISR logger)")
    print(f"CEMO rows : {n_cano}  -> {out_cano}  (1 Hz stats)")
    if n_canf:
        print(f"CANF rows : {n_canf}  -> {out_canf}  (legacy)")
    else:
        os.remove(out_canf)
    if n_cans:
        print(f"CANS rows : {n_cans}  -> {out_cans}  (legacy)")
    else:
        os.remove(out_cans)

    if n_cemf and n_cano:
        print(f"Overflow  : Dropped={last_dropped}  Highwater={max_highwater} samples")
    print(f"Target ID : 0x{args.id:08X}")
    print(f"Target rows: {n_target}; bad DLC={target_bad_dlc}; bad IDE={target_bad_ide}; "
          f"bad tail={target_bad_tail}; TID gaps={target_tid_gaps}")
    print(f"Target ESR: maxTEC={target_max_tec}; maxREC={target_max_rec}; "
          f"error rows={target_error_rows}; LEC1..6={target_lec[1:]}")
    if args.check_prbs_seed:
        print(f"PRBS check: bit errors={target_prbs_errors} "
              "(valid only when Matek was reset after Cube logging began)")
    if n_target and args.fps > 0 and target_first_us is not None and target_last_us > target_first_us:
        elapsed_s = (target_last_us - target_first_us) / 1e6
        expected = elapsed_s * args.fps
        observed = n_target - 1
        ratio = observed / expected if expected > 0 else 0.0
        actual_fps = (n_target - 1) / elapsed_s
        print(f"Target rate: {actual_fps:.2f} fps over {elapsed_s:.1f} s")
        if last_dropped == 0:
            print(f"Rate check: {observed} observed intervals of ~{expected:.0f} expected "
                  f"at {args.fps:.0f} fps -> {ratio * 100:.2f}%")
        else:
            print(f"Rate check is indeterminate: CEMO reports {last_dropped} global logger drops")


if __name__ == "__main__":
    main()
