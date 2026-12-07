#!/usr/bin/env python3
"""Generate two block diagrams:
1. SITL boot-to-ESR flow (working path)
2. Custom ArduPilot hardware flow (broken path showing scripting failure)
"""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.patheffects as pe

# ============================================================
# Shared style
# ============================================================
C_BG = '#0d1117'
C_TEXT = '#e6edf3'
C_TEXT_DIM = '#8b949e'
C_BORDER = '#30363d'
C_GREEN = '#3fb950'
C_GREEN_BG = '#1a3a2a'
C_RED = '#f85149'
C_RED_BG = '#4a1a1a'
C_ORANGE = '#f0883e'
C_ORANGE_BG = '#3a2a1a'
C_BLUE = '#58a6ff'
C_BLUE_BG = '#1a3a5c'
C_PURPLE = '#bc8cff'
C_PURPLE_BG = '#2a1a4a'
C_YELLOW = '#d29922'
C_YELLOW_BG = '#3a3a1a'
C_TEAL = '#39c5cf'
C_TEAL_BG = '#1a3a3a'
C_GRAY = '#8b949e'
C_GRAY_BG = '#2a2a3a'


def box(ax, x, y, w, h, color, title, lines, title_size=10, line_size=8,
        border_color=None, title_color=None):
    """Draw a rounded box with title and content lines."""
    bc = border_color or C_BORDER
    tc = title_color or C_TEXT
    rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12",
                          facecolor=color, edgecolor=bc, linewidth=1.5, zorder=2)
    ax.add_patch(rect)
    ax.text(x + w/2, y + h - 0.22, title, ha='center', va='top',
            fontsize=title_size, fontweight='bold', color=tc, zorder=3)
    for i, line in enumerate(lines):
        ax.text(x + 0.2, y + h - 0.55 - i*0.26, line, ha='left', va='top',
                fontsize=line_size, color=C_TEXT_DIM, zorder=3, family='monospace')


def arrow(ax, x1, y1, x2, y2, color=C_BLUE, style='->', lw=2, label='',
          label_offset=(0, 0.15), label_size=7.5):
    """Draw an arrow between two points."""
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                          color=color, linewidth=lw, zorder=4,
                          connectionstyle='arc3,rad=0')
    ax.add_patch(arr)
    if label:
        mx, my = (x1+x2)/2 + label_offset[0], (y1+y2)/2 + label_offset[1]
        ax.text(mx, my, label, ha='center', va='bottom', fontsize=label_size,
                color=color, fontweight='bold', zorder=5,
                path_effects=[pe.withStroke(linewidth=2, foreground=C_BG)])


def badge(ax, x, y, text, color, bg_color):
    """Draw a small status badge."""
    rect = FancyBboxPatch((x, y), len(text)*0.09 + 0.3, 0.32,
                          boxstyle="round,pad=0.06",
                          facecolor=bg_color, edgecolor=color, linewidth=1.5, zorder=5)
    ax.add_patch(rect)
    ax.text(x + (len(text)*0.09 + 0.3)/2, y + 0.16, text, ha='center', va='center',
            fontsize=7, fontweight='bold', color=color, zorder=6)


# ============================================================
# DIAGRAM 1: SITL Boot-to-ESR Flow (WORKING)
# ============================================================
fig1, ax1 = plt.subplots(1, 1, figsize=(18, 14))
ax1.set_xlim(0, 18)
ax1.set_ylim(0, 14)
ax1.axis('off')
fig1.patch.set_facecolor(C_BG)
ax1.set_facecolor(C_BG)

ax1.text(9, 13.7, 'SITL Boot-to-ESR Flow — WORKING PATH',
         ha='center', va='top', fontsize=18, fontweight='bold', color=C_GREEN)
ax1.text(9, 13.3, 'How ArduPilot SITL boots, loads scripting, and exposes bxCAN ESR to Lua',
         ha='center', va='top', fontsize=11, color=C_TEXT_DIM)

# --- Row 1: Boot sequence ---
box(ax1, 0.5, 11.0, 2.5, 1.8, C_BLUE_BG, 'SITL Start',
    ['./waf configure --board sitl',
     './waf plane',
     'sim_vehicle.py -v ArduPlane',
     '  --console --map'],
    border_color=C_BLUE)

