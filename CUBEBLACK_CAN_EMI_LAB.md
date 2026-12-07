# Cube Black DroneCAN/EMI lab guide

This build keeps the ordinary ArduPilot scheduler and DroneCAN stack. It adds a
small ISR producer plus a dedicated drain thread; it does **not** require editing
the vehicle scheduler. Successful receive frames and asynchronous bxCAN error
events are copied into a lock-free ring, then written to the Cube SD log.

This experimental CubeBlack hwdef also sets `AP_CAN_EMI_FORCE_ENABLE=1`, and its
embedded defaults set `CAN_EMI_ENABLE=1` and `LOG_DISARMED=1`. Therefore an old
stored zero or a grey Mission Planner field cannot disable acquisition or
disarmed SD logging. The
startup message must say `CANEMI: logging 512-sample ring (forced)`. The
CubeBlack-specific ring is limited to 16 kB so MAVFTP can still create its
worker thread; `CEMO.Dropped` records any SD stall that exhausts this buffer. Remove the
force define before using this clone for normal flight firmware.

The embedded experiment defaults also select the SD file backend, enable all
arming checks, and assign physical CAN port 1 to DroneCAN driver 1 at 1 Mbit/s
with Cube node ID 10. This dedicated image compiles out Lua scripting because
the C++ logger does not use it; this prevents stale Lua heap settings from
starving the CubeBlack's MAVFTP worker. Existing stored parameters can still
override defaults that are not compile-time forced; always read them back.

## Build and install

From WSL at the ArduPilot repository root:

```sh
./waf distclean
./waf configure --board CubeBlack
./waf plane
```

Install `build/CubeBlack/bin/arduplane.apj` through Mission Planner's custom
firmware function. Keep the normal Cube bootloader; do not flash a raw `.bin`
at an arbitrary address.

## Parameters

`CAN_P1_DRIVER=1` does **not** select DroneCAN. It assigns physical port 1 to
virtual driver 1. `CAN_D1_PROTOCOL=1` separately selects DroneCAN for that
driver, and both changes require a reboot. Node 127 in Mission Planner is the
local MAVLink-CAN endpoint; the Cube DroneCAN node below is node 10 and the
Matek is node 42.

For the Cube connector mapped to CAN physical port 1:

```text
CAN_P1_DRIVER  = 1
CAN_P1_BITRATE = 1000000
CAN_D1_PROTOCOL = 1
CAN_D1_UC_NODE = 10
CAN_EMI_ENABLE = 1
LOG_DISARMED = 1
LOG_BACKEND_TYPE = 1
ARMING_SKIPCHK = 0
```

Reboot after setting the parameters. If using physical port 2, use `CAN_P2_*`
and assign it to driver 1; do not create a second DroneCAN driver just because
the connector number is 2. Disable the unused physical port instead of enabling
both merely to guess the connector. Check the parameter descriptions in the installed
firmware because connector-to-peripheral routing depends on the carrier board.

Mission Planner's monitor selection must match the enabled physical interface:
P1 with `MAVLinkCAN1`, or P2 with `MAVLinkCAN2`. For example,
`CAN_P1_DRIVER=0`, `CAN_P2_DRIVER=1` while viewing `MAVLinkCAN1` is a mismatch.
Node 127 is Mission Planner, node 10 is the Cube, and node 42 is the Matek; all
three are expected when the monitor is connected correctly.
`CAN_SLCAN_CPORT`, if exposed by this build, does not change which physical
interface the MAVLinkCAN monitor forwards.

Mission Planner can retain a stale node row. Node 42 is live only while its
uptime advances; a row stuck at one second means the initial heartbeat was seen
but later heartbeats were not. For repeatable measurements, connect and
terminate CAN with both devices powered down and leave the cable connected.
Treat hot-plugging as a separate recovery test, not as the normal run setup.

If stored CAN parameters override the embedded defaults, load
`cube_can_emi_lab.parm` from Mission Planner's Full Parameter Tree and write the
parameters, or set the six values with MAVProxy. Read all six back before
connecting the high-rate transmitter.

No Lua script is required. Protocol 1 is DroneCAN; protocol 10 is not the setup
for this experiment.

