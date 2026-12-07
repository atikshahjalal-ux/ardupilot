#!/usr/bin/env python3
"""Generate a white/minimal-style diagram for the old broken Lua hardware path."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
from pathlib import Path


OUT = Path(__file__).resolve().parent / "diagram_hardware_broken_flow_light.png"

C_BG = "#ffffff"
C_TEXT = "#000000"
C_SUB = "#444444"
C_BLUE = "#1f5fff"
C_RED = "#ff4d4d"
C_GREEN = "#0f8a4b"


fig, ax = plt.subplots(figsize=(16, 10))
fig.patch.set_facecolor(C_BG)
ax.set_facecolor(C_BG)
ax.set_xlim(0, 16)
ax.set_ylim(0, 10)
ax.axis("off")


def box(x, y, w, h, title, lines, title_color=C_TEXT):
    r = Rectangle((x, y), w, h, facecolor="white", edgecolor="black", linewidth=1.6)
    ax.add_patch(r)
    ax.text(x + w / 2, y + h - 0.18, title, ha="center", va="top",
            fontsize=12, fontweight="bold", color=title_color)
    for i, line in enumerate(lines):
        ax.text(x + 0.15, y + h - 0.52 - i * 0.24, line, ha="left", va="top",
                fontsize=9.1, color=C_SUB)


def arrow(x1, y1, x2, y2, label="", color="black"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=12,
                        linewidth=1.8, color=color)
    ax.add_patch(a)
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label,
                ha="center", va="bottom", fontsize=8.5, color=color, fontweight="bold")


ax.text(8, 9.6, "Custom ArduPilot Hardware Flow — Lua Path", ha="center", va="top",
        fontsize=26, fontweight="bold", color=C_TEXT)
ax.text(8, 9.15, "Why the old hardware-scripting approach failed on Cube Black",
        ha="center", va="top", fontsize=11, color="#666666")

box(0.8, 6.5, 2.6, 1.5, "CubeBlack Boot", ["STM32F427 + ChibiOS", "boots stably", "CAN params applied"], title_color=C_GREEN)
box(4.0, 6.5, 2.8, 1.5, "CAN Driver Init", ["CAN_P1_DRIVER=1", "CAN_D1_PROTOCOL=10", "ESR access works"], title_color=C_GREEN)
box(7.5, 6.5, 2.8, 1.5, "AP_Scripting Init", ["should create Lua VM", "SCR_ENABLE=1", "expected script loading"], title_color=C_BLUE)
box(11.0, 6.5, 2.8, 1.5, "Lua Script", ["can_esr_logger.lua", "/APM/scripts/", "expected CAN log writes"], title_color=C_BLUE)
box(14.1, 6.5, 1.2, 1.5, "Output", ["none"], title_color=C_RED)

arrow(3.4, 7.25, 4.0, 7.25)
arrow(6.8, 7.25, 7.5, 7.25)
arrow(10.3, 7.25, 11.0, 7.25, "expected")
arrow(13.8, 7.25, 14.1, 7.25, "fails", color=C_RED)

box(1.0, 4.0, 6.2, 1.7, "What Worked", [
    "• CubeBlack booted and the CAN interface initialized",
    "• CAN parameters and ESR register access in C++ were functional",
    "• The hardware was therefore not completely dead or misconfigured",
], title_color=C_GREEN)
box(8.0, 4.0, 6.0, 1.7, "What Failed", [
    "• Lua scripts were not reliably found or executed on hardware",
    "• No useful CAN-frame logging appeared in the output logs",
    "• The failure happened at runtime, not at compile time",
], title_color=C_RED)

box(1.0, 1.0, 13.5, 2.2, "Likely Runtime Bottlenecks", [
    "1) scripting scheduler / initialization path on hardware",
    "2) memory pressure or script-heap allocation",
    "3) SD/filesystem path for script discovery or logging output",
    "4) silent failure path with no useful runtime error reporting",
], title_color=C_TEXT)

plt.tight_layout(pad=0.4)
plt.savefig(OUT, dpi=220, bbox_inches="tight", facecolor=C_BG, edgecolor="none")
print(f"Saved: {OUT}")