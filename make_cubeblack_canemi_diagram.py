#!/usr/bin/env python3
"""Generate a block/data-flow diagram for the CubeBlack CAN EMI logging approach."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.patheffects as pe
from pathlib import Path


OUT = Path(__file__).resolve().parent / "cubeblack_canemi_dataflow_diagram.png"

BG = "#0d1117"
PANEL = "#161b22"
TEXT = "#e6edf3"
TEXT_DIM = "#9ba7b4"
C_BORDER = "#30363d"

C_EXT = "#3a3a1a"
C_ARDUPILOT = "#1f4b3a"
C_HAL = "#1a3a5c"
C_ISR = "#5c3a1a"
C_LOG = "#4a1a2a"
C_PC = "#2a2a3a"

C_CTRL = "#58a6ff"
C_DATA = "#f0883e"
C_TELEM = "#39c5cf"
C_WARN = "#d29922"


fig, ax = plt.subplots(figsize=(18, 12))
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
ax.set_xlim(0, 18)
ax.set_ylim(0, 12)
ax.axis("off")


def box(x, y, w, h, color, title, lines, edge=C_BORDER, title_size=12, line_size=8.6):
    rect = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.15,rounding_size=0.12",
        facecolor=color, edgecolor=edge, linewidth=1.5, zorder=2,
    )
    ax.add_patch(rect)
    ax.text(x + w / 2, y + h - 0.22, title, ha="center", va="top",
            fontsize=title_size, fontweight="bold", color=TEXT, zorder=3)
    for i, line in enumerate(lines):
        ax.text(x + 0.18, y + h - 0.58 - i * 0.24, line,
                ha="left", va="top", fontsize=line_size,
                color=TEXT_DIM, family="monospace", zorder=3)


def arrow(x1, y1, x2, y2, color=C_CTRL, lw=2.0, label="", rad=0.0, label_offset=(0, 0.12)):
    a = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="->", mutation_scale=12,
        linewidth=lw, color=color, zorder=4,
        connectionstyle=f"arc3,rad={rad}",
    )
    ax.add_patch(a)
    if label:
        mx = (x1 + x2) / 2 + label_offset[0]
        my = (y1 + y2) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="bottom",
                fontsize=8, color=color, fontweight="bold", zorder=5,
                path_effects=[pe.withStroke(linewidth=2, foreground=BG)])


ax.text(9, 11.7, "Cube Black / ArduPilot CAN-EMI Logger — Actual Data & Control Flow",
        ha="center", va="top", fontsize=17, fontweight="bold", color=TEXT)
ax.text(9, 11.35,
        "Current non-Lua approach: ISR-level bxCAN capture + AP_CANEmiLogger ring + DataFlash SD logging",
        ha="center", va="top", fontsize=10.5, color=TEXT_DIM)


# External system
box(0.35, 7.9, 2.9, 2.4, C_EXT, "External Source",
    ["Matek CAN-L431", "DroneCAN / PRBS sender", "29-bit ID + tail byte", "1 Mbps CAN bus"], edge=C_WARN)


# Main ArduPilot container
outer = FancyBboxPatch((3.55, 0.7), 13.9, 10.0, boxstyle="round,pad=0.2",
                       facecolor=PANEL, edgecolor=C_CTRL, linewidth=2.0, zorder=1)
ax.add_patch(outer)
ax.text(10.5, 10.45, "Pixhawk Cube Black — ArduPilot / ArduPlane Runtime",
        ha="center", va="top", fontsize=13, fontweight="bold", color=C_CTRL)


# Top row: init / manager / protocol view
box(4.0, 8.0, 3.2, 1.8, C_ARDUPILOT, "Boot / Init Path",
    ["ArduPilot boots normally", "AP_CANManager::init()", "AP_CANEmiLogger::init() first", "then HAL CAN iface init"], edge="#3fb950")
box(7.6, 8.0, 3.2, 1.8, C_ARDUPILOT, "AP_CANManager",
    ["allocates HAL_CANIface", "binds physical port -> driver", "attaches AP_DroneCAN", "registers EMI subgroup"], edge="#3fb950")
box(11.2, 8.0, 2.8, 1.8, C_ARDUPILOT, "AP_DroneCAN",
    ["normal DroneCAN stack", "node discovery / protocol", "Mission Planner visibility"], edge="#3fb950")
box(14.4, 8.0, 2.6, 1.8, C_ARDUPILOT, "Mission Planner",
    ["node 42 visible", "name detection", "GetNodeInfo / NodeStatus"], edge="#3fb950")


# Middle row: HAL/ISR path
box(4.0, 5.2, 3.2, 2.0, C_HAL, "AP_HAL_ChibiOS::CANIface",
    ["bxCAN init @ 1 Mbps", "RX/TX/SCE IRQ enable", "DWT cycle counter enable", "normal CAN iface for ArduPilot"], edge="#79c0ff")
box(7.6, 5.2, 3.4, 2.0, C_ISR, "RX Interrupt Path",
    ["handleRxInterrupt()", "read RX FIFO frame", "sample DWT->CYCCNT", "sample ESR before clear"], edge="#f0883e")
box(11.4, 5.2, 2.8, 2.0, C_ISR, "Error / SCE Path",
    ["pollErrorFlagsFromISR()", "async bus error/status", "EWGF/EPVF/BOFF capture"], edge="#f0883e")
box(14.6, 5.2, 2.4, 2.0, C_ISR, "CanEmiSample",
    ["TimeUS + TCyc", "ID / DLC / Data", "TEC / REC / LEC", "Flags / Bus index"], edge="#f0883e")


# Bottom row: logger path
box(4.0, 2.1, 3.2, 2.1, C_LOG, "AP_CANEmiLogger Ring",
    ["ObjectBuffer<CanEmiSample>", "lock-free ISR producer", "overflow counted", "never blocks RX ISR"], edge="#f85149")
box(7.7, 2.1, 3.2, 2.1, C_LOG, "Logger Thread",
    ["thread_create(can_emi)", "~1 ms drain cadence", "drain_ring()", "write_stats() @ 1 Hz"], edge="#f85149")
box(11.3, 2.1, 2.9, 2.1, C_LOG, "DataFlash Records",
    ["CEMF = per frame/event", "CEMO = 1 Hz stats", "WriteBlock to logger"], edge="#f85149")
box(14.6, 2.1, 2.4, 2.1, C_PC, "SD / Offline Parse",
    ["APM/LOGS .BIN", "Mission Planner log browser", "parse_can_esr_logs.py"], edge="#8b949e")


# Connections
arrow(3.2, 8.95, 4.0, 8.95, C_DATA, lw=2.3, label="DroneCAN frames on CAN bus")

arrow(5.8, 8.0, 5.8, 7.2, C_CTRL, lw=2.0, label="init before reception")
arrow(7.2, 8.9, 7.6, 8.9, C_CTRL, lw=2.0, label="alloc / bind iface")
arrow(10.8, 8.9, 11.2, 8.9, C_CTRL, lw=2.0, label="protocol driver")
arrow(14.0, 8.9, 14.4, 8.9, C_CTRL, lw=2.0, label="node visible")

arrow(5.6, 5.2, 5.6, 4.25, C_CTRL, lw=2.0, label="enabled ISR capture")
arrow(7.2, 6.2, 7.6, 6.2, C_DATA, lw=2.3, label="received frame")
arrow(11.0, 6.2, 11.4, 6.2, C_TELEM, lw=2.0, label="ESR/SCE state")
arrow(14.2, 6.2, 14.6, 6.2, C_TELEM, lw=2.0, label="packed sample")

arrow(15.8, 5.2, 5.6, 4.2, C_TELEM, lw=2.0, rad=0.08, label="push_sample()", label_offset=(0.2, 0.18))
arrow(7.2, 3.15, 7.7, 3.15, C_TELEM, lw=2.3, label="drain thread reads ring")
arrow(10.9, 3.15, 11.3, 3.15, C_TELEM, lw=2.3, label="CEMF / CEMO")
arrow(14.2, 3.15, 14.6, 3.15, C_TELEM, lw=2.3, label=".BIN log")

arrow(5.6, 5.2, 12.6, 4.2, C_DATA, lw=1.7, rad=-0.08, label="raw frame path into sample", label_offset=(0.2, -0.18))
arrow(12.6, 8.0, 12.6, 7.25, C_CTRL, lw=1.7, label="independent of logger")


# Notes
box(0.4, 0.8, 2.8, 5.5, "#132238", "Key Takeaways",
    [
        "No Lua in current approach",
        "ArduPilot scheduler remains intact",
        "Capture happens in CAN ISR",
        "Logging is deferred via ring",
        "Mission Planner visibility and",
        "EMI logging are separate paths",
        "Thus: node can be visible even",
        "if log persistence is failing",
    ],
    edge="#58a6ff", title_size=11, line_size=8.0,
)


plt.tight_layout(pad=0.5)
plt.savefig(OUT, dpi=220, bbox_inches="tight", facecolor=BG, edgecolor="none")
print(f"Saved: {OUT}")