box(ax1, 3.5, 11.0, 2.5, 1.8, C_BLUE_BG, 'MAVLink Connect',
    ['connect_sitl.py',
     'tcp:127.0.0.1:5760',
     'SITL only boots fully',
     'after MAVLink connects'],
    border_color=C_BLUE)

box(ax1, 6.5, 11.0, 2.5, 1.8, C_BLUE_BG, 'ArduPlane Boot',
    ['AP_HAL_SITL init',
     'Board: SITL (x86)',
     'HAL_PROGRAM_SIZE_LIMIT_KB',
     '  = 4096 (sitl.h)'],
    border_color=C_BLUE)

box(ax1, 9.5, 11.0, 2.5, 1.8, C_GREEN_BG, 'Scripting Init',
    ['AP_SCRIPTING_ENABLED',
     '  = (4096 > 1024) = 1',
     'SCR_ENABLE = 1',
     'Lua VM created'],
    border_color=C_GREEN, title_color=C_GREEN)

box(ax1, 12.5, 11.0, 2.5, 1.8, C_GREEN_BG, 'Load Lua Script',
    ['can_esr_logger.lua',
     'from /APM/scripts/',
     'or ROMFS',
     'Script runs OK'],
    border_color=C_GREEN, title_color=C_GREEN)

box(ax1, 15.5, 11.0, 2.0, 1.8, C_GREEN_BG, 'CAN Device',
    ['CAN:get_device(25)',
     'SIM_CAN_TYPE1=2',
     '(SocketCAN)',
     'Binds to vcan0'],
    border_color=C_GREEN, title_color=C_GREEN)

# Arrows row 1
arrow(ax1, 3.0, 11.9, 3.5, 11.9, C_BLUE, lw=2.5)
arrow(ax1, 6.0, 11.9, 6.5, 11.9, C_BLUE, lw=2.5)
arrow(ax1, 9.0, 11.9, 9.5, 11.9, C_GREEN, lw=2.5)
arrow(ax1, 12.0, 11.9, 12.5, 11.9, C_GREEN, lw=2.5)
arrow(ax1, 15.0, 11.9, 15.5, 11.9, C_GREEN, lw=2.5)

# --- Row 2: CAN data flow ---
box(ax1, 0.5, 8.0, 2.5, 1.8, C_YELLOW_BG, 'PRBS31 Injector',
    ['prbs31_injector.py',
     'Sends to vcan0',
     'CAN ID 0x123',
     '~5000 FPS'],
    border_color=C_YELLOW)

box(ax1, 3.5, 8.0, 2.5, 1.8, C_YELLOW_BG, 'vcan0 (SocketCAN)',
    ['Linux virtual CAN',
     'modprobe vcan',
     'ip link add dev vcan0',
     '  type vcan'],
    border_color=C_YELLOW)

box(ax1, 6.5, 8.0, 2.5, 1.8, C_PURPLE_BG, 'ScriptingCANSensor',
    ['CAN_D1_PROTOCOL=10',
     '(Scripting)',
     'driver:read_frame()',
     'receives from vcan0'],
    border_color=C_PURPLE)

box(ax1, 9.5, 8.0, 2.5, 1.8, C_PURPLE_BG, 'Lua Bindings',
    ['scripting:get_tec(0)',
     'scripting:get_rec(0)',
     'scripting:get_lec(0)',
     'scripting:get_bus_state(0)'],
    border_color=C_PURPLE)

box(ax1, 12.5, 8.0, 2.5, 1.8, C_ORANGE_BG, 'ESR Values (SITL)',
    ['TEC = 0 (no bxCAN)',
     'REC = 0 (no bxCAN)',
     'LEC = 0 (no bxCAN)',
     'ST  = 0 (no bxCAN)'],
    border_color=C_ORANGE)

box(ax1, 15.5, 8.0, 2.0, 1.8, C_GREEN_BG, 'DataFlash Log',
    ['logger:write("CANF")',
     'logger:write("CANS")',
     '19,839 CANF rows',
     '23 CANS rows'],
    border_color=C_GREEN, title_color=C_GREEN)