`ARMING_CHECK` was replaced by `ARMING_SKIPCHK` in current ArduPilot. An older
QGroundControl can therefore report that `ARMING_CHECK` is missing even though
the firmware has arming checks. For this bench image, `ARMING_SKIPCHK=0` means
no checks are skipped. Do not use `-1`, which skips every non-mandatory check
and can hide a `No SD card` or `Logging failed` pre-arm result.

## MAVFTP and missing-log recovery

`failed to initialize MAVFTP` has one precise meaning in this source tree: the
Cube could not allocate the 2560-byte FTP worker thread. It is not a CAN or
DroneCAN protocol error. The previous Lua experiment left `SCR_ENABLE=1` and a
separate scripting heap in parameter storage, which competed with the forced
CAN ring on the RAM-constrained CubeBlack. On the currently installed image,
set `SCR_ENABLE=0`, write it, and reboot. The rebuilt dedicated image below
also compiles scripting out, making stale `SCR_*` values ineffective.

Before a logging run, read back:

```text
LOG_BACKEND_TYPE = 1
LOG_DISARMED = 1
ARMING_SKIPCHK = 0
CAN_EMI_ENABLE = 1
```

At boot, require `CANEMI: logging 512-sample ring (forced)`. If Mission
Planner says there are no logs, power down and inspect the microSD card
directly. A `.BIN` under `APM/LOGS` means acquisition worked and only MAVLink
download/listing failed. No `.BIN` means the file backend did not start: reseat
or replace/format the card as FAT32 and look for `No SD card`, `Logging failed`,
`CANEMI: ring alloc failed`, or `CANEMI: thread create failed`. Do not proceed
to the rate sweep until a 60-second 100 fps log exists and downloads.

The force applies only to the logger. You must still assign the physical CAN
port to DroneCAN at 1 Mbit/s; connector selection cannot safely be hard-coded.

## Logged records

- `CEMF`: one successful received frame, or an asynchronous error event
- `CEMO`: one-second logger health and latest error-register fields

`CEMF.Flags`:

- bits 0..2: EWGF, EPVF, BOFF
- bit 3: extended identifier (IDE)
- bit 4: RTR
- bit 5: FIFO1
- bit 6: asynchronous bxCAN error/status event; for this row ID/DLC/data are zero

Every row contains the ESR-derived TEC, REC and LEC plus the DWT cycle counter.
Error-event rows are captured before ArduPilot clears LEC. This is important:
an errored wire frame may never become a received frame, so RX-only logging
would miss precisely the event being studied.

`CEMO.Dropped` must remain zero. `Highwater` shows maximum ring occupancy.
`Backlog` is the number of samples written during the preceding second, not a
queue depth. At high rates compare successful frame rows only (Flags bit 6 clear)
with Matek physical transmit completions.

## Download and verify one Cube SD log

1. Insert the Cube SD card, power both nodes with the terminated CAN cable
   already connected, and reboot the Cube. Start with the quiet 100 fps Matek
   image.
2. In Mission Planner confirm node 42 is live and named, then leave the
   DroneCAN page with **Exit SLCAN on leave** selected. The custom DTID 30000
   is not compiled into stock Mission Planner, so the absence of a decoded
   PRBS name is expected. A 100 Hz `SafetyState` entry is a failure: it means
   the obsolete DTID-20000 Matek image is still running.
3. Record for at least 60 seconds. Stop the Matek, wait three seconds for the
   logger backend to drain, then reboot the Cube to close the current log.
4. Reconnect Mission Planner normally. Open **Data -> DataFlash Logs ->
   Download DataFlash Log Via MAVLink**, download the newest non-empty `.BIN`,
   and keep its rate and run duration in the filename or lab notes.
5. Open the log in Mission Planner's log browser. `CEMF` and `CEMO` are binary
   DataFlash message types; they do not appear in the live Messages pane or
   in the DroneCAN Stats window. The log's FMT records describe them to the
   browser.
6. For a machine-check, from the ArduPilot repository run:

   ```sh
   python parse_can_esr_logs.py path/to/log.BIN --fps 100 --id 0x1075302A
   ```

   If Cube logging was already active before the Matek was reset at the start
   of the run, add `--check-prbs-seed` to compare all seven data bytes against
   the configured PRBS31 sequence.

A passing 100 fps result has target rate near 100, target ID `0x1075302A`,
DLC 8, IDE set, tail bytes matching `0xC0..0xDF`, no transfer-ID gaps, zero
bad DLC/IDE/tail rows, max TEC/REC zero, LEC1..6 all zero, `CEMO.Dropped=0`,
and zero PRBS bit errors when the synchronized-seed check is valid. Clean
target rows normally have `Flags=0x08`: IDE is set while EWGF, EPVF and BOFF
are clear.

