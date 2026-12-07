#!/usr/bin/env python3
"""Stream a parsed CEMF CSV and summarize one target CAN identifier."""

import sys


path, target = sys.argv[1], sys.argv[2].upper()
counts = {"all": 0, "async": 0, "bus0": 0, "bus1": 0, "target": 0,
          "bad_dlc": 0, "bad_ide": 0, "bad_tail": 0, "tid_gaps": 0,
          "error_rows": 0}
first = last = previous_tid = None
run_first = run_last = None
run_count = 0
best_first = best_last = None
best_count = 0
run_errors = best_errors = 0

with open(path, encoding="ascii", buffering=1024 * 1024) as stream:
    header = stream.readline().rstrip("\r\n").split(",")
    column = {name: index for index, name in enumerate(header)}
    for line in stream:
        fields = line.rstrip("\r\n").split(",")
        row = {name: fields[index] for name, index in column.items()}
        counts["all"] += 1
        counts["bus" + row["Bus"]] = counts.get("bus" + row["Bus"], 0) + 1
        counts["async"] += row["ErrorEvent"] == "1"
        if row["IdHex"].upper() != target:
            continue
        counts["target"] += 1
        timestamp = int(row["TimeUS"])
        first = timestamp if first is None else first
        last = timestamp
        counts["bad_dlc"] += row["DLC"] != "8"
        counts["bad_ide"] += row["IDE"] != "1"
        counts["bad_tail"] += (int(row["B7Hex"], 16) & 0xE0) != 0xC0
        tid = int(row["TailTID"])
        if previous_tid is not None and tid != ((previous_tid + 1) & 0x1F):
            counts["tid_gaps"] += 1
            if run_count > best_count:
                best_first, best_last, best_count, best_errors = run_first, run_last, run_count, run_errors
            run_first, run_count = timestamp, 0
            run_errors = 0
        elif run_first is None:
            run_first = timestamp
        run_last = timestamp
        run_count += 1
        previous_tid = tid
        row_error = (
            int(row["TEC"]) != 0 or int(row["REC"]) != 0 or int(row["LEC"]) != 0
            or row["EWGF"] == "1" or row["EPVF"] == "1" or row["BOFF"] == "1"
        )
        counts["error_rows"] += row_error
        run_errors += row_error

span = (last - first) / 1_000_000 if first is not None and last != first else 0
if run_count > best_count:
    best_first, best_last, best_count, best_errors = run_first, run_last, run_count, run_errors
best_span = (best_last - best_first) / 1_000_000 if best_count > 1 else 0
for key, value in counts.items():
    print(f"{key}={value}")
print(f"first_us={first}\nlast_us={last}\nspan_s={span:.6f}")
print(f"rate_fps={counts['target'] / span:.6f}" if span else "rate_fps=n/a")
print(f"longest_contiguous_first_us={best_first}\nlongest_contiguous_last_us={best_last}")
print(f"longest_contiguous_rows={best_count}\nlongest_contiguous_span_s={best_span:.6f}")
print(f"longest_contiguous_error_rows={best_errors}")
print(f"longest_contiguous_rate_fps={best_count / best_span:.6f}" if best_span else "longest_contiguous_rate_fps=n/a")