# Arrows row 2
arrow(ax1, 3.0, 8.9, 3.5, 8.9, C_YELLOW, lw=2.5)
arrow(ax1, 6.0, 8.9, 6.5, 8.9, C_YELLOW, lw=2.5)
arrow(ax1, 9.0, 8.9, 9.5, 8.9, C_PURPLE, lw=2.5)
arrow(ax1, 12.0, 8.9, 12.5, 8.9, C_PURPLE, lw=2.5)
arrow(ax1, 15.0, 8.9, 15.5, 8.9, C_GREEN, lw=2.5)

# --- Row 3: Output ---
box(ax1, 3.5, 5.0, 2.5, 1.8, C_GRAY_BG, '.BIN File',
    ['~/sitl_run/logs/',
     '00000001.BIN',
     'DataFlash format',
     'CANF + CANS msgs'],
    border_color=C_GRAY)

box(ax1, 6.5, 5.0, 2.5, 1.8, C_GRAY_BG, 'Python Parser',
    ['parse_can_esr_logs.py',
     'pymavlink DFReader',
     'Extracts CANF/CANS',
     'Writes CSV files'],
    border_color=C_GRAY)

box(ax1, 9.5, 5.0, 2.5, 1.8, C_GREEN_BG, 'CSV Output',
    ['canf_00000001.csv',
     'cans_00000001.csv',
     '19,839 rows',
     '23 rows'],
    border_color=C_GREEN, title_color=C_GREEN)

# Arrows row 3
arrow(ax1, 16.5, 8.0, 16.5, 6.8, C_GREEN, lw=2.5, label='.BIN', label_offset=(0.3, 0))
arrow(ax1, 16.5, 6.8, 12.0, 5.9, C_GRAY, lw=2.5)
arrow(ax1, 6.0, 5.9, 6.5, 5.9, C_GRAY, lw=2.5)
arrow(ax1, 9.0, 5.9, 9.5, 5.9, C_GREEN, lw=2.5)

# --- Status badges ---
badge(ax1, 0.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)
badge(ax1, 3.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)
badge(ax1, 6.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)
badge(ax1, 9.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)
badge(ax1, 12.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)
badge(ax1, 15.5, 4.0, 'WORKING', C_GREEN, C_GREEN_BG)

# --- Key parameters box ---
box(ax1, 0.5, 1.0, 5.0, 2.5, C_TEAL_BG, 'Key Parameters (SITL)',
    ['SCR_ENABLE = 1        (Lua scripting)',
     'CAN_P1_DRIVER = 1     (CAN1 enabled)',
     'CAN_P1_BITRATE = 1000000  (1 Mbps)',
     'CAN_D1_PROTOCOL = 10  (Scripting, NOT DroneCAN)',
     'LOG_DISARMED = 1      (Log when disarmed)',
     'SIM_CAN_TYPE1 = 2     (SocketCAN → vcan0)'],
    border_color=C_TEAL)

# --- C++ patch box ---
box(ax1, 6.0, 1.0, 5.0, 2.5, C_PURPLE_BG, 'C++ Patch Chain',
    ['AP_HAL::CANIface (virtual getters)',
     '  → ChibiOS::CANIface (override)',
     '    → can_->ESR read (TEC/REC/LEC/ST)',
     '  → AP_Scripting wrappers',
     '    → Lua bindings (generated)',
     '  → scripting:get_tec/rec/lec/bus_state'],
    border_color=C_PURPLE)

# --- Verification box ---
box(ax1, 11.5, 1.0, 5.0, 2.5, C_GREEN_BG, 'Verification Results',
    ['19,839 CANF rows logged',
     '23 CANS rows logged',
     'TEC/REC/LEC/ST = 0 (expected)',
     '  (no bxCAN silicon in SITL)',
     'All 6 parameters confirmed',
     'Script loads and runs correctly'],
    border_color=C_GREEN, title_color=C_GREEN)

plt.tight_layout(pad=0.5)
plt.savefig(r'e:\Masters_Project_Thesis\Coding_Project\ardupilot\diagram_sitl_boot_flow.png',
            dpi=200, bbox_inches='tight', facecolor=C_BG, edgecolor='none')