## Tomorrow's sequence

1. Flash this firmware, set parameters, reboot, and confirm `CANEMI: logging`
   `512-sample ring (forced)` appears in the messages.
2. Start with Matek 100 fps. Confirm node 42 in DroneCAN and inspect a new SD log
   for extended, DLC-8 CEMF rows with ID `0x1075302A`.
3. Leave the DroneCAN page with **Exit SLCAN on leave** selected before recording
   a rate. Mission Planner otherwise polls GetNodeInfo and adds a multi-frame
   response every few seconds, which preempts PRBS slots. Cube DroneCAN and its
   SD logger continue running after the monitor is closed.
4. Run 60 seconds per rate: 100, 500, 1000, 2000, 3000, 4000 fps. Start a fresh
   log (reboot is simplest) for each rate.
5. Attempt 5000 only when 4000 has `Dropped=0` and acceptable `Highwater`.
6. Download each `.BIN` log before changing the setup. Record exact Matek image,
   Cube parameters, duration, termination and interference condition.

## Interpretation

- LEC 1 stuff, 2 form, 3 ACK, 4 bit recessive, 5 bit dominant, 6 CRC
- error active: EWGF/EPVF/BOFF all clear
- warning: EWGF; passive: EPVF; bus-off: BOFF
- a clean two-node bus should have TEC=REC=LEC=0
- repeated ACK errors usually mean the other node is absent, silent, unpowered,
  at a different bitrate, or the wiring/termination is wrong

The Matek custom vendor message is still full DroneCAN framing, but Mission
Planner will not decode its seven PRBS bytes semantically without matching DSDL.
The Cube CEMF raw record is deliberately independent of DSDL and records the
identifier, DLC and bytes exactly as bxCAN delivered them.

## Proof that DroneCAN is actually running

Require all of the following rather than relying on one UI indication:

1. Mission Planner DroneCAN shows node 42, preferably named
   `matek.canemi.l431`; Matek `dcrx` and `niok` increase after GetNodeInfo.
2. Cube CEMF contains extended ID `0x1075302A`, DLC 8.
3. CEMF bytes 0..6 follow PRBS31 and byte 7 runs `0xC0..0xDF`, then wraps.
4. Matek `hwok` per second approximately equals successful Cube CEMF rows per
   second, excluding CEMF rows whose Flags bit 6 is set.
5. On a clean bus Matek and Cube show TEC=REC=LEC=0 and CEMO `Dropped=0`.

Point 1 proves standard DroneCAN node interoperability. Points 2 and 3 prove
that the high-rate traffic uses DroneCAN's 29-bit identifier and transfer-tail
rules. Bit stuffing cannot be checked in software; use a CAN analyzer or scope
with CAN decoding if physical stuffed-bit verification is required.

## If it does not work

- No Matek UART: verify PB6/TX1 to adapter RX, common ground and 921600 8N1.
- Matek `lec=3` and TEC rises: nothing is ACKing. Check Cube power, CAN port
  assignment, 1 Mbit/s, common ground, H/L orientation and termination.
- Matek `lec=1` or `lec=6`: suspect bitrate/sample timing, noise or termination.
- `hwok` rises but Cube has no CEMF: the ACK may come from another node; check
  the selected Cube physical port/driver and the forced startup message.
- CEMF arrives but node 42 is absent: raw CAN is working; check
  `CAN_D1_PROTOCOL=1`, unique node IDs and Matek NodeStatus/GetNodeInfo counters.
- Node 42 appears but the custom message is "unknown": expected without the
  vendor DSDL; validate it from raw CEMF ID/data/tail instead.
- CEMO exists but `Dropped` rises: SD/logger cannot sustain that rate. Reduce
  fps, use a faster SD card, and do not interpret the loss as a CAN wire error.
- No CEMO at all after the forced startup message: check that SD logging starts
  and a `.BIN` log is being created; replace/format the SD card if necessary.

## What must be verified on hardware

Compilation proves register access, ISR placement and log schema consistency;
it cannot prove carrier connector mapping, termination, achieved frame rate,
SD-card sustained throughput, electrical error behavior, or successful reboot.
Those are explicit measurements in the sequence above.
