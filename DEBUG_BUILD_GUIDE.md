# Cube Black Scripting — Debug Build Guide (v4)

## What the log analysis actually proved (corrects v3 assumptions)

The handoff (v3) assumed "scripting is compiled in but not starting." Analysis of
`Result data/Cube Black/00000001.BIN` shows that is **wrong**:

| Evidence | Value | Meaning |
|----------|-------|---------|
| `VER.FWS` | `ArduPlane V4.8.0-dev (54975219)` | The flashed firmware **IS** the custom build (git 54975219 = this repo HEAD). Not a wrong/blank flash. |
| `STAK` thread list | contains `Scripting`, Pri=2, Total=17840 | The **Scripting thread IS created and alive**. |
| `STAK` persistence | `Scripting` seen from 14.8s → 767.1s (338 sightings) | Thread stays alive the **entire** log. Never exits. |
| `STAK.Free` | 17176 / 17840 (only ~664 B used, **constant**) | Thread is parked in a `delay()` — doing almost nothing. |
| `MSG` | 105 msgs, **zero** `Scripting:`/`Lua:` lines | No error path was hit (see below). |
| `SCR_ENABLE` | 1.0 | Enabled. |
| `SCR_HEAP_SIZE` | 65536 (in this log) | Heap param present. |

### Why "no messages" does NOT mean "not starting"

Every scripting failure path emits a `GCS_SEND_TEXT`, and **all** `GCS_SEND_TEXT`
are written to the DataFlash log as `MSG` (`GCS_Common.cpp:2596` →
`AP_Logger::Write_Message`, unconditional). The log has **none** of:

- `Scripting: failed to start` (thread_create failed)
- `Scripting: Unable to allocate memory` (heap alloc failed)
- `Lua: Unable to allocate a heap` / `Lua: Couldn't allocate a lua state`
- `Scripting: stopped` (engine returned)
- any script `gcs:send_text` output

**Conclusion:** the thread started, allocated its heap, entered the engine, and
is sitting in the main loop with `scripts == nullptr` — i.e. **it found no
scripts to run**, which is silent because `SCR_DEBUG_OPTS = 0`. The most likely
physical causes are (a) no `.lua` file was visible in `/APM/scripts` at boot, or
(b) the engine is blocked just before the loop. The debug build below
distinguishes these in one boot.

`SCR_HEAP_SIZE` was **not** the root cause (and 65536 already fits — the F427 has
192KB RAM; the earlier "66560 > 60768" concern was a mis-reading).

---

## Step 0 — Zero-rebuild diagnostic (try this FIRST on current firmware)

No reflash needed. In Mission Planner → Config → Full Parameter List:

1. Set `SCR_DEBUG_OPTS = 3` (bit0 = "No scripts to run" msg, bit1 = runtime msgs).
   This takes effect **immediately**, no reboot required.
2. Watch the Messages tab (or the DataFlash `MSG`s):
   - `Lua: No scripts to run` (1 Hz) → engine is alive, **but sees no scripts**
     → filesystem/path problem (go to Step 2 and check the SD card).
   - `Lua: Running /APM/scripts/test.lua` → scripts ARE running → then the
     script's own `gcs:send_text` should appear; if not, the script is erroring.
   - **Nothing at all** → engine is blocked before the main loop → flash the
     debug build (Step 1) to see exactly where.

## Step 1 — Flash the instrumented debug build

Firmware (already built, with 9 `DEBUG-EMI` breadcrumbs + the CAN-ESR patch):

```
e:\Masters_Project_Thesis\Coding_Project\ardupilot\arduplane_CubeBlack_DEBUG_EMI.apj
```

Flash via Mission Planner → Initial Setup → Install Firmware → **Load custom firmware**
→ pick the `.apj`.

### Breadcrumbs this build prints at boot (all severity INFO → logged + shown in MP)

In order:
1. `Scripting: init called, _enable=1`
2. `Scripting: thread_create ok (stack=17408)`
3. `Scripting: thread started`
4. `Scripting: lua=0x... heap_alloc=1 heap_size=65536`
5. `Lua: run() entered, heap_avail=1`
6. `Lua: lua_newstate ok`
7. `Lua: opendir(/APM/scripts) ok`   ← or `FAILED`
8. `Lua: found script /APM/scripts/test.lua`   ← one per .lua file seen
9. `Lua: run_engine loop start, 1 script(s) queued`

### How to read the result

- **Stops before #4** → heap allocation failing (memory). Lower `SCR_HEAP_SIZE`.
- **#7 = FAILED** → the scripting engine can't open `/APM/scripts`
  (SD not mounted for it / wrong path / FAT issue).
- **#7 ok but no #8 lines** → directory opens but **no `.lua` files are visible**
  to the engine → the files aren't where you think (see Step 2).
- **#8 present, #9 = 0 queued** → files found but **fail to load** (syntax error
  would also print `Lua: Error: ...`).
- **#9 = 1 queued** → engine is about to run the script; `Lua test script loaded!`
  should follow immediately.

## Step 2 — Verify the SD card contents (most likely physical cause)

Pull the SD card and read it on the PC (or use MAVFTP). Confirm:

- Path is exactly `/APM/scripts/` (case-sensitive on FatFS here).
- File is `test.lua` — **not** `test.lua.txt`, not hidden, not 0 bytes.
- Contents are LF-only (the copy in `Pixhawk_logging_scripts\test.lua` has been
  re-written as LF; CRLF is tolerated by Lua but LF is safer).
- After copying files via MAVFTP, **power-cycle** — scripts are only loaded once
  at scripting-thread start, not hot-reloaded.

## Step 3 — Deploy the real logger

Once `test.lua` prints its message, replace it with
`Pixhawk_logging_scripts\can_esr_logger.lua` at `/APM/scripts/can_esr_logger.lua`,
power-cycle, and confirm `CAN-ESR logger started (idx=0)` + `CANF`/`CANS` records
in the log.

---

## Reproducing the build (for reference)

```bash
cd ~/ardupilot
python3 -m pip install --user empy==3.3.4 --break-system-packages   # REQUIRED, see below
./waf configure --board CubeBlack
./waf plane -j8          # 16-core VM: -j8 finishes in ~2 min; use -j2 on slow VMs
cp build/CubeBlack/bin/arduplane.apj /mnt/e/.../arduplane_CubeBlack_DEBUG_EMI.apj
```

### Build gotcha that cost time (now fixed)

`./waf plane | tail` **masks the real exit code** (you get `tail`'s 0). The build
was silently failing with **exit 1** because `Tools/AP_Periph/wscript` does
`sys.exit(1)` when Python module `em` (empy) is missing — and empy had been wiped
from the WSL user site-packages. Symptom: build prints only the ROMFS "Embedding
file …" lines, compiles nothing, exits 1. Fix: install empy (above). Check the
real status with `./waf plane > /tmp/b.log 2>&1; echo $?`.

### Removing the breadcrumbs later

All instrumentation is marked `// DEBUG-EMI:` in
`libraries/AP_Scripting/AP_Scripting.cpp` (4) and
`libraries/AP_Scripting/lua_scripts.cpp` (5). `git diff` those two files and
revert the hunks once diagnosis is done.