print("Saved: diagram_sitl_boot_flow.png")
plt.close()


# ============================================================
# DIAGRAM 2: Custom ArduPilot Hardware Flow (BROKEN)
# ============================================================
fig2, ax2 = plt.subplots(1, 1, figsize=(18, 14))
ax2.set_xlim(0, 18)
ax2.set_ylim(0, 14)
ax2.axis('off')
fig2.patch.set_facecolor(C_BG)
ax2.set_facecolor(C_BG)

ax2.text(9, 13.7, 'Custom ArduPilot Hardware Flow — BROKEN PATH',
         ha='center', va='top', fontsize=18, fontweight='bold', color=C_RED)
ax2.text(9, 13.3, 'Cube Black execution path showing where scripting fails to initialize',
         ha='center', va='top', fontsize=11, color=C_TEXT_DIM)

# --- Row 1: Boot sequence ---
box(ax2, 0.5, 11.0, 2.5, 1.8, C_GREEN_BG, 'CubeBlack Boot',
    ['STM32F427 + ChibiOS',
     'Board ID: CubeBlack',
     'Boots stably',
     'No boot-looping'],
    border_color=C_GREEN, title_color=C_GREEN)

box(ax2, 3.5, 11.0, 2.5, 1.8, C_GREEN_BG, 'CAN Driver Init',
    ['CAN_P1_DRIVER = 1',
     'CAN_P1_BITRATE = 1M',
     'CAN_D1_PROTOCOL = 10',
     'Putty: TEC=0, REC=0'],
    border_color=C_GREEN, title_color=C_GREEN)

box(ax2, 6.5, 11.0, 2.5, 1.8, C_GREEN_BG, 'ESR Reads Work',
    ['can_->ESR accessible',
     'TEC/REC/LEC/ST = 0',
     '(clean bus, no errors)',
     'C++ patch functional'],
    border_color=C_GREEN, title_color=C_GREEN)

# --- THE GAP ---
box(ax2, 9.5, 11.0, 2.5, 1.8, C_RED_BG, 'Scripting Init',
    ['AP_SCRIPTING_ENABLED',
     '  = (2048 > 1024) = 1',
     'SCR_ENABLE = 1',
     'BUT: No Lua messages'],
    border_color=C_RED, title_color=C_RED)

box(ax2, 12.5, 11.0, 2.5, 1.8, C_RED_BG, 'Lua Scripts',
    ['can_esr_logger.lua',
     'on SD card at',
     '/APM/scripts/',
     'NEVER LOADS'],
    border_color=C_RED, title_color=C_RED)

box(ax2, 15.5, 11.0, 2.0, 1.8, C_RED_BG, 'No Output',
    ['No CAN-ESR msgs',
     'No CANF/CANS',
     'No Lua STATUSTEXT',
     'Silent failure'],
    border_color=C_RED, title_color=C_RED)

# Arrows row 1
arrow(ax2, 3.0, 11.9, 3.5, 11.9, C_GREEN, lw=2.5)
arrow(ax2, 6.0, 11.9, 6.5, 11.9, C_GREEN, lw=2.5)
arrow(ax2, 9.0, 11.9, 9.5, 11.9, C_RED, lw=2.5, label='GAP', label_offset=(0, 0.3), label_size=10)
arrow(ax2, 12.0, 11.9, 12.5, 11.9, C_RED, lw=2.5)
arrow(ax2, 15.0, 11.9, 15.5, 11.9, C_RED, lw=2.5)

# --- Row 2: What SHOULD happen vs what DOES happen ---
ax2.text(9, 10.3, 'What SHOULD happen (SITL) vs What DOES happen (Hardware)',
         ha='center', va='top', fontsize=12, fontweight='bold', color=C_TEXT)

# Left column: SITL (working)
box(ax2, 0.5, 7.0, 3.5, 2.8, C_GREEN_BG, 'SITL (Working)',
    ['AP_SCRIPTING_ENABLED = 1',
     'HAL_PROGRAM_SIZE_LIMIT_KB = 4096',
     '  (from sitl.h)',
     'Scripting engine starts',
     'Lua VM created',
     'Scripts load from /APM/scripts/',
     'CAN-ESR messages appear'],
    border_color=C_GREEN, title_color=C_GREEN)

