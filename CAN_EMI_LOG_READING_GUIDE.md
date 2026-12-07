# CubeBlack CAN EMI Log Reading Guide

This guide describes the custom `CEMF` and `CEMO` DataFlash messages produced
by `AP_CANEmiLogger`, and the CSV files produced by
`parse_can_esr_logs.py`. It applies to the CubeBlack bxCAN experiment using a
1 Mbit/s classical CAN bus and the Matek node-42 DroneCAN PRBS31 stream.

## What the experiment measures

The experiment measures the behaviour visible to the CAN controllers and the
DroneCAN transport while the physical bus is subjected to EMI. It does not
need to reconstruct CAN bit stuffing. bxCAN performs stuffing, CRC checking,
error signalling, retransmission, and de-stuffing in hardware before a valid
received frame is delivered to software.

Controller-visible effects of EMI can include:

- receive and transmit error-counter changes;
- CAN protocol error classifications in LEC;
- transitions through error warning, error passive, and bus-off;
- asynchronous error/status events;
- missing DroneCAN transfers or transfer-ID discontinuities;
- reduced received frame rate;
- corrupted or discontinuous PRBS application data, if corruption survives
  all lower-layer checks or the recorded sequence is incomplete;
- Matek scheduling, mailbox, abort, and hardware-error counter changes.

The logs do not directly measure differential voltage, common-mode voltage,
edge timing, ringing, eye opening, spectral content, or the actual stuffed bit
sequence on CAN-H/CAN-L. Those require an oscilloscope or CAN analyser.

CAN normally rejects a damaged frame and retransmits it. Consequently, every
event cannot be inferred from the successfully received payloads alone. Use
the Cube ESR/event records together with the Matek transmit-side counters.

## Rigorous startup exclusion

Power-up without a controlled sequence can produce ACK errors while only one
node is ready. Such errors are plausible but are not inevitable. They can be
reduced by connecting and terminating the unpowered bus first and arranging
for an acknowledging peer to be active before measurement begins.

A settled interval may be analysed independently of startup if its selection
is documented and all of these conditions hold:

1. The interval begins after the predefined settling period.
2. `CEMO.Dropped_end - CEMO.Dropped_start` is zero.
3. The target transfer IDs are continuous within the interval.
4. The Matek reports no increase in `drop`, `prbstale`, `hwab`, `hwerr`, or
   `hwdrop` during the interval.
5. Rate, errors, and PRBS integrity are calculated only between the stated
   start and end timestamps.

A nonzero cumulative `Dropped` value from before the interval may be reported
as excluded startup loss. Any increase during the retained EMI exposure makes
that interval unsuitable for a zero-loss conclusion because acquisition loss
could be confused with communication loss.

## CEMF: frame and error-event records

`CEMF` is generated from the bxCAN interrupt path. For a received frame, the
Cube snapshots the DWT cycle counter and bxCAN ESR before normal driver code
can clear LEC, copies the complete CAN frame, and places the sample in the
logger ring. A `CEMF` row with flag `0x40` is an asynchronous error/status
event and has no associated received frame.

### Raw DataFlash CEMF fields

| Field | Meaning | Interpretation |
|---|---|---|
| `TimeUS` | Cube monotonic time since boot, in microseconds | Primary experiment timeline; it is not calendar time. |
| `TCyc` | 32-bit DWT CPU cycle counter sampled in the ISR | Fine timing at the 168 MHz CubeBlack CPU clock; wraps about every 25.6 seconds. |
| `Id` | 11-bit or 29-bit CAN identifier | Use `Flags.IDE` to distinguish formats. Target PRBS ID is `0x1075302A` (`276115498`). |
| `Bus` | Zero-based HAL CAN interface index | `0` is the first interface; `1` is the second interface. The current MAVLinkCAN2 records use `Bus=1`. |
| `DLC` | CAN data length code | Target PRBS transfers must have `DLC=8`. |
| `TEC` | Cube bxCAN transmit error counter | Describes errors affecting Cube transmissions. It is not the Matek transmitter's TEC. |
| `REC` | Cube bxCAN receive error counter | Receiver-side error accumulation visible to the Cube. |
| `LEC` | bxCAN last error code | `0` none, `1` stuff, `2` form, `3` ACK, `4` bit recessive, `5` bit dominant, `6` CRC, `7` software-set/reserved interpretation. |
| `Flags` | State and frame-format bitmask | Decode using the flag table below. |
| `D0` | Payload bytes 0-3 packed little-endian | Parser expands this to `B0` through `B3`. |
| `D1` | Payload bytes 4-7 packed little-endian | Parser expands this to `B4` through `B7`. |

