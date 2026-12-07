# CAN EMI Test Platform — Hardware Experiment Guide

**Goal**: Verify the CAN-ESR logger on real hardware (Cube Black + L431) and capture real bxCAN error register values (TEC, REC, LEC, Bus State) during EMI testing.

**Prerequisites**:
- L431 firmware flashed and verified (PRBS31 @ 1 Mbps, ~5000 FPS, CAN ID 0x123)
- Cube Black (Pixhawk F427) with patched ArduPilot `.apj` (includes the ESR register patch)
- CAN bus wiring: L431 PB8/PB9 ↔ Cube Black CAN1 (terminated with 120Ω at both ends)
- SD card (FAT32, ≥ 4 GB) for the Cube Black
- Mission Planner or MAVProxy for parameter configuration

---

## Part 1: Build the Cube Black Firmware

### 1.1 Build the `.apj` file

On your WSL/build machine:

```bash
cd ~/ardupilot
./waf configure --board CubeBlack
./waf plane
```

The output file is:
```
~/ardupilot/build/CubeBlack/bin/arduplane.apj
```

### 1.2 Flash the `.apj` to the Cube Black

1. Connect the Cube Black to your PC via USB
2. Open Mission Planner → **Initial Setup** → **Install Firmware**
3. Click **Load custom firmware** and select `arduplane.apj`
4. Click **Upload** and wait for the flash to complete
5. Power cycle the Cube Black

---

## Part 2: Configure Parameters

Connect to the Cube Black via Mission Planner (MAVLink over USB) and set these parameters:

| Parameter | Value | Notes |
|-----------|-------|-------|
| `SCR_ENABLE` | 1 | Enable Lua scripting |
| `CAN_P1_DRIVER` | 1 | Enable CAN1 driver |
| `CAN_P1_BITRATE` | 1000000 | 1 Mbps (must match L431) |
| `CAN_D1_PROTOCOL` | 10 | **Scripting** (NOT 1 = DroneCAN) |
| `LOG_DISARMED` | 1 | Log even when disarmed |
| `LOG_BACKEND_TYPE` | 1 | SD card logging (default) |

**Critical**: `CAN_D1_PROTOCOL=10` allocates the CAN driver to the **Scripting** subsystem. If this is set to `1` (DroneCAN), the Lua script will not be able to receive frames.

**Reboot** the Cube Black after changing these parameters.

---

## Part 3: Deploy the Lua Script

### 3.1 Copy the script to the SD card

1. Remove the SD card from the Cube Black
2. Insert it into your PC
3. Create the directory `/APM/scripts/` on the SD card
4. Copy `can_esr_logger.lua` to `/APM/scripts/can_esr_logger.lua`
5. Safely eject the SD card and reinsert it into the Cube Black

### 3.2 Verify the script loads

1. Power on the Cube Black
2. Connect via Mission Planner → **Messages** tab
3. Look for: `CAN-ESR logger started (idx=0)`
4. If you see `CAN-ESR: no scripting CAN interface`, check that `CAN_D1_PROTOCOL=10` and reboot

---

## Part 4: Wire the CAN Bus

```
L431 (Transmitter)          Cube Black (Receiver)
┌─────────────┐            ┌─────────────┐
│ PB8 (CAN_RX)│───────────▶│ CAN1_RX     │
│ PB9 (CAN_TX)│───────────▶│ CAN1_TX     │
│ GND         │───────────▶│ GND         │
└─────────────┘            └─────────────┘
        │                           │
        └─────── 120Ω ──────────────┘
              (termination)
```

**Important**:
- Use twisted pair for CAN_H/CAN_L
- Terminate both ends with 120Ω resistors
- Keep the cable length < 1 m for bench testing (longer for EMI chamber)

---

## Part 5: Run the Experiment

### 5.1 Power sequence

1. **Power on the L431** — it starts transmitting PRBS31 immediately
2. **Verify L431 UART log** (optional): Connect to PB6/PB7 @ 921600 baud to see the PRBS31 stream
3. **Power on the Cube Black** — it boots and loads the Lua script
4. **Verify script start**: Check Mission Planner Messages for `CAN-ESR logger started (idx=0)`

### 5.2 Monitor the heartbeat

The Lua script prints a 1 Hz heartbeat to the GCS console:

```
CAN-ESR: f=531 berr=337 TEC=0 REC=0 LEC=0 ST=0
CAN-ESR: f=1539 berr=1011 TEC=0 REC=0 LEC=0 ST=0
...
```

- `f=` — total frames received
- `berr=` — accumulated PRBS31 bit errors
- `TEC/REC/LEC/ST=` — bxCAN error register values

**On real hardware**, these values will be **non-zero** when the CAN bus experiences errors (EMI, termination issues, etc.).

### 5.3 Run duration

- **Bench test**: 5–10 minutes to verify functionality
- **EMI chamber**: Run for the duration of the EMI exposure (typically 10–30 minutes per frequency sweep)

---

