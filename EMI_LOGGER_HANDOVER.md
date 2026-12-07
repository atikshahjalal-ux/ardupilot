# Handover: CubeBlack CAN EMI Logger (C++ ISR-level) — implementation done, link unverified

## Goal (already implemented)
Deterministic EMI instrumentation for the CubeBlack (STM32F427, bxCAN): on every received CAN frame, capture the bxCAN error-status register (TEC/REC/LEC/EWGF/EPVF/BOFF), the full frame, and a sub-microsecond DWT cycle-counter timestamp, in the RX ISR, with zero frame loss at 5 kFPS. Data path: ISR -> lock-free ring -> dedicated drain thread -> AP_Logger -> SD, as DataFlash messages CEMF (per frame) and CEMO (1 Hz overflow/stats).

## Environment facts (verified — do not rediscover)
- Repo: this workspace. Build MUST run in WSL (native `python waf` on cmd fails: waf opens `/dev/null`).
- WSL path: `/mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot`; has `arm-none-eabi-gcc` via ccache, 16 cores.
- The agent-shell kills any command after 10 min, and killing the wrapper kills waf, losing waf's task state (→ full recompile next time). A CubeBlack plane build takes ~9-10 min single-threaded, so **run it detached so the timeout cannot kill it**:
  `wsl -e bash -c "cd /mnt/e/Masters_Project_Thesis/Coding_Project/ardupilot && setsid nohup ./waf plane -j 16 > /tmp/emi.log 2>&1 < /dev/null & echo started"`
  then poll with `wsl -e bash -c "tail -n3 /tmp/emi.log"`. Done when the log ends with `Waf: Leaving directory` / a fresh `build/CubeBlack/bin/arduplane.apj`. (ccache is warm, so this should take only a few minutes.)
- Build state when handed over: `./waf configure --board CubeBlack` succeeded; **1258 compile tasks passed out of 1264 with ZERO errors** (incl. `CanIface.cpp` at task 996, `AP_CANEmiLogger.cpp` at 314, `AP_CANManager.cpp`); **only the final link + size never ran** (killed at the tool timeout). Verify the link and check flash/RAM fit.

## Files created
- `libraries/AP_CANEmiLogger/AP_CANEmiLogger_config.h` — `AP_CAN_EMI_LOGGER_ENABLED` = `HAL_NUM_CAN_IFACES>0 && HAL_LOGGING_ENABLED && !PERIPH && !bootloader`; `AP_CAN_EMI_RING_ORDER` default 10 (1024 samples × 32 B = 32 kB); `AP_CAN_EMI_SYNC_PIN` default -1 (scope marker off).
- `libraries/AP_CANEmiLogger/AP_CANEmiLogger.h` — `CanEmiSample` (32 B, static_assert: `uint64 time_us; uint32 t_cycles; uint32 id; uint8 data[8]; uint8 bus,dlc,tec,rec,lec,flags`). Flag bits: EWGF 0x01, EPVF 0x02, BOFF 0x04, IDE 0x08, RTR 0x10, FIFO1 0x20. Class: `get_singleton()`, `var_info`, `init()`, `enabled()`, inline `push_sample()` (ObjectBuffer push; on full → `_overflow++`, never blocks), `pulse_sync()`. Member `ObjectBuffer<CanEmiSample>* _ring` (null until init).
- `libraries/AP_CANEmiLogger/AP_CANEmiLogger.cpp` — param `ENABLE` (→ `CAN_EMI_ENABLE`, RebootRequired); `init()` heap-allocates the ring with `NEW_NOTHROW ObjectBuffer<CanEmiSample>(RING_SIZE)` **only when the param is set** (zero RAM cost when off), then `hal.scheduler->thread_create(logger_thread, "can_emi", 2048, PRIORITY_IO, +2)` (= ChibiOS prio 60), publishes `_enabled` last. `logger_thread()`: `drain_ring()` + 1 Hz `write_stats()` + `delay_microseconds(1000)`. `drain_ring()` = `peek` → `AP::logger().WriteBlock_first_succeed(&pkt, sizeof(pkt))` → `pop` only on success (sample stays queued if the logger buffer is full). `write_stats()` writes CEMO.
- `libraries/AP_CANEmiLogger/LogStructure.h` — `LOG_IDS_FROM_CANEMI` = `LOG_CEMF_MSG, LOG_CEMO_MSG` (always in the enum); gated `LOG_STRUCTURE_FROM_CANEMI`. `log_CEMF` = 33 B, fmt `QIIBBBBBBII`, labels `TimeUS,TCyc,Id,Bus,DLC,TEC,REC,LEC,Flags,D0,D1` (D0 = B0..B3 little-endian, D1 = B4..B7). `log_CEMO` = 27 B, fmt `QIIIBBBB`, labels `TimeUS,Dropped,Highwater,Backlog,TEC,REC,LEC,Flags`.