### CEMF Flags

| Mask | Parsed column | Meaning |
|---:|---|---|
| `0x01` | `EWGF` | Error-warning flag; TEC or REC has reached the bxCAN warning threshold. |
| `0x02` | `EPVF` | Error-passive flag. |
| `0x04` | `BOFF` | Controller is bus-off. |
| `0x08` | `IDE` | Extended 29-bit identifier. Normal target frames have this set. |
| `0x10` | `RTR` | Remote-transmission-request frame. Target data frames must have this clear. |
| `0x20` | `FIFO1` | Received through FIFO 1; clear means FIFO 0. This is routing information, not an error. |
| `0x40` | not exported as a dedicated CSV column | Asynchronous error/status event, not a received frame. Raw event rows normally have `Id=0` and `DLC=0`. |

### Parsed `cemf_*.csv` columns

The parser converts the raw record into easier-to-analyse columns:

| Column | Meaning |
|---|---|
| `TimeUS` | Raw monotonic microsecond timestamp. |
| `HiResUS` | `TCyc` unwrapped against `TimeUS`, expressed in microseconds with sub-microsecond precision. |
| `Id` | Decimal CAN identifier. Convert to hexadecimal for protocol interpretation. |
| `IdHex` | The same identifier formatted for direct viewing, for example `0x1075302A`. |
| `Bus` | Zero-based CAN interface index. |
| `DLC` | Data length code. |
| `B0`-`B6` | Seven PRBS31 application bytes for target frames. |
| `B7` | DroneCAN transport tail byte for target frames. |
| `B0Hex`-`B7Hex` | The same eight bytes displayed as two-digit hexadecimal values. These are text columns so Calc preserves the `0x` notation. |
| `TailTID` | Low five bits of `B7`, already converted to a numeric transfer ID. Blank for asynchronous error rows. |
| `TEC`, `REC`, `LEC` | ESR values captured with the frame/event. |
| `LECName` | Text form of `LEC`: `None`, `Stuff`, `Form`, `Ack`, `BitRecessive`, `BitDominant`, `CRC`, or `Sw`. |
| `ST` | Derived state: `0` error active, `1` warning, `2` error passive, `3` bus-off. |
| `EWGF`, `EPVF`, `BOFF` | Individual state flags expanded to 0 or 1. |
| `IDE`, `RTR`, `FIFO1` | Frame-format/routing flags expanded to 0 or 1. |
| `Flags`, `FlagsHex` | Complete flags value in decimal and hexadecimal forms. |
| `ErrorEvent` | `1` for an asynchronous error/status row (`Flags & 0x40`), otherwise `0`. |
| `TCyc` | Original 32-bit DWT cycle count. |

For the target transfer, `(B7 & 0xE0) == 0xC0` proves that start-of-transfer and
end-of-transfer are set and the toggle bit has the correct single-frame value.
`B7 & 0x1F` is the transfer ID and must increment modulo 32. The tail byte is
DroneCAN transport metadata, not PRBS data.

## CEMO: one-second logger-health records

`CEMO` is emitted approximately once per second by the drain thread. The
parser currently writes these records to a file named `cano_*.csv`; despite
that filename, the underlying DataFlash message is `CEMO`.

`CEMO` primarily proves whether the acquisition path kept up. It is not a list
of physical CAN errors and it does not replace `CEMF`.

| Raw field | Parsed column | Meaning |
|---|---|---|
| `TimeUS` | `TimeUS` | Cube monotonic time when the one-second record was written. |
| `Dropped` | `Dropped` | Cumulative samples rejected because the 512-sample ring was full. Analyse the change across the selected interval. |
| `Highwater` | `Highwater` | Maximum ring occupancy observed since logger start. It is cumulative, not current occupancy. A value of 512 means the ring reached capacity. |
| `Backlog` | `Backlog` | Number of samples successfully drained to DataFlash during the preceding reporting interval. It is not current queue depth. |
| `TEC` | `TEC` | TEC of the most recently drained CEMF sample. |
| `REC` | `REC` | REC of the most recently drained CEMF sample. |
| `LEC` | `LEC` | LEC of the most recently drained CEMF sample. |
| `Flags` | expanded to `ST` | Flags of the most recently drained sample; the parser derives `ST` from EWGF/EPVF/BOFF. |