## Part 6: Extract and Analyze Data

### 6.1 Extract the SD card

1. Power down the Cube Black
2. Remove the SD card
3. Insert it into your PC
4. Copy the latest `.BIN` file from `/APM/logs/` (e.g., `00000001.BIN`)

### 6.2 Parse the log

```bash
python3 parse_can_esr_logs.py 00000001.BIN
```

This produces:
- `canf_00000001.csv` — per-frame records (TimeUS, Id, Data[8], TEC, REC, LEC, ST, BER)
- `cans_00000001.csv` — 1 Hz summary (TimeUS, Frames, Logged, Berr, TEC, REC, LEC, ST)

### 6.3 Analyze the data

**Expected values on real hardware**:

| Condition | TEC | REC | LEC | ST | Notes |
|-----------|-----|-----|-----|-----|-------|
| Clean bus | 0 | 0 | 0 | 0 | No errors |
| Minor EMI | 0–10 | 0–10 | 0–3 | 0 | Occasional errors |
| Heavy EMI | 10–96 | 10–96 | 3–7 | 0–1 | Error counters increasing |
| Bus-off | >255 | >255 | 7 | 2 | Bus-off state (BOFF flag) |

**LEC values** (Last Error Code):
- 0 = No error
- 1 = Stuff error
- 2 = Form error
- 3 = Ack error
- 4 = Bit recessive error
- 5 = Bit dominant error
- 6 = CRC error
- 7 = Set by software

**ST values** (Bus State):
- 0 = Active (normal)
- 1 = Warning (EWGF flag, TEC or REC > 96)
- 2 = Passive (EPVF flag, TEC or REC > 127)
- 3 = Bus-off (BOFF flag, TEC > 255)

---

## Part 7: Troubleshooting

### Script doesn't start

**Symptom**: No `CAN-ESR logger started` message in Mission Planner

**Causes**:
1. Script not found — check SD card path `/APM/scripts/can_esr_logger.lua`
2. `SCR_ENABLE=0` — set to 1 and reboot
3. `CAN_D1_PROTOCOL` not 10 — set to 10 and reboot
4. Lua syntax error — check Mission Planner Messages for Lua errors

### Script starts but no frames received

**Symptom**: `CAN-ESR logger started` but `f=0` in heartbeat

**Causes**:
1. CAN bus wiring issue — check continuity, termination, polarity
2. L431 not transmitting — verify L431 UART log shows PRBS31 stream
3. Bitrate mismatch — verify `CAN_P1_BITRATE=1000000` on both ends
4. CAN driver not initialized — check `CAN_P1_DRIVER=1`

### TEC/REC/LEC/ST all zero on real hardware

**Symptom**: Frames received but all ESR values are 0

**Causes**:
1. Clean bus — no errors (this is normal for a short bench test)
2. Wrong CAN interface — verify `DRIVER_IDX=0` in the Lua script (0 = CAN1)
3. Patch not applied — verify the `.apj` was built with the ESR patch

### SD card not logging

**Symptom**: No `.BIN` file on the SD card

**Causes**:
1. `LOG_DISARMED=0` — set to 1
2. SD card full — check free space
3. SD card not detected — check Mission Planner → **DataFlash Logs** tab

---

## Part 8: SITL Verification (Optional)

Before running on hardware, you can verify the entire pipeline in SITL:

```bash
# 1. Start vcan0
sudo modprobe vcan
sudo ip link add dev vcan0 type vcan
sudo ip link set vcan0 up

# 2. Start SITL
cd ~/sitl_run
~/ardupilot/build/sitl/bin/arduplane --model plane --speedup 1 --defaults sitl_defaults.parm &

# 3. Connect MAVLink (triggers script load)
python3 connect_sitl.py 30 &

# 4. Inject PRBS31 frames
python3 prbs31_injector.py &

# 5. Check the log
python3 dump_msgs.py ~/sitl_run/logs/00000001.BIN | grep CAN-ESR
python3 parse_can_esr_logs.py ~/sitl_run/logs/00000001.BIN
```

**Expected SITL results**:
- Frames received and logged ✓
- TEC/REC/LEC/ST = 0 (no bxCAN silicon in SITL) ✓
- PRBS31 verification runs (berr accumulates due to unsynchronized LFSR) ✓

---

## Summary

| Step | Action | Verification |
|------|--------|-------------|
| 1 | Build `.apj` | `arduplane.apj` exists |
| 2 | Flash firmware | Cube Black boots |
| 3 | Set parameters | `CAN_D1_PROTOCOL=10` |
| 4 | Deploy script | `CAN-ESR logger started` |
| 5 | Wire CAN bus | 120Ω termination |
| 6 | Run experiment | Heartbeat messages |
| 7 | Extract data | `.BIN` → CSV |
| 8 | Analyze | Non-zero TEC/REC on real hardware |

**Success criteria**: The `.BIN` file contains `CANF` and `CANS` messages with non-zero TEC/REC values when the CAN bus experiences errors.