# Right column: Hardware (broken)
box(ax2, 4.5, 7.0, 3.5, 2.8, C_RED_BG, 'Hardware (Broken)',
    ['AP_SCRIPTING_ENABLED = 1',
     'HAL_PROGRAM_SIZE_LIMIT_KB = 2048',
     '  (from chibios.h)',
     'Scripting engine SHOULD start',
     'BUT: No Lua messages in log',
     'Scripts never load',
     'Silent failure — no error output'],
    border_color=C_RED, title_color=C_RED)

# --- Row 3: Possible causes ---
ax2.text(9, 6.3, 'Possible Causes (Runtime, not Compile-time)',
         ha='center', va='top', fontsize=12, fontweight='bold', color=C_ORANGE)

box(ax2, 0.5, 3.5, 3.5, 2.5, C_ORANGE_BG, 'Cause 1: Memory',
    ['SCR_HEAP_SIZE = 65536 (64KB)',
     'Free heap = 25KB',
     'Lua VM needs contiguous RAM',
     'malloc may fail silently',
     'Fix: Reduce SCR_HEAP_SIZE'],
    border_color=C_ORANGE)

box(ax2, 4.5, 3.5, 3.5, 2.5, C_ORANGE_BG, 'Cause 2: Filesystem',
    ['SD card not mounted',
     'FATFS init failure',
     '/APM/scripts/ not found',
     'Script file unreadable',
     'Fix: Check SD card detection'],
    border_color=C_ORANGE)

box(ax2, 8.5, 3.5, 3.5, 2.5, C_ORANGE_BG, 'Cause 3: Script Error',
    ['Syntax error in Lua',
     'Script crashes on load',
     'Error not sent to GCS',
     'Silent failure',
     'Fix: Test with test.lua'],
    border_color=C_ORANGE)

box(ax2, 12.5, 3.5, 3.5, 2.5, C_ORANGE_BG, 'Cause 4: Build Config',
    ['AP_SCRIPTING_ENABLED = 0',
     '  (unlikely — code says 1)',
     'HAL_PROGRAM_SIZE_LIMIT_KB',
     '  not defined correctly',
     'Fix: Check hwdef.h'],
    border_color=C_ORANGE)

# --- Row 4: Diagnostic steps ---
ax2.text(9, 2.8, 'Diagnostic Steps (when hardware is available)',
         ha='center', va='top', fontsize=12, fontweight='bold', color=C_BLUE)

box(ax2, 0.5, 0.5, 3.5, 2.0, C_BLUE_BG, 'Step 1: Check Build',
    ['Read hwdef.h for',
     'HAL_PROGRAM_SIZE_LIMIT_KB',
     'Check linker map for',
     'lua_newstate symbol'],
    border_color=C_BLUE)

box(ax2, 4.5, 0.5, 3.5, 2.0, C_BLUE_BG, 'Step 2: Check Memory',
    ['Reduce SCR_HEAP_SIZE',
     'to 32768 or 16384',
     'Check MEMINFO messages',
     'in MAVLink2 or PM log'],
    border_color=C_BLUE)

box(ax2, 8.5, 0.5, 3.5, 2.0, C_BLUE_BG, 'Step 3: Check SD Card',
    ['Verify SD card detected',
     'Check /APM/scripts/ exists',
     'Upload test.lua',
     'Check for Lua messages'],
    border_color=C_BLUE)

box(ax2, 12.5, 0.5, 3.5, 2.0, C_BLUE_BG, 'Step 4: Force Enable',
    ['Add to hwdef.dat:',
     'define AP_SCRIPTING_ENABLED 1',
     'Rebuild and reflash',
     'Test with test.lua'],
    border_color=C_BLUE)

plt.tight_layout(pad=0.5)
plt.savefig(r'e:\Masters_Project_Thesis\Coding_Project\ardupilot\diagram_hardware_broken_flow.png',
            dpi=200, bbox_inches='tight', facecolor=C_BG, edgecolor='none')
print("Saved: diagram_hardware_broken_flow.png")
plt.close()

print("Both diagrams generated successfully!")