Because the last four values describe only the most recently drained sample,
the detailed EMI error analysis must use CEMF rows and asynchronous CEMF
events. Use CEMO to qualify logger completeness and observe coarse one-second
throughput.

## Interpreting error fields under EMI

- `REC` increasing indicates receive-side errors accumulated by the Cube.
- Cube `TEC` increasing indicates errors on frames transmitted by the Cube,
  such as its DroneCAN control traffic. Matek TEC must be obtained from PuTTY.
- `LEC=1` indicates a CAN stuff-rule violation detected by bxCAN. This reports
  the error classification; it does not expose or reconstruct stuffed bits.
- `LEC=2` is a form error.
- `LEC=3` is an ACK error. On the Matek this commonly indicates no active peer
  acknowledged its transmission.
- `LEC=4` or `5` indicates a bit-monitoring disagreement.
- `LEC=6` indicates a CRC error.
- `EWGF`, `EPVF`, and `BOFF` show escalating controller states. `ST` is only a
  convenient mapping of these flags.
- A valid received frame with all error fields zero is evidence of successful
  reception at that instant. It does not prove that no earlier transmission
  attempt was rejected and retransmitted.

## Recommended metrics for each EMI exposure window

Record the exact start and end `TimeUS`, EMI frequency, applied field/power,
orientation, cable configuration, termination, and nominal frame rate. Then
report:

- target-frame count and measured frame rate;
- expected-minus-received transfers, with transfer-ID gap count;
- PRBS31 bit errors and total PRBS bits checked;
- bad DLC, IDE, RTR, and tail counts;
- maximum and change in Cube TEC and REC;
- count of each LEC class and asynchronous event rows;
- time spent in warning, error-passive, or bus-off states;
- `CEMO.Dropped` change and maximum/high-water behaviour;
- Matek `drop`, `prbstale`, `hwab`, `hwerr`, `hwdrop`, TEC, REC, LEC, and state deltas.

Do not label missing target frames as EMI-induced unless logger loss is ruled
out (`CEMO.Dropped` unchanged) and the Matek scheduling counters are also
accounted for. Separate application scheduling loss, CAN-controller errors,
logger acquisition loss, and PRBS data errors in the final results.

## Clean 100 fps acceptance example

For a documented 60-second settled interval, a clean result should have:

```text
Id                    0x1075302A
Bus                   expected configured interface
DLC                   8 for every target row
IDE                   1 for every target row
RTR                   0 for every target row
Tail                  valid for every target row
Transfer-ID gaps      0
PRBS sequence errors  0
TEC/REC/LEC           0 on target rows
Async error events    0
CEMO Dropped delta    0
Rate                  approximately 100 frames/s
Matek loss/error delta 0
```

The August 29 test logs contain qualifying post-settling examples: 6,006
target frames at approximately 100.098 frames/s in each selected 60-second
window, with zero target transfer-ID gaps, zero PRBS sequence bit errors, zero
TEC/REC/LEC, and no increase in `CEMO.Dropped` inside the selected windows.

## Full-run CSV export, including startup

The parser exports every `CEMF` and `CEMO` record present in the input BIN.
It does not remove startup, settling, error, or asynchronous-event rows. A
settled measurement window is selected only during later analysis. By default,
the CSV files are written beside the source BIN:

```powershell
python parse_can_esr_logs.py path\to\00000003.BIN --fps 100 --id 0x1075302A
```

Use `cemf_00000003.csv` as the complete per-frame/event record and
`cano_00000003.csv` as the complete one-second logger-health record. Preserve
these full exports as raw-derived evidence, and create separately named filtered
copies for presentation or settled-window statistics.

LibreOffice Calc normally displays the numeric `B0`-`B7` columns in decimal.
Use the adjacent `B0Hex`-`B7Hex` columns when hexadecimal byte notation is more
readable. In an older CSV without those columns, the Calc formula
`=DEC2HEX(F2;2)` converts decimal byte `F2` into two hexadecimal digits.
