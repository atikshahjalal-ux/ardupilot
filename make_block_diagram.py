#!/usr/bin/env python3
"""Generate a block diagram PNG for the CAN EMI test platform architecture."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.patheffects as pe

fig, ax = plt.subplots(1, 1, figsize=(16, 12))
ax.set_xlim(0, 16)
ax.set_ylim(0, 12)
ax.axis('off')
fig.patch.set_facecolor('#0d1117')
ax.set_facecolor('#0d1117')

# Color scheme
C_HW = '#1a3a5c'       # hardware - dark blue
C_HAL = '#1a4a3a'      # HAL - dark green
C_SCRIPT = '#3a2a5c'   # scripting - dark purple
C_LUA = '#5c3a1a'      # lua - dark orange
C_LOG = '#4a1a2a'      # logger - dark red
C_PC = '#2a2a3a'       # PC - dark gray
C_EXT = '#3a3a1a'      # external - dark yellow
C_PARAM = '#1a3a3a'    # params - dark teal
C_ARROW = '#58a6ff'    # arrows - light blue
C_ARROW2 = '#f0883e'   # arrows - orange
C_TEXT = '#e6edf3'     # text - white
C_TEXT_DIM = '#8b949e' # dim text
C_BORDER = '#30363d'   # border

def box(x, y, w, h, color, title, lines, title_size=11, line_size=8.5, border_color=None):
    """Draw a rounded box with title and content lines."""
    bc = border_color or C_BORDER
    rect = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.15",
                          facecolor=color, edgecolor=bc, linewidth=1.5, zorder=2)
    ax.add_patch(rect)
    # Title
    ax.text(x + w/2, y + h - 0.28, title, ha='center', va='top',
            fontsize=title_size, fontweight='bold', color=C_TEXT, zorder=3)
    # Content lines
    for i, line in enumerate(lines):
        ax.text(x + 0.25, y + h - 0.65 - i*0.28, line, ha='left', va='top',
                fontsize=line_size, color=C_TEXT_DIM, zorder=3, family='monospace')

def arrow(x1, y1, x2, y2, color=C_ARROW, style='->', lw=2, label='', label_offset=(0, 0.15)):
    """Draw an arrow between two points."""
    arr = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                          color=color, linewidth=lw, zorder=4,
                          connectionstyle='arc3,rad=0')
    ax.add_patch(arr)
    if label:
        mx, my = (x1+x2)/2 + label_offset[0], (y1+y2)/2 + label_offset[1]
        ax.text(mx, my, label, ha='center', va='bottom', fontsize=7.5,
                color=color, fontweight='bold', zorder=5,
                path_effects=[pe.withStroke(linewidth=2, foreground='#0d1117')])

# ============================================================
# TITLE
# ============================================================
ax.text(8, 11.7, 'CAN EMI Test Platform — ESR Register Access via Lua Scripting',
        ha='center', va='top', fontsize=16, fontweight='bold', color=C_TEXT)
ax.text(8, 11.35, 'ArduPilot C++ Patch → Lua Bindings → DataFlash Logging',
        ha='center', va='top', fontsize=11, color=C_TEXT_DIM)

# ============================================================
# EXTERNAL: L431 Transmitter (left side)
# ============================================================
box(0.3, 7.5, 2.8, 2.2, C_EXT, 'L431 Transmitter',
    ['Matek CAN Node',
     'PRBS31 @ 1 Mbps',
     '~5000 FPS',
     'CAN ID 0x123',
     'STM32L431 + bxCAN'],
    border_color='#d29922')

# CAN Bus line
ax.plot([3.3, 4.2], [8.6, 8.6], color='#d29922', linewidth=3, zorder=3)
ax.text(3.75, 8.85, 'CAN Bus', ha='center', fontsize=9, color='#d29922', fontweight='bold')
ax.text(3.75, 8.35, '1 Mbps', ha='center', fontsize=8, color='#d29922')

# ============================================================
# PIXHAWK CUBE BLACK (main container)
# ============================================================
# Outer container
rect = FancyBboxPatch((4.0, 0.8), 11.5, 10.2, boxstyle="round,pad=0.2",
                      facecolor='#161b22', edgecolor='#58a6ff', linewidth=2, zorder=1)
ax.add_patch(rect)
ax.text(9.75, 10.75, 'PIXHAWK CUBE BLACK  (STM32F427 — ChibiOS)',
        ha='center', va='top', fontsize=13, fontweight='bold', color='#58a6ff')

# --- Layer 1: bxCAN Peripheral ---
box(4.5, 8.5, 3.2, 1.8, C_HW, 'bxCAN Peripheral',
    ['ESR Register (0x40006414)',
     'TEC [23:16]  REC [31:24]',
     'LEC [6:4]',
     'BOFF / EPVF / EWGF flags'],
    border_color='#58a6ff')

# --- Layer 2: ChibiOS HAL ---
box(4.5, 6.2, 3.2, 1.8, C_HAL, 'ChibiOS::CANIface',
    ['can_->ESR read',
     'get_tec() / get_rec()',
     'get_lec() / get_bus_state()',
     '(C++ patch — override)'],
    border_color='#3fb950')

# --- Layer 3: AP_HAL Interface ---
box(4.5, 3.9, 3.2, 1.8, C_HAL, 'AP_HAL::CANIface',
    ['virtual get_tec() = 0',
     'virtual get_rec() = 0',
     'virtual get_lec() = 0',
     'virtual get_bus_state() = 0'],
    border_color='#3fb950')

# --- Layer 4: AP_Scripting ---
box(8.3, 6.2, 3.5, 3.8, C_SCRIPT, 'AP_Scripting',
    ['',
     'ScriptingCANSensor',
     '  CAN:get_device(25)',
     '  driver:read_frame()',
     '',
     'Lua Bindings (generated)',
     '  scripting:get_tec(idx)',
     '  scripting:get_rec(idx)',
     '  scripting:get_lec(idx)',
     '  scripting:get_bus_state(idx)',
     '',
     'CAN_D1_PROTOCOL = 2',
     '(Scripting, not DroneCAN)'],
    border_color='#bc8cff')

# --- Layer 5: Lua Script ---
box(12.3, 6.2, 2.8, 3.8, C_LUA, 'Lua Script',
    ['can_esr_logger.lua',
     '',
     'driver = CAN:get_device(25)',
     '',
     'Per received frame:',
     '  frame = driver:read_frame()',
     '  tec = scripting:get_tec(0)',
     '  rec = scripting:get_rec(0)',
     '  lec = scripting:get_lec(0)',
     '  st  = scripting:get_bus_state(0)',
     '  berr = PRBS31_verify(frame)',
     '',
     'logger:write("CANF", ...)'],
    border_color='#f0883e')

# --- Layer 6: DataFlash Logger ---
box(8.3, 1.5, 3.5, 2.0, C_LOG, 'DataFlash Logger (SD Card)',
    ['CANF: per-frame record',
     '  TimeUS, Id, Data[0..7],',
     '  TEC, REC, LEC, ST, BER',
     'CANS: 1 Hz summary',
     '  Frames, Logged, Berr, ...'],
    border_color='#f85149')

# --- Layer 7: Python Parser ---
box(12.3, 1.5, 2.8, 2.0, C_PC, 'Post-Processing (PC)',
    ['parse_can_esr_logs.py',
     '',
     '.BIN → CSV',
     'CANF rows → canf_*.csv',
     'CANS rows → cans_*.csv'],
    border_color='#8b949e')

# ============================================================
# ARROWS — Data flow
# ============================================================

# bxCAN → ChibiOS HAL
arrow(6.1, 8.5, 6.1, 8.0, C_ARROW, lw=2.5, label='ESR reg read')

# ChibiOS HAL → AP_HAL
arrow(6.1, 6.2, 6.1, 5.7, C_ARROW, lw=2.5, label='virtual override')

# AP_HAL → AP_Scripting (horizontal)
arrow(7.7, 4.8, 8.3, 7.0, C_ARROW, lw=2.5, label='C++ wrappers', label_offset=(-0.3, 0.3))

# AP_Scripting → Lua Script
arrow(11.8, 8.1, 12.3, 8.1, C_ARROW2, lw=2.5, label='Lua API')

# Lua Script → DataFlash
arrow(13.7, 6.2, 13.7, 3.5, C_ARROW2, lw=2.5, label='logger:write()', label_offset=(0.5, 0))

# DataFlash → Python Parser
arrow(11.8, 2.5, 12.3, 2.5, C_ARROW, lw=2.5, label='.BIN file')

# CAN bus → bxCAN (from L431)
arrow(4.2, 8.6, 4.5, 9.0, '#d29922', lw=2.5)

# CAN frames → ScriptingCANSensor (from bxCAN, through CAN manager)
arrow(7.7, 9.0, 8.3, 9.0, '#d29922', lw=2, label='CAN frames', label_offset=(0, 0.15))

# ============================================================
# Parameter box (bottom left)
# ============================================================
box(0.3, 1.5, 3.5, 2.5, C_PARAM, 'Parameter Configuration',
    ['SCR_ENABLE = 1',
     'CAN_P1_DRIVER = 1',
     'CAN_P1_BITRATE = 1000000',
     'CAN_D1_PROTOCOL = 2  ← KEY',
     '  (2 = Scripting)',
     '  (1 = DroneCAN ✗)',
     'LOG_DISARMED = 1'],
    border_color='#39c5cf')

# Arrow from params to AP_Scripting
arrow(3.8, 2.8, 8.3, 6.5, '#39c5cf', lw=1.5, style='->', label='')

# ============================================================
# Legend
# ============================================================
legend_y = 0.3
ax.text(0.5, legend_y + 0.3, 'Data Flow:', fontsize=8, color=C_TEXT_DIM, fontweight='bold')
ax.plot([1.8, 2.3], [legend_y + 0.35, legend_y + 0.35], color=C_ARROW, linewidth=2)
ax.text(2.5, legend_y + 0.35, 'ESR values (TEC/REC/LEC/ST)', fontsize=7, color=C_ARROW, va='center')
ax.plot([5.5, 6.0], [legend_y + 0.35, legend_y + 0.35], color=C_ARROW2, linewidth=2)
ax.text(6.2, legend_y + 0.35, 'Lua script control', fontsize=7, color=C_ARROW2, va='center')
ax.plot([8.5, 9.0], [legend_y + 0.35, legend_y + 0.35], color='#d29922', linewidth=2)
ax.text(9.2, legend_y + 0.35, 'CAN frames', fontsize=7, color='#d29922', va='center')

plt.tight_layout(pad=0.5)
plt.savefig(r'e:\Masters_Project_Thesis\Coding_Project\ardupilot\can_esr_block_diagram.png',
            dpi=200, bbox_inches='tight', facecolor='#0d1117', edgecolor='none')
print("Saved: can_esr_block_diagram.png")