## Files modified
- `libraries/AP_Logger/LogStructure.h` — `#include <AP_CANEmiLogger/LogStructure.h>` after the CANManager include; `LOG_IDS_FROM_CANEMI,` in `enum LogMessages` after `LOG_IDS_FROM_CANMANAGER,`; `LOG_STRUCTURE_FROM_CANEMI \` after `LOG_STRUCTURE_FROM_CANMANAGER \`.
- `libraries/AP_HAL_ChibiOS/CanIface.cpp` — `#include <AP_CANEmiLogger/AP_CANEmiLogger.h>`; (a) DWT enable at top of `CANIface::init()` right after `initOnce(true);`: `CoreDebug->DEMCR |= CoreDebug_DEMCR_TRCENA_Msk; if ((DWT->CTRL & DWT_CTRL_CYCCNTENA_Msk)==0){ DWT->CYCCNT=0; DWT->CTRL |= DWT_CTRL_CYCCNTENA_Msk; }` (CMSIS macros confirmed in modules' core_cm4.h; bxCAN-only file, guarded `#if AP_CAN_EMI_LOGGER_ENABLED`). (b) ISR hook at the **top of `handleRxInterrupt()`**, right after the `RFR_FMP_MASK` early-return and **before** anything that touches/clears ESR: one `DWT->CYCCNT` read + one `can_->ESR` read, parse ID/DLC/data from `can_->RxMailbox[fifo_index]` (RIR/RDTR/RDLR/RDHR, mailbox is frozen until the RFOM release later), set flags, `emi->push_sample(s); emi->pulse_sync();`. The existing `pollErrorFlagsFromISR()` (which writes `can_->ESR = 0`) still runs later, after our snapshot — ordering is the critical correctness detail.
- `libraries/AP_CANManager/AP_CANManager.h` — include + member `AP_CANEmiLogger _emi_logger;` (guarded).
- `libraries/AP_CANManager/AP_CANManager.cpp` — `AP_SUBGROUPINFO(_emi_logger, "EMI_", 9, AP_CANManager, AP_CANEmiLogger),` after the `LOGLEVEL`(8) entry; `_emi_logger.init();` near the top of `init()` before the interface bring-up loop. (Wiring via AP_CANManager means every vehicle gets it with no per-vehicle Parameters.cpp/system.cpp edits.)
- `Tools/ardupilotwaf/ardupilotwaf.py` — added `'AP_CANEmiLogger',` to `COMMON_VEHICLE_DEPENDENT_CAN_LIBRARIES` (built only when CAN present; no library wscript needed — sources are globbed).
- `parse_can_esr_logs.py` — rewritten. Parses CEMF → `cemf_<log>.csv` (adds `HiResUS`: unwraps 32-bit TCyc against TimeUS via `--cpu-mhz` (default 168): `est=TimeUS*mhz; d=(TCyc-(est&0xffffffff)) wrapped to int32; HiResUS=(est+d)/mhz`; splits D0/D1 → B0..B7; decodes flags incl. ST 0..3 = none/EWGF/EPVF/BOFF); CEMO → `cano_<log>.csv`; keeps legacy CANF (Lua schema if it has TEC, else the stock AP_CANManager frame-only schema) and CANS. Zero-loss cross-check with `--fps`: `(rows + last CEMO.Dropped) vs elapsed*fps`. Usage: `python parse_can_esr_logs.py 000000XX.BIN --cpu-mhz 168 --fps 5000`.

## Deliberate deviations from the original GPT plan (do not "revert" these)
1. Messages named **CEMF/CEMO, not CANF/CANO** — AP_CANManager already has a compiled-in `CANF` FMT; all FMTs are written at log start, so a duplicate `CANF` name corrupts parsing.
2. Payload packed as **D0/D1 (2×uint32)**, not B0..B7 — the FMT `format` field is 16 chars and `labels` is 64; `QII`+14×`B` = 17 chars would overflow. Parser splits D0/D1 back to bytes.
3. Ring = existing **ObjectBuffer** (the same lock-free SPSC primitive the bxCAN driver's own `rx_queue_` uses in this very ISR; std::atomic head/tail gives the correct data-before-publish ordering) — not a hand-rolled ring/DMB.
4. Ring is **heap-allocated at init only when CAN_EMI_ENABLE=1**; default order 10 (32 kB). The plan's 8192×~13 B default is not viable on the F427's 192 kB.
5. `WriteBlock_first_succeed` (front-end `bool`) — plain `WriteBlock` returns `void`; this was the one compile error found and fixed.
6. DWT enabled in the HAL (`CANIface::init()`, which has `hal.h`/CMSIS) — libraries must not include `hal.h`.
7. Drain via portable `thread_create`, not raw `chThdCreateStatic`, so it also compiles on SITL/Linux.

## Remaining work (in order)
1. Finish the build detached (command above) and confirm the link succeeds; check `arm-none-eabi-size build/CubeBlack/bin/arduplane` / the waf free-RAM summary. Ring is heap → no static RAM change while `CAN_EMI_ENABLE=0`.
2. Optional SITL smoke test of schema/FMT emission (note: feature compiles out if `HAL_NUM_CAN_IFACES==0` on SITL — that is expected, not a bug).
3. Hardware: flash `arduplane.apj`; params `CAN_EMI_ENABLE=1 CAN_P1_DRIVER=1 CAN_P1_BITRATE=1000000 LOG_DISARMED=1 LOG_BACKEND_TYPE=1 SCR_ENABLE=0`; **reboot** (RebootRequired). Expect GCS text `CANEMI: logging 1024-sample ring`.
4. Clean-bus baseline: CEMO `Dropped=0`, `Backlog≈5000`, CEMF `TEC=REC=LEC=0`. Then EMI injection; verify LEC 1..6 and EWGF→EPVF→BOFF progression.
5. Parse logs with the updated `parse_can_esr_logs.py`; the zero-loss proof is `CEMO.Dropped==0` and the `--fps` cross-check.
6. (Thesis/PR hygiene) Feature is compile-guarded by `AP_CAN_EMI_LOGGER_ENABLED` and inert unless `CAN_EMI_ENABLE=1`; ISR path has no locks/allocs/logging. Commit prefix `AP_CANEmiLogger:`; disclose AI assistance in the PR description.
