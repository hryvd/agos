#!/usr/bin/env python3
"""
Batangan Grid v3.0 — 38-Pin ESP32 Perfboard Visual Diagram Generator
====================================================================
Generates 5 beginner-friendly high-resolution PNG diagrams in docs/images/perfboard/
tailored specifically for the standard 38-pin ESP32 (ESP32-WROOM-32 / DevKitC V4,
19x2 pins) mounted on a 7x9 cm (32x24 hole, 2.54 mm) double-sided perfboard:
  1. perfboard_parts_visual_guide.png
  2. perfboard_bundok_layout.png
  3. perfboard_kapatagan_layout.png
  4. perfboard_subcircuits_closeup.png
  5. perfboard_enclosure_fit.png
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.transforms as mtransforms

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "images" / "perfboard"
OUT_DIR.mkdir(parents=True, exist_ok=True)

RESISTOR_BANDS = {
    "1k": ("#78350F", "#111827", "#DC2626", "#F59E0B"),     # Brown-Black-Red-Gold
    "4.7k": ("#EAB308", "#7E22CE", "#DC2626", "#F59E0B"),   # Yellow-Violet-Red-Gold
    "10k": ("#78350F", "#111827", "#EA580C", "#F59E0B"),    # Brown-Black-Orange-Gold
    "15k": ("#78350F", "#16A34A", "#EA580C", "#F59E0B"),    # Brown-Green-Orange-Gold
    "18k": ("#78350F", "#64748B", "#EA580C", "#F59E0B"),    # Brown-Gray-Orange-Gold
    "100k": ("#78350F", "#111827", "#EAB308", "#F59E0B"),   # Brown-Black-Yellow-Gold
}


def add_banner(ax: plt.Axes, title: str, subtitle: str, w: float = 100.0, top: float = 65.2) -> None:
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (1.5, top - 5.2),
            w - 3.0,
            4.6,
            boxstyle="round,pad=0.25",
            facecolor="#0F172A",
            edgecolor="none",
            zorder=2,
        )
    )
    ax.text(w / 2.0, top - 2.1, title, color="#FFFFFF", fontsize=14.2, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(w / 2.0, top - 4.0, subtitle, color="#94A3B8", fontsize=9.4, ha="center", va="center", zorder=3)


def draw_resistor_body(
    ax: plt.Axes,
    cx: float,
    cy: float,
    bands: Sequence[str],
    label: str,
    role: str,
    width: float = 6.2,
    height: float = 1.55,
) -> None:
    ax.plot([cx - width * 0.85, cx + width * 0.85], [cy, cy], color="#64748B", lw=2.0, zorder=2)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (cx - width / 2, cy - height / 2),
            width,
            height,
            boxstyle="round,pad=0.15",
            facecolor="#EED9B7",
            edgecolor="#B45309",
            lw=1.1,
            zorder=3,
        )
    )
    offsets = (-width * 0.30, -width * 0.10, width * 0.10, width * 0.32)
    for ox, col in zip(offsets, bands):
        bw = 0.65
        ax.add_patch(mpatches.Rectangle((cx + ox - bw / 2, cy - height / 2 - 0.12), bw, height + 0.24, facecolor=col, edgecolor="none", zorder=4))
    ax.text(cx + width * 0.98, cy + 0.48, label, color="#0F172A", fontsize=8.6, fontweight="bold", va="center", zorder=4)
    ax.text(cx + width * 0.98, cy - 0.52, role, color="#475569", fontsize=7.4, va="center", zorder=4)


# ---------------------------------------------------------------------------
# 1. Parts Visual Identification Guide (38-Pin ESP32 Edition)
# ---------------------------------------------------------------------------
def draw_parts_guide() -> Path:
    fig, ax = plt.subplots(figsize=(16, 10.5), dpi=180, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")

    add_banner(
        ax,
        "BATANGAN GRID v3.0 — 38-PIN ESP32 PERFBOARD PARTS GUIDE",
        "All Other Components Needed Besides Your 38-Pin ESP32 DevKit & Sensors (7×9 cm Double-Sided Perfboard Build)",
    )

    cards = [
        (2.0, 32.8, 30.5, 25.5, "#FFFFFF", "#CBD5E1", "1. 7×9 cm PERFBOARD, 19-PIN SOCKETS & PLUGS", "#0F766E"),
        (34.7, 32.8, 30.5, 25.5, "#FFFFFF", "#CBD5E1", "2. BATTERY POWER & SOLAR DIODE", "#D97706"),
        (67.5, 32.8, 30.5, 25.5, "#FFFFFF", "#CBD5E1", "3. RESISTORS (4-BAND 1/4 W AXIAL)", "#2563EB"),
        (2.0, 4.5, 30.5, 26.2, "#FFFFFF", "#CBD5E1", "4. CAPACITORS (NOISE & ANTI-BROWNOUT)", "#0891B2"),
        (34.7, 4.5, 30.5, 26.2, "#FFFFFF", "#CBD5E1", "5. HIGH-SIDE 5 V SWITCH (GPIO25)", "#7C3AED"),
        (67.5, 4.5, 30.5, 26.2, "#FFFFFF", "#CBD5E1", "6. LED, BUTTON & PINS TO AVOID", "#334155"),
    ]
    for x0, y0, w, h, fc, ec, head, hcol in cards:
        ax.add_patch(mpatches.FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.35", facecolor=fc, edgecolor=ec, lw=1.4, zorder=1))
        ax.add_patch(mpatches.FancyBboxPatch((x0 + 0.4, y0 + h - 3.6), w - 0.8, 3.1, boxstyle="round,pad=0.15", facecolor=hcol, edgecolor="none", zorder=2))
        ax.text(x0 + w / 2, y0 + h - 2.05, head, color="#FFFFFF", fontsize=8.8, fontweight="bold", ha="center", va="center", zorder=3)

    # --- Card 1 ---
    ax.add_patch(mpatches.Rectangle((4.0, 43.2), 14.5, 10.2, facecolor="#059669", edgecolor="#064E3B", lw=1.4, zorder=2))
    for gx in range(11):
        for gy in range(7):
            ax.add_patch(mpatches.Circle((4.85 + gx * 1.28, 44.1 + gy * 1.38), 0.32, facecolor="#FCD34D", edgecolor="#065F46", lw=0.4, zorder=3))
    ax.text(11.25, 41.6, "7×9 cm Perfboard (32×24)", color="#0F172A", fontsize=8.1, fontweight="bold", ha="center")
    ax.add_patch(mpatches.Rectangle((20.0, 48.0), 11.0, 2.2, facecolor="#1E293B", edgecolor="#0F172A", zorder=2))
    for i in range(9):
        ax.add_patch(mpatches.Rectangle((20.5 + i * 1.15, 48.7), 0.65, 0.7, facecolor="#FBBF24", zorder=3))
    ax.text(25.5, 51.3, "2× 19-Pin Female", color="#0F172A", fontsize=7.8, fontweight="bold", ha="center")
    ax.add_patch(mpatches.FancyBboxPatch((20.8, 42.5), 9.2, 3.3, boxstyle="round,pad=0.15", facecolor="#F8FAFC", edgecolor="#475569", lw=1.2, zorder=2))
    for i in range(4):
        ax.plot([22.2 + i * 2.1, 22.2 + i * 2.1], [42.0, 44.6], color="#94A3B8", lw=1.8, zorder=3)
    ax.text(25.4, 41.0, "JST-XH (2.54mm)", color="#0F172A", fontsize=7.8, fontweight="bold", ha="center")
    ax.text(
        3.8,
        34.6,
        "• 2× Double-sided 7×9 cm perfboards (fits 38-pin cleanly)\n"
        "• 4× 1×40 Female strips (cut two 19-pin rows per node)\n"
        "• JST-XH 2/3/4/8-pin plugs + 8× M3×6 standoffs",
        color="#334155",
        fontsize=7.6,
        linespacing=1.42,
    )

    # --- Card 2 ---
    ax.add_patch(mpatches.FancyBboxPatch((36.6, 44.2), 13.0, 8.8, boxstyle="round,pad=0.2", facecolor="#1E40AF", edgecolor="#1E3A8A", lw=1.2, zorder=2))
    ax.add_patch(mpatches.Rectangle((35.8, 47.0), 2.3, 3.2, facecolor="#94A3B8", edgecolor="#475569", zorder=3))
    ax.text(43.2, 49.4, "5V 2A Li-ion\nUPS / Boost", color="#FFFFFF", fontsize=8.1, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(36.7, 45.3, "USB-C IN", color="#BFDBFE", fontsize=6.8, zorder=3)
    ax.text(49.2, 51.3, "OUT 5V+", color="#FCA5A5", fontsize=6.8, ha="right", zorder=3)
    ax.text(49.2, 45.3, "B+ / GND", color="#FDE68A", fontsize=6.8, ha="right", zorder=3)
    ax.add_patch(mpatches.FancyBboxPatch((51.8, 48.2), 11.2, 4.2, boxstyle="round,pad=0.15", facecolor="#0284C7", edgecolor="#0369A1", zorder=2))
    ax.text(57.4, 50.3, "18650 Cell + Holder", color="#FFFFFF", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=3)
    ax.plot([52.5, 62.5], [44.6, 44.6], color="#64748B", lw=2.0, zorder=2)
    ax.add_patch(mpatches.Rectangle((55.0, 43.4), 5.0, 2.4, facecolor="#111827", edgecolor="#000000", zorder=3))
    ax.add_patch(mpatches.Rectangle((58.5, 43.4), 1.0, 2.4, facecolor="#CBD5E1", edgecolor="none", zorder=4))
    ax.text(57.5, 41.8, "1N5819 (Stripe -> UPS)", color="#0F172A", fontsize=7.6, fontweight="bold", ha="center")
    ax.text(
        36.4,
        34.6,
        "• 2× 5V 2A UPS Charger+Boost -> Pin 19 (5V/VIN)\n"
        "• 2× Single 18650 Holders + 3000 mAh protected cells\n"
        "• 1–2× 1N5819 Schottky diodes (blocks night solar drain)",
        color="#334155",
        fontsize=7.6,
        linespacing=1.42,
    )

    # --- Card 3: Resistors ---
    res_specs = [
        (52.2, ("#78350F", "#111827", "#DC2626", "#F59E0B"), "1 kΩ  (×9 total)", "TCRT RC + LED + SW base"),
        (48.8, ("#EAB308", "#7E22CE", "#DC2626", "#F59E0B"), "4.7 kΩ (×4 opt)", "I²C SDA(21)/SCL(22)"),
        (45.4, ("#78350F", "#111827", "#EA580C", "#F59E0B"), "10 kΩ (×8 total)", "Dividers top, DHT, pullups"),
        (42.0, ("#78350F", "#16A34A", "#EA580C", "#F59E0B"), "15 kΩ (×2 Bun)", "5V->3.0V VN(39) & IO34"),
        (38.6, ("#78350F", "#64748B", "#EA580C", "#F59E0B"), "18 kΩ (×1 Kap)", "5V->3.21V JSN ECHO(18)"),
        (35.2, ("#78350F", "#111827", "#EAB308", "#F59E0B"), "100 kΩ (×6–8)", "VBAT VP(36) + SW PD"),
    ]
    for ry, bands, lbl, role in res_specs:
        draw_resistor_body(ax, 73.2, ry, bands, lbl, role)

    # --- Card 4: Capacitors ---
    for cy_c, cx_c, code, lbl_c in [
        (21.2, 6.8, "103", "10 nF (×8 total)\nTCRT5000 & ZMPT\nRC glitch filters"),
        (21.2, 16.5, "104", "100 nF (×6 total)\nADC + 3.3V/5V\nrail decoupling"),
    ]:
        ax.plot([cx_c - 0.8, cx_c - 0.8], [cy_c - 3.6, cy_c], color="#64748B", lw=1.8, zorder=2)
        ax.plot([cx_c + 0.8, cx_c + 0.8], [cy_c - 3.6, cy_c], color="#64748B", lw=1.8, zorder=2)
        ax.add_patch(mpatches.Circle((cx_c, cy_c + 0.8), 2.1, facecolor="#D97706", edgecolor="#92400E", lw=1.2, zorder=3))
        ax.text(cx_c, cy_c + 0.8, code, color="#FFFFFF", fontsize=8.0, fontweight="bold", ha="center", va="center", zorder=4)
        ax.text(cx_c, cy_c - 5.2, lbl_c, color="#0F172A", fontsize=7.5, fontweight="bold", ha="center", va="top", linespacing=1.25)

    cx_e, cy_e = 26.8, 21.8
    ax.plot([cx_e - 0.9, cx_e - 0.9], [cy_e - 4.8, cy_e - 1.5], color="#64748B", lw=2.0, zorder=2)
    ax.plot([cx_e + 0.9, cx_e + 0.9], [cy_e - 3.8, cy_e - 1.5], color="#64748B", lw=2.0, zorder=2)
    ax.add_patch(mpatches.FancyBboxPatch((cx_e - 2.3, cy_e - 1.5), 4.6, 5.4, boxstyle="round,pad=0.2", facecolor="#0F172A", edgecolor="#020617", zorder=3))
    ax.add_patch(mpatches.Rectangle((cx_e + 0.6, cy_e - 1.5), 1.4, 5.4, facecolor="#E2E8F0", zorder=4))
    ax.text(cx_e - 0.9, cy_e + 1.1, "470\nµF", color="#FFFFFF", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=5)
    ax.text(cx_e + 1.3, cy_e + 1.1, "-\n-\n-", color="#0F172A", fontsize=7.0, fontweight="bold", ha="center", va="center", zorder=5)
    ax.text(cx_e - 1.3, cy_e - 4.9, "+ Long", color="#DC2626", fontsize=7.0, fontweight="bold", ha="center")
    ax.text(cx_e + 1.3, cy_e - 4.1, "- Stripe", color="#334155", fontsize=7.0, fontweight="bold", ha="center")
    ax.text(cx_e, 14.5, "470 µF 10V (×1 Kap)\nAnti-brownout @ CAM", color="#0F766E", fontsize=7.4, fontweight="bold", ha="center", va="top")
    ax.text(17.25, 7.3, "Rule: Ceramic caps are non-polarized;\n470 µF '-' stripe MUST connect to GND.", color="#475569", fontsize=7.5, fontweight="bold", ha="center", va="center", linespacing=1.32)

    # --- Card 5: High-Side Switch (GPIO25) ---
    ax.plot([40.0, 40.0], [16.5, 20.5], color="#64748B", lw=1.8, zorder=2)
    ax.plot([42.0, 42.0], [16.5, 20.5], color="#64748B", lw=1.8, zorder=2)
    ax.plot([44.0, 44.0], [16.5, 20.5], color="#64748B", lw=1.8, zorder=2)
    ax.add_patch(mpatches.FancyBboxPatch((39.1, 20.5), 5.8, 3.8, boxstyle="round,pad=0.15", facecolor="#1E293B", edgecolor="#0F172A", zorder=3))
    ax.text(42.0, 22.4, "2N2222A\n(Flat Front)", color="#FFFFFF", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(40.0, 15.2, "E", color="#0F172A", fontsize=8.2, fontweight="bold", ha="center")
    ax.text(42.0, 15.2, "B", color="#2563EB", fontsize=8.2, fontweight="bold", ha="center")
    ax.text(44.0, 15.2, "C", color="#7C3AED", fontsize=8.2, fontweight="bold", ha="center")

    ax.plot([54.0, 54.0], [15.5, 19.8], color="#64748B", lw=2.0, zorder=2)
    ax.plot([57.0, 57.0], [15.5, 19.8], color="#64748B", lw=2.0, zorder=2)
    ax.plot([60.0, 60.0], [15.5, 19.8], color="#64748B", lw=2.0, zorder=2)
    ax.add_patch(mpatches.Rectangle((53.0, 23.6), 8.0, 2.3, facecolor="#94A3B8", edgecolor="#475569", zorder=2))
    ax.add_patch(mpatches.Circle((57.0, 24.8), 0.75, facecolor="#F8FAFC", edgecolor="#475569", zorder=3))
    ax.add_patch(mpatches.Rectangle((53.0, 19.8), 8.0, 3.8, facecolor="#1E293B", edgecolor="#0F172A", zorder=3))
    ax.text(57.0, 21.7, "IRF9540N\n(P-MOS)", color="#FFFFFF", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(54.0, 14.3, "G", color="#7C3AED", fontsize=8.2, fontweight="bold", ha="center")
    ax.text(57.0, 14.3, "D\n(Out)", color="#DC2626", fontsize=7.4, fontweight="bold", ha="center", va="top")
    ax.text(60.0, 14.3, "S\n(+5V)", color="#0F766E", fontsize=7.4, fontweight="bold", ha="center", va="top")
    ax.text(
        36.2,
        6.8,
        "• Driven by GPIO25 (Pin 9) -> MQ135 (Bun) / ESP32-CAM (Kap)\n"
        "• Keeps 5 V loads 0 mA OFF until triggered (safe non-strap pin).",
        color="#334155",
        fontsize=7.3,
        linespacing=1.35,
    )

    # --- Card 6: Status LED, Buttons & Reserved Pins ---
    ax.plot([72.2, 72.2], [17.8, 21.6], color="#64748B", lw=1.8, zorder=2)
    ax.plot([74.2, 74.2], [18.8, 21.6], color="#64748B", lw=1.8, zorder=2)
    ax.add_patch(mpatches.FancyBboxPatch((71.3, 21.6), 3.8, 3.6, boxstyle="round,pad=0.35", facecolor="#22C55E", edgecolor="#15803D", zorder=3))
    ax.text(72.2, 16.6, "+A", color="#15803D", fontsize=7.4, fontweight="bold", ha="center")
    ax.text(74.2, 17.5, "-K", color="#334155", fontsize=7.4, fontweight="bold", ha="center")
    ax.text(73.2, 14.2, "Green LED\n(GPIO2 · P24)", color="#0F172A", fontsize=7.2, fontweight="bold", ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((80.5, 20.6), 5.0, 4.4, boxstyle="round,pad=0.15", facecolor="#CBD5E1", edgecolor="#475569", zorder=2))
    ax.add_patch(mpatches.Circle((83.0, 22.8), 1.3, facecolor="#1E293B", zorder=3))
    ax.text(83.0, 17.5, "Tactile SW1\n(GPIO0 · P25)", color="#0F172A", fontsize=7.2, fontweight="bold", ha="center")

    ax.add_patch(mpatches.Rectangle((89.2, 20.8), 5.8, 4.0, facecolor="#1E293B", edgecolor="#0F172A", zorder=2))
    ax.add_patch(mpatches.Rectangle((90.2, 21.5), 1.8, 2.6, facecolor="#94A3B8", zorder=3))
    ax.text(92.1, 17.5, "Main Power\nSwitch (×2)", color="#0F172A", fontsize=7.2, fontweight="bold", ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((69.0, 5.4), 27.5, 7.2, boxstyle="round,pad=0.18", facecolor="#FFF1F2", edgecolor="#E11D48", lw=1.1, zorder=2))
    ax.text(
        82.75,
        9.0,
        "DO NOT CONNECT ON 38-PIN ESP32:\n"
        "• GPIO6–11 (CMD/SD2/SD3/CLK/SD0/SD1 = Flash)\n"
        "• GPIO12 (boot volt strap) & TX0/RX0 (USB)\n"
        "• Pin 32 = NC on V4 (use Pin 14 / 38 for GND)",
        color="#9F1239",
        fontsize=7.2,
        fontweight="bold",
        ha="center",
        va="center",
        linespacing=1.32,
    )

    out_p = OUT_DIR / "perfboard_parts_visual_guide.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


# ---------------------------------------------------------------------------
# Shared 7x9 cm (32x24 Hole) Perfboard + Physical Component Primitives
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class PerfGrid:
    x0: float
    y0: float
    dx: float
    dy: float
    cols: int = 32
    rows: int = 24

    def xy(self, c: float, r: float) -> Tuple[float, float]:
        return (self.x0 + c * self.dx, self.y0 + r * self.dy)


def _solder_pad(ax: plt.Axes, x: float, y: float, z: int = 7) -> None:
    ax.add_patch(mpatches.Circle((x, y), 0.34, facecolor="#CBD5E1", edgecolor="#475569", lw=0.45, zorder=z))


def _silk_badge(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    color: str = "#0F172A",
    bg: str = "#FFFFFF",
    edge: str = "#CBD5E1",
    fontsize: float = 5.4,
    ha: str = "center",
    va: str = "center",
    z: int = 12,
) -> None:
    if not text:
        return
    ax.text(
        x,
        y,
        text,
        color=color,
        fontsize=fontsize,
        fontweight="bold",
        ha=ha,
        va=va,
        bbox=dict(facecolor=bg, edgecolor=edge, alpha=0.94, lw=0.55, boxstyle="round,pad=0.10"),
        zorder=z,
    )


def route_trace(
    ax: plt.Axes,
    g: PerfGrid,
    points_cr: Sequence[Tuple[float, float]],
    color: str = "#0F766E",
    lw: float = 1.65,
    linestyle: str = "-",
    end_dots: bool = False,
    z: int = 4,
) -> None:
    xs = [g.x0 + c * g.dx for c, _ in points_cr]
    ys = [g.y0 + r * g.dy for _, r in points_cr]
    ax.plot(xs, ys, color=color, lw=lw, linestyle=linestyle, solid_capstyle="round", solid_joinstyle="round", zorder=z)
    if end_dots and points_cr:
        for px, py in ((xs[0], ys[0]), (xs[-1], ys[-1])):
            ax.add_patch(mpatches.Circle((px, py), 0.28, facecolor=color, edgecolor="#0F172A", lw=0.35, zorder=z + 1))


def place_axial_resistor(
    ax: plt.Axes,
    g: PerfGrid,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    value_key: str,
    label: str = "",
    label_pos: str = "above",
    label_dist: float = 0.88,
    dashed: bool = False,
    z: int = 8,
) -> None:
    x1, y1 = g.xy(*p1)
    x2, y2 = g.xy(*p2)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    ang_deg = math.degrees(math.atan2(y2 - y1, x2 - x1))
    dist = math.hypot(x2 - x1, y2 - y1)

    ax.plot([x1, x2], [y1, y2], color="#E2E8F0", lw=1.7, zorder=z - 1)
    _solder_pad(ax, x1, y1, z=z)
    _solder_pad(ax, x2, y2, z=z)

    body_len = min(max(dist * 0.62, g.dx * 1.45), g.dx * 2.15)
    body_h = g.dy * 0.46
    trans = mtransforms.Affine2D().rotate_around(cx, cy, math.radians(ang_deg)) + ax.transData

    body = mpatches.FancyBboxPatch(
        (cx - body_len / 2.0, cy - body_h / 2.0),
        body_len,
        body_h,
        boxstyle="round,pad=0.05",
        facecolor="#F1DEC0" if not dashed else "#FEF3C7",
        edgecolor="#92400E" if not dashed else "#D97706",
        lw=0.95,
        linestyle="--" if dashed else "-",
        zorder=z + 1,
    )
    body.set_transform(trans)
    ax.add_patch(body)

    bands = RESISTOR_BANDS[value_key]
    offsets = (-body_len * 0.30, -body_len * 0.11, body_len * 0.08, body_len * 0.30)
    bw = body_len * 0.11
    for ox, col in zip(offsets, bands):
        rect = mpatches.Rectangle(
            (cx + ox - bw / 2.0, cy - body_h / 2.0 - 0.04),
            bw,
            body_h + 0.08,
            facecolor=col,
            edgecolor="none",
            zorder=z + 2,
        )
        rect.set_transform(trans)
        ax.add_patch(rect)

    if label:
        pos_map = {
            "above": (cx, cy + label_dist, "center", "bottom"),
            "below": (cx, cy - label_dist, "center", "top"),
            "left": (cx - body_len * 0.56 - 0.35, cy, "right", "center"),
            "right": (cx + body_len * 0.56 + 0.35, cy, "left", "center"),
            "center": (cx, cy, "center", "center"),
        }
        lx, ly, ha, va = pos_map[label_pos]
        _silk_badge(ax, lx, ly, label, color="#78350F" if dashed else "#0F172A", edge="#F59E0B" if dashed else "#94A3B8", fontsize=5.15, ha=ha, va=va, z=z + 4)


def place_ceramic_cap(
    ax: plt.Axes,
    g: PerfGrid,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    value: str = "10nF",
    label_pos: str = "left",
    z: int = 9,
) -> None:
    x1, y1 = g.xy(*p1)
    x2, y2 = g.xy(*p2)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    ang_deg = math.degrees(math.atan2(y2 - y1, x2 - x1))

    ax.plot([x1, x2], [y1, y2], color="#CBD5E1", lw=1.4, zorder=z - 1)
    _solder_pad(ax, x1, y1, z=z)
    _solder_pad(ax, x2, y2, z=z)

    is_100n = "100" in value
    fc = "#F59E0B" if is_100n else "#D97706"
    ec = "#92400E" if is_100n else "#78350F"

    trans = mtransforms.Affine2D().rotate_around(cx, cy, math.radians(ang_deg)) + ax.transData
    disc = mpatches.FancyBboxPatch(
        (cx - g.dx * 0.34, cy - g.dy * 0.22),
        g.dx * 0.68,
        g.dy * 0.44,
        boxstyle="round,pad=0.10",
        facecolor=fc,
        edgecolor=ec,
        lw=0.95,
        zorder=z + 1,
    )
    disc.set_transform(trans)
    ax.add_patch(disc)

    off = 0.95
    pos_map = {
        "left": (cx - off, cy, "right", "center"),
        "right": (cx + off, cy, "left", "center"),
        "above": (cx, cy + off * 0.85, "center", "bottom"),
        "below": (cx, cy - off * 0.85, "center", "top"),
    }
    lx, ly, ha, va = pos_map[label_pos]
    _silk_badge(ax, lx, ly, value, color="#78350F", bg="#FEF3C7", edge="#D97706", fontsize=4.9, ha=ha, va=va, z=z + 3)


def place_electrolytic_cap(
    ax: plt.Axes,
    g: PerfGrid,
    pos_plus: Tuple[float, float],
    pos_minus: Tuple[float, float],
    label: str = "470µF\n10V",
    radius: float = 2.15,
    z: int = 10,
) -> None:
    xp, yp = g.xy(*pos_plus)
    xm, ym = g.xy(*pos_minus)
    cx, cy = (xp + xm) / 2.0, (yp + ym) / 2.0
    ang_minus = math.degrees(math.atan2(ym - cy, xm - cx))

    _solder_pad(ax, xp, yp, z=z)
    _solder_pad(ax, xm, ym, z=z)
    ax.add_patch(mpatches.Circle((cx, cy), radius, facecolor="#0F172A", edgecolor="#94A3B8", lw=1.35, zorder=z + 1))
    # White '-' polarity crescent aligned directly toward the '-' pin!
    ax.add_patch(mpatches.Wedge((cx, cy), radius * 0.96, ang_minus - 42, ang_minus + 42, width=radius * 0.36, facecolor="#E2E8F0", edgecolor="none", zorder=z + 2))
    ax.text(cx, cy + 0.15, label, color="#FFFFFF", fontsize=5.3, fontweight="bold", ha="center", va="center", zorder=z + 3)
    ax.text(xp + 0.55, yp + 0.15, "+", color="#EF4444", fontsize=7.0, fontweight="bold", ha="left", va="center", zorder=z + 3)
    ax.text(xm + 0.55, ym - 0.15, "–", color="#F8FAFC", fontsize=7.5, fontweight="bold", ha="left", va="center", zorder=z + 3)


def place_axial_diode(
    ax: plt.Axes,
    g: PerfGrid,
    p_anode: Tuple[float, float],
    p_cathode: Tuple[float, float],
    label: str = "D1 1N5819",
    label_pos: str = "above",
    z: int = 9,
) -> None:
    x1, y1 = g.xy(*p_anode)
    x2, y2 = g.xy(*p_cathode)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    ang_deg = math.degrees(math.atan2(y2 - y1, x2 - x1))

    ax.plot([x1, x2], [y1, y2], color="#E2E8F0", lw=1.8, zorder=z - 1)
    _solder_pad(ax, x1, y1, z=z)
    _solder_pad(ax, x2, y2, z=z)

    blen = g.dx * 1.45
    bh = g.dy * 0.62
    trans = mtransforms.Affine2D().rotate_around(cx, cy, math.radians(ang_deg)) + ax.transData
    body = mpatches.FancyBboxPatch((cx - blen / 2, cy - bh / 2), blen, bh, boxstyle="round,pad=0.04", facecolor="#111827", edgecolor="#64748B", lw=0.95, zorder=z + 1)
    body.set_transform(trans)
    ax.add_patch(body)
    band = mpatches.Rectangle((cx + blen * 0.20, cy - bh / 2), blen * 0.22, bh, facecolor="#E2E8F0", edgecolor="none", zorder=z + 2)
    band.set_transform(trans)
    ax.add_patch(band)

    ly = cy + (0.95 if label_pos == "above" else -0.95)
    va = "bottom" if label_pos == "above" else "top"
    _silk_badge(ax, cx, ly, label, color="#0F172A", bg="#FEF3C7", edge="#D97706", fontsize=5.15, va=va, z=z + 3)


def place_to92(
    ax: plt.Axes,
    g: PerfGrid,
    p_e: Tuple[float, float],
    p_b: Tuple[float, float],
    p_c: Tuple[float, float],
    label: str = "Q1 2N2222A",
    z: int = 9,
) -> None:
    pts = [g.xy(*p) for p in (p_e, p_b, p_c)]
    for px, py in pts:
        _solder_pad(ax, px, py, z=z)
    cx, cy = pts[1]
    body = mpatches.FancyBboxPatch((cx - g.dx * 1.15, cy - g.dy * 0.28), g.dx * 2.3, g.dy * 0.78, boxstyle="round,pad=0.08", facecolor="#1E293B", edgecolor="#94A3B8", lw=0.95, zorder=z + 1)
    ax.add_patch(body)
    for (px, py), pl in zip(pts, ("E", "B", "C")):
        ax.text(px, py + g.dy * 0.14, pl, color="#FDE047", fontsize=5.0, fontweight="bold", ha="center", va="center", zorder=z + 2)
    _silk_badge(ax, cx, cy + g.dy * 0.72, label, color="#4C1D95", bg="#EDE9FE", edge="#7C3AED", fontsize=5.0, va="bottom", z=z + 3)


def place_to220(
    ax: plt.Axes,
    g: PerfGrid,
    p_g: Tuple[float, float],
    p_d: Tuple[float, float],
    p_s: Tuple[float, float],
    label: str = "Q2 IRF9540N",
    z: int = 9,
) -> None:
    pts = [g.xy(*p) for p in (p_g, p_d, p_s)]
    for px, py in pts:
        _solder_pad(ax, px, py, z=z)
    cx, cy = pts[1]
    # Metal tab on top (facing away from pins), black epoxy body straddling pins
    ax.add_patch(mpatches.Rectangle((cx - g.dx * 1.25, cy + g.dy * 0.75), g.dx * 2.5, g.dy * 0.65, facecolor="#94A3B8", edgecolor="#475569", lw=0.85, zorder=z + 1))
    ax.add_patch(mpatches.Circle((cx, cy + g.dy * 1.08), 0.34, facecolor="#047857", edgecolor="#475569", lw=0.6, zorder=z + 2))
    ax.add_patch(mpatches.Rectangle((cx - g.dx * 1.25, cy + g.dy * 0.05), g.dx * 2.5, g.dy * 0.72, facecolor="#0F172A", edgecolor="#64748B", lw=0.95, zorder=z + 2))
    for (px, py), pl in zip(pts, ("G", "D", "S")):
        ax.text(px, py - g.dy * 0.36, pl, color="#FFFFFF", fontsize=4.8, fontweight="bold", ha="center", va="top", bbox=dict(facecolor="#334155", edgecolor="none", pad=0.06), zorder=z + 3)
    _silk_badge(ax, cx, cy + g.dy * 1.55, label, color="#FFFFFF", bg="#7C3AED", edge="#4C1D95", fontsize=5.1, va="bottom", z=z + 4)


def place_led_3mm(
    ax: plt.Axes,
    g: PerfGrid,
    p_anode: Tuple[float, float],
    p_cathode: Tuple[float, float],
    label: str = "LED1\n(P24)",
    z: int = 9,
) -> None:
    xa, ya = g.xy(*p_anode)
    xk, yk = g.xy(*p_cathode)
    cx, cy = (xa + xk) / 2.0, (ya + yk) / 2.0
    _solder_pad(ax, xa, ya, z=z)
    _solder_pad(ax, xk, yk, z=z)
    ax.add_patch(mpatches.Circle((cx, cy), 1.02, facecolor="#22C55E", edgecolor="#14532D", lw=1.2, zorder=z + 1))
    ax.add_patch(mpatches.Circle((cx - 0.25, cy + 0.25), 0.32, facecolor="#86EFAC", edgecolor="none", zorder=z + 2))
    ax.text(xa, ya + 0.55, "+", color="#86EFAC", fontsize=6.4, fontweight="bold", ha="center", zorder=z + 3)
    ax.text(xk, yk - 0.65, "–", color="#FFFFFF", fontsize=6.8, fontweight="bold", ha="center", va="top", zorder=z + 3)
    _silk_badge(ax, cx - 1.25, cy, label, color="#14532D", bg="#DCFCE7", edge="#16A34A", fontsize=4.9, ha="right", z=z + 4)


def place_tactile_sw(
    ax: plt.Axes,
    g: PerfGrid,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    label: str = "SW1\n(P25)",
    z: int = 9,
) -> None:
    x1, y1 = g.xy(*p1)
    x2, y2 = g.xy(*p2)
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    for px, py in ((x1, y1), (x2, y1), (x1, y2), (x2, y2)):
        _solder_pad(ax, px, py, z=z)
    w = max(abs(x2 - x1), g.dx * 1.8) + 0.45
    h = max(abs(y2 - y1), g.dy * 1.8) + 0.45
    ax.add_patch(mpatches.FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle="round,pad=0.06", facecolor="#E2E8F0", edgecolor="#475569", lw=1.1, zorder=z + 1))
    ax.add_patch(mpatches.Circle((cx, cy), min(w, h) * 0.27, facecolor="#0F172A", edgecolor="#64748B", lw=0.8, zorder=z + 2))
    _silk_badge(ax, cx, cy - h / 2 - 0.35, label, color="#0F172A", bg="#F8FAFC", edge="#475569", fontsize=4.9, va="top", z=z + 4)


def place_jst_xh(
    ax: plt.Axes,
    g: PerfGrid,
    pins_cr: Sequence[Tuple[float, float]],
    pin_names: Sequence[str],
    connector_id: str,
    title: str,
    color: str,
    orientation: str = "vertical",
    callout_x: float = 82.8,
    callout_y: float = None,
    z: int = 8,
) -> None:
    xs = [g.x0 + c * g.dx for c, _ in pins_cr]
    ys = [g.y0 + r * g.dy for _, r in pins_cr]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    if orientation == "vertical":
        pad_x_l, pad_x_r = g.dx * 0.42, g.dx * 1.10
        pad_y_b, pad_y_t = g.dy * 0.52, g.dy * 0.52
    else:
        pad_x_l, pad_x_r = g.dx * 0.54, g.dx * 0.54
        pad_y_b, pad_y_t = g.dy * 0.96, g.dy * 0.42

    ax.add_patch(
        mpatches.FancyBboxPatch(
            (min_x - pad_x_l, min_y - pad_y_b),
            (max_x - min_x) + pad_x_l + pad_x_r,
            (max_y - min_y) + pad_y_b + pad_y_t,
            boxstyle="round,pad=0.06",
            facecolor="#F8FAFC",
            edgecolor=color,
            lw=1.55,
            zorder=z,
        )
    )
    for (px, py), pname in zip(zip(xs, ys), pin_names):
        ax.add_patch(mpatches.Rectangle((px - 0.25, py - 0.25), 0.50, 0.50, facecolor="#F59E0B", edgecolor="#78350F", lw=0.5, zorder=z + 1))
        if orientation == "vertical":
            ax.text(px + 0.42, py, pname, color="#0F172A", fontsize=4.3, fontweight="bold", ha="left", va="center", zorder=z + 2)
        else:
            ax.text(px, py - 0.42, pname, color="#0F172A", fontsize=4.2, fontweight="bold", ha="center", va="top", zorder=z + 2)

    if callout_y is None:
        callout_y = (min_y + max_y) / 2.0
    ax.plot([max_x + pad_x_r + 0.08, callout_x - 0.15], [(min_y + max_y) / 2.0, callout_y], color=color, lw=1.25, linestyle=":", zorder=z)

    box_h = max(3.6, 1.5 + 0.9 * len(pin_names) * 0.52)
    box_w = 9.2
    ax.add_patch(mpatches.FancyBboxPatch((callout_x, callout_y - box_h / 2.0), box_w, box_h, boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor=color, lw=1.3, zorder=z + 1))
    ax.text(callout_x + box_w / 2.0, callout_y + box_h * 0.23, connector_id, color=color, fontsize=5.85, fontweight="bold", ha="center", va="center", zorder=z + 2)
    ax.text(callout_x + box_w / 2.0, callout_y - box_h * 0.17, title, color="#334155", fontsize=4.85, fontweight="bold", ha="center", va="center", linespacing=1.18, zorder=z + 2)


def draw_perfboard_base_7x9(ax: plt.Axes, cols: int = 32, rows: int = 24) -> PerfGrid:
    pitch = 2.15
    bx0, by0 = 8.2, 7.6
    x_pad, y_pad = 3.55, 2.85
    bw = (cols - 1) * pitch + 2 * x_pad
    bh = (rows - 1) * pitch + 2 * y_pad

    ax.add_patch(mpatches.FancyBboxPatch((bx0, by0), bw, bh, boxstyle="round,pad=0.35", facecolor="#047857", edgecolor="#064E3B", lw=2.3, zorder=1))
    for hx, hy in (
        (bx0 + 1.6, by0 + 1.6),
        (bx0 + bw - 1.6, by0 + 1.6),
        (bx0 + 1.6, by0 + bh - 1.6),
        (bx0 + bw - 1.6, by0 + bh - 1.6),
    ):
        ax.add_patch(mpatches.Circle((hx, hy), 0.98, facecolor="#F8FAFC", edgecolor="#FBBF24", lw=1.5, zorder=2))

    x_start = bx0 + x_pad
    y_start = by0 + y_pad
    x_end = x_start + (cols - 1) * pitch

    for c in range(cols):
        px = x_start + c * pitch
        for r in range(rows):
            py = y_start + r * pitch
            ax.add_patch(mpatches.Circle((px, py), 0.35, facecolor="#F59E0B", edgecolor="#78350F", lw=0.22, zorder=2))
            ax.add_patch(mpatches.Circle((px, py), 0.13, facecolor="#064E3B", zorder=2))

    y_5v = y_start + (rows - 1) * pitch
    y_3v3 = y_start + (rows - 2) * pitch
    y_gnd = y_start

    ax.plot([x_start, x_end], [y_5v, y_5v], color="#EF4444", lw=3.8, alpha=0.94, zorder=3)
    ax.plot([x_start, x_end], [y_3v3, y_3v3], color="#F97316", lw=3.8, alpha=0.94, zorder=3)
    ax.plot([x_start, x_end], [y_gnd, y_gnd], color="#0F172A", lw=4.0, alpha=0.95, zorder=3)

    ax.text(bx0 - 0.7, y_5v, "+5V BUS", color="#DC2626", fontsize=7.6, fontweight="bold", ha="right", va="center")
    ax.text(bx0 - 0.7, y_3v3, "+3.3V BUS", color="#EA580C", fontsize=7.6, fontweight="bold", ha="right", va="center")
    ax.text(bx0 - 0.7, y_gnd, "GND BUS", color="#0F172A", fontsize=7.6, fontweight="bold", ha="right", va="center")

    for c in range(cols):
        if c % 2 == 0 or c in (5, 23, 31):
            ax.text(x_start + c * pitch, by0 + bh + 0.65, f"C{c+1}", color="#64748B", fontsize=5.8, ha="center", va="bottom", fontfamily="monospace")
    for r in range(rows):
        if r in (0, 22, 23):
            continue
        if r % 2 == 0 or r in (5, 6, 16):
            ax.text(bx0 - 0.55, y_start + r * pitch, f"R{rows - r}", color="#64748B", fontsize=5.8, ha="right", va="center", fontfamily="monospace")

    return PerfGrid(x0=x_start, y0=y_start, dx=pitch, dy=pitch, cols=cols, rows=rows)


def draw_esp32_38pin_block(
    ax: plt.Axes,
    g: PerfGrid,
    top_pins_19_to_1: Sequence[Tuple[int, str, str, bool]],
    bot_pins_20_to_38: Sequence[Tuple[int, str, str, bool]],
) -> None:
    """
    Draw exact 19-pin x 2-row 38-pin ESP32-DevKitC socket footprint on C6..C24 (c=5..23),
    r_top=16 (P19..P1), r_bot=6 (P20..P38). Pin labels stay inside the DevKit body outline so
    perimeter rows (r=17..21 and r=1..5) remain completely unobstructed for physical parts & traces!
    """
    c_left = 5
    c_right = c_left + 18
    r_top = 16
    r_bot = 6

    px0 = g.x0 + c_left * g.dx - 0.95
    py0 = g.y0 + r_bot * g.dy - 0.95
    pw = (c_right - c_left) * g.dx + 1.90
    ph = (r_top - r_bot) * g.dy + 1.90

    for rr in (r_top, r_bot):
        ax.add_patch(mpatches.Rectangle((px0 + 0.25, g.y0 + rr * g.dy - 0.58), pw - 0.5, 1.16, facecolor="#0F172A", edgecolor="#475569", zorder=5))

    ax.add_patch(
        mpatches.FancyBboxPatch(
            (px0, py0 + 0.45),
            pw,
            ph - 0.9,
            boxstyle="round,pad=0.22",
            facecolor="#1E293B",
            edgecolor="#94A3B8",
            lw=1.7,
            alpha=0.80,
            zorder=6,
        )
    )
    # USB connector on left & WROOM shield bay on right (middle vertical band only!)
    ymid = py0 + ph / 2.0
    ax.add_patch(mpatches.Rectangle((px0 - 1.35, ymid - 1.55), 2.15, 3.1, facecolor="#CBD5E1", edgecolor="#475569", lw=1.2, zorder=7))
    ax.text(px0 - 0.28, ymid, "USB", color="#0F172A", fontsize=5.9, fontweight="bold", ha="center", va="center", zorder=8)

    ax.add_patch(mpatches.Rectangle((px0 + pw - 4.7, ymid - 2.1), 4.2, 4.2, facecolor="#0F172A", edgecolor="#38BDF8", lw=1.0, linestyle="--", alpha=0.88, zorder=7))
    ax.text(px0 + pw - 2.6, ymid, "WROOM\nANT", color="#7DD3FC", fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=8)

    ax.text(
        px0 + pw * 0.45,
        ymid,
        "38-Pin ESP32-WROOM-32 (19×2 Headers · C6..C24)\n"
        "Top: P19(5V)->P1(3V3) | Bot: P20->P38(GND) | Center Clear",
        color="#F8FAFC",
        fontsize=6.5,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=8,
        linespacing=1.32,
    )

    for offset, (pin_num, lbl, col_hex, active) in enumerate(top_pins_19_to_1):
        cx = g.x0 + (c_left + offset) * g.dx
        py = g.y0 + r_top * g.dy
        if active:
            ax.add_patch(mpatches.Circle((cx, py), 0.42, facecolor="#FBBF24", edgecolor="#0F172A", lw=0.65, zorder=9))
            ax.text(
                cx,
                py - 0.72,
                f"P{pin_num}:{lbl}",
                color=col_hex,
                fontsize=5.2,
                fontweight="bold",
                ha="center",
                va="top",
                rotation=-52,
                zorder=10,
            )
        else:
            ax.add_patch(mpatches.Circle((cx, py), 0.25, facecolor="#475569", edgecolor="#0F172A", lw=0.45, zorder=9))

    for offset, (pin_num, lbl, col_hex, active) in enumerate(bot_pins_20_to_38):
        cx = g.x0 + (c_left + offset) * g.dx
        py = g.y0 + r_bot * g.dy
        if active:
            ax.add_patch(mpatches.Circle((cx, py), 0.42, facecolor="#FBBF24", edgecolor="#0F172A", lw=0.65, zorder=9))
            ax.text(
                cx,
                py + 0.72,
                f"P{pin_num}:{lbl}",
                color=col_hex,
                fontsize=5.2,
                fontweight="bold",
                ha="center",
                va="bottom",
                rotation=52,
                zorder=10,
            )
        else:
            ax.add_patch(mpatches.Circle((cx, py), 0.25, facecolor="#475569", edgecolor="#0F172A", lw=0.45, zorder=9))


def hole_str(c: float, r: float, rows: int = 24) -> str:
    return f"C{int(round(c)) + 1},R{rows - int(round(r))}"


def draw_zone_frame(
    ax: plt.Axes,
    g: PerfGrid,
    c1: float,
    r1: float,
    c2: float,
    r2: float,
    title: str,
    edge_color: str = "#A7F3D0",
    title_y_top: bool = True,
) -> None:
    x1, y1 = g.xy(c1, r1)
    x2, y2 = g.xy(c2, r2)
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (min(x1, x2) - 0.55, min(y1, y2) - 0.55),
            abs(x2 - x1) + 1.10,
            abs(y2 - y1) + 1.10,
            boxstyle="round,pad=0.12",
            facecolor="none",
            edgecolor=edge_color,
            lw=0.95,
            linestyle="--",
            alpha=0.65,
            zorder=3,
        )
    )
    tx = (min(x1, x2) + max(x1, x2)) / 2.0
    ty = max(y1, y2) + 0.72 if title_y_top else min(y1, y2) - 0.75
    if title:
        ax.text(
            tx,
            ty,
            title,
            color="#ECFDF5",
            fontsize=4.7,
            fontweight="bold",
            ha="center",
            va="bottom" if title_y_top else "top",
            bbox=dict(facecolor="#064E3B", edgecolor=edge_color, alpha=0.88, lw=0.45, boxstyle="round,pad=0.07"),
            zorder=4,
        )


def place_wire_tag(
    ax: plt.Axes,
    g: PerfGrid,
    pin_cr: Tuple[float, float],
    tag: str,
    color: str,
    offset_cr: Tuple[float, float] = (0.0, 0.0),
    z: int = 13,
) -> None:
    px, py = g.xy(*pin_cr)
    bx, by = g.xy(pin_cr[0] + offset_cr[0], pin_cr[1] + offset_cr[1])
    # Colored solder target ring directly on the exact hole
    ax.add_patch(mpatches.Circle((px, py), 0.44, facecolor="#FFFFFF", edgecolor=color, lw=1.6, zorder=z))
    ax.add_patch(mpatches.Circle((px, py), 0.19, facecolor=color, zorder=z + 1))
    if abs(offset_cr[0]) > 0.05 or abs(offset_cr[1]) > 0.05:
        ax.plot([px, bx], [py, by], color=color, lw=1.5, zorder=z - 1)
    ax.text(
        bx,
        by,
        tag,
        color="#FFFFFF",
        fontsize=5.2,
        fontweight="bold",
        ha="center",
        va="center",
        bbox=dict(facecolor=color, edgecolor="#FFFFFF", lw=0.75, boxstyle="round,pad=0.14"),
        zorder=z + 2,
    )


def _render_jumper_table(
    ax: plt.Axes,
    title: str,
    wires: Sequence[Tuple[str, str, Tuple[float, float], Tuple[float, float], str]],
    x0: float = 93.4,
    y_top: float = 63.8,
    w: float = 29.0,
    accent: str = "#2563EB",
    rows: int = 24,
) -> float:
    """Render clean step-by-step W# back-side jumper wire table in right sidebar. Returns bottom y."""
    row_h = 1.98
    hdr_h = 2.8
    h = hdr_h + len(wires) * row_h + 1.0
    y_bot = y_top - h
    ax.add_patch(mpatches.FancyBboxPatch((x0, y_bot), w, h, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor=accent, lw=1.35, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((x0 + 0.2, y_top - 2.4), w - 0.4, 2.2, boxstyle="round,pad=0.12", facecolor=accent, edgecolor="none", zorder=3))
    ax.text(x0 + w / 2.0, y_top - 1.3, title, color="#FFFFFF", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=4)

    y_cur = y_top - 3.6
    for i, (tag, color, p_a, p_b, note) in enumerate(wires):
        if i % 2 == 1:
            ax.add_patch(mpatches.Rectangle((x0 + 0.35, y_cur - 0.85), w - 0.7, row_h, facecolor="#F8FAFC", edgecolor="none", zorder=2))
        ax.text(
            x0 + 1.85,
            y_cur,
            tag,
            color="#FFFFFF",
            fontsize=5.7,
            fontweight="bold",
            ha="center",
            va="center",
            bbox=dict(facecolor=color, edgecolor="none", boxstyle="round,pad=0.14"),
            zorder=4,
        )
        coord_txt = f"{hole_str(*p_a, rows)} <-> {hole_str(*p_b, rows)}"
        ax.text(x0 + 3.65, y_cur, coord_txt, color="#0F172A", fontsize=5.8, fontweight="bold", fontfamily="monospace", va="center", zorder=4)
        ax.text(x0 + w - 0.65, y_cur, note, color="#334155", fontsize=5.65, ha="right", va="center", zorder=4)
        y_cur -= row_h
    return y_bot


def add_perfboard_footer_legend(ax: plt.Axes, note: str, w: float = 124.0) -> None:
    ax.add_patch(mpatches.FancyBboxPatch((1.5, 0.7), w - 3.0, 5.2, boxstyle="round,pad=0.2", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.2, zorder=2))
    legend_items = [
        ("#EF4444", "+5V Rail (R1)"),
        ("#F97316", "+3.3V Rail (R2)"),
        ("#0F172A", "GND Bus (R24)"),
        ("#DB2777", "SW +5V (P9)"),
        ("#0F766E", "Digital / RC"),
        ("#2563EB", "I²C SDA/SCL"),
        ("#7C3AED", "ADC / Div Out"),
        ("#D97706", "VBAT / Solar"),
    ]
    x_cur = 2.8
    step = (w - 30.0) / len(legend_items)
    for col, txt in legend_items:
        ax.add_patch(mpatches.Rectangle((x_cur, 4.1), 1.5, 0.95, facecolor=col, edgecolor="#334155", lw=0.55, zorder=3))
        ax.text(x_cur + 1.9, 4.58, txt, color="#0F172A", fontsize=6.8, fontweight="bold", va="center", zorder=3)
        x_cur += step
    ax.text(
        w - 2.6,
        4.58,
        "W# <-> W# = Back-Side 24 AWG Jumper",
        color="#FFFFFF",
        fontsize=6.5,
        fontweight="bold",
        ha="right",
        va="center",
        bbox=dict(facecolor="#0F766E", edgecolor="#064E3B", lw=0.7, boxstyle="round,pad=0.16"),
        zorder=4,
    )
    ax.text(w / 2.0, 2.0, note, color="#475569", fontsize=7.5, ha="center", va="center", zorder=3)


def _draw_left_power_and_switch(
    ax: plt.Axes,
    g: PerfGrid,
    is_bundok: bool,
) -> dict:
    """Render 5V UPS, Solar 1N5819 diode, Q1/Q2 switch (local traces only), & VBAT divider (c=0..4). Returns endpoint holes for W1..W3."""
    draw_zone_frame(ax, g, 0, 14.6, 3.2, 20.4, "", edge_color="#93C5FD", title_y_top=True)
    draw_zone_frame(ax, g, 0, 5.0, 4.2, 13.0, "2. SW 5V (P9)", edge_color="#DDD6FE", title_y_top=True)
    draw_zone_frame(ax, g, 0, 1.0, 3.8, 4.3, "3. VBAT 1:1", edge_color="#FDE68A", title_y_top=False)

    # Vertical Left GND spine (c=0, r=0..21)
    route_trace(ax, g, [(0, 0), (0, 21)], color="#0F172A", lw=2.3, z=4)

    # Top-Left 5V 2A UPS Header / Daughterboard (c=0.2..2.5, r=17.2..20.8)
    ux, uy = g.xy(0.15, 17.2)
    ax.add_patch(mpatches.FancyBboxPatch((ux, uy), g.dx * 2.35, g.dy * 3.6, boxstyle="round,pad=0.14", facecolor="#1E3A8A" if is_bundok else "#065F46", edgecolor="#93C5FD" if is_bundok else "#6EE7B7", lw=1.35, zorder=7))
    ax.text(ux + g.dx * 1.18, uy + g.dy * 1.8, "5V 2A\nUPS\n(OUT+/-)", color="#FFFFFF", fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=8)
    route_trace(ax, g, [(2, 20.9), (2, 23)], color="#EF4444", lw=2.1, end_dots=True, z=6)
    route_trace(ax, g, [(0.2, 18.0), (0, 18.0)], color="#0F172A", lw=1.8, z=6)

    # Solar 1N5819 Schottky Diode + J1 Solar Input at r=15..16
    if is_bundok:
        _solder_pad(ax, *g.xy(0, 16), z=8)
        _solder_pad(ax, *g.xy(1, 16), z=8)
        _silk_badge(ax, *g.xy(0.7, 16.45), "SOL+", color="#92400E", bg="#FEF3C7", edge="#D97706", fontsize=4.7, va="bottom")
        route_trace(ax, g, [(1, 16), (1, 15.0)], color="#EF4444", lw=1.6, z=6)
        place_axial_diode(ax, g, (1, 15.0), (3, 15.0), label="D1 1N5819", label_pos="above")
        route_trace(ax, g, [(3, 15.0), (3, 17.0), (2.5, 17.2)], color="#EF4444", lw=1.6, z=6)
    else:
        _solder_pad(ax, *g.xy(1, 15.2), z=8)
        _silk_badge(ax, *g.xy(1.1, 15.65), "USB/SOL+", color="#065F46", bg="#ECFDF5", edge="#059669", fontsize=4.7, va="bottom")
        route_trace(ax, g, [(1, 15.2), (2, 17.2)], color="#EF4444", lw=1.6, z=6)

    # High-Side +5V Switch (GPIO25 Pin 9 -> Q1 2N2222A + Q2 IRF9540N + 1k + 10k + 100k)
    # Exact grid hole row r=11 (R13): G=(1,11), D=(2,11), S=(3,11)
    place_to220(ax, g, (1, 11), (2, 11), (3, 11), label="Q2 IRF9540N")
    route_trace(ax, g, [(3, 11), (3, 23)], color="#EF4444", lw=1.8, z=5)  # S -> +5V Bus
    route_trace(ax, g, [(1, 11), (1, 9.5)], color="#7C3AED", lw=1.4, z=5)
    route_trace(ax, g, [(3, 11), (3, 9.5)], color="#EF4444", lw=1.4, z=5)
    place_axial_resistor(ax, g, (1, 9.5), (3, 9.5), "10k", label="R_G 10k", label_pos="below", label_dist=0.65)

    # Q1 2N2222A TO-92 at r=7: E=(1,7), B=(2,7), C=(3,7)
    place_to92(ax, g, (1, 7), (2, 7), (3, 7), label="Q1 2N2222A")
    route_trace(ax, g, [(1, 7), (0, 7)], color="#0F172A", lw=1.6, z=5)  # E -> GND
    route_trace(ax, g, [(3, 7), (3, 8.0), (1, 8.0), (1, 9.5)], color="#7C3AED", lw=1.45, z=5)  # C -> Q2 Gate

    # Base resistor R_B (1k) & Pulldown R_PD (100k) -> GND
    route_trace(ax, g, [(2, 7), (2, 6)], color="#7C3AED", lw=1.45, z=5)
    place_axial_resistor(ax, g, (2, 6), (4, 6), "1k", label="R_B 1k", label_pos="left", label_dist=0.55)
    place_axial_resistor(ax, g, (1, 5), (4, 5), "100k", label="R_PD 100k", label_pos="above", label_dist=0.60)
    route_trace(ax, g, [(1, 5), (0, 5)], color="#0F172A", lw=1.5, z=5)  # -> GND
    route_trace(ax, g, [(4, 5), (4, 6)], color="#7C3AED", lw=1.45, z=5)

    # Bottom-Left VBAT Divider on exact integer rows r=4 & r=2
    route_trace(ax, g, [(0.3, 4.0), (1, 4)], color="#D97706", lw=1.7, z=5)
    _silk_badge(ax, *g.xy(0.42, 4.15), "B+", color="#FFFFFF", bg="#D97706", edge="#92400E", fontsize=4.8, ha="center")
    place_axial_resistor(ax, g, (1, 4), (3, 4), "100k", label="R_B1 100k", label_pos="below", label_dist=0.52)
    place_axial_resistor(ax, g, (1, 2), (3, 2), "100k", label="R_B2 100k", label_pos="below", label_dist=0.52)
    route_trace(ax, g, [(1, 2), (0, 2)], color="#0F172A", lw=1.5, z=5)  # R_B2 GND
    route_trace(ax, g, [(3, 4), (3, 2)], color="#D97706", lw=1.5, z=5)  # Midpoint join
    place_ceramic_cap(ax, g, (3, 1.15), (3, 0), value="100n", label_pos="right")
    route_trace(ax, g, [(3, 2), (3, 1.15)], color="#D97706", lw=1.35, z=5)

    return {
        "W1_dst": (4, 6),    # R_B / R_PD input (C5,R18)
        "W2_src": (2, 11),   # Q2 Drain SW_5V out (C3,R13)
        "W3_src": (3, 4),    # VBAT Divider Midpoint (C4,R20)
    }


def _draw_common_bottom_ui(ax: plt.Axes, g: PerfGrid) -> None:
    """Shared P1(3V3), P19(5V), P14/P38(GND), P24 Green LED + 1k, P25 Tactile SW1, & C_RAIL 100nF."""
    draw_zone_frame(ax, g, 5.5, 1.0, 12.5, 4.4, "4. LED & SW1", edge_color="#BBF7D0", title_y_top=False)

    route_trace(ax, g, [(5, 16), (5, 23)], color="#EF4444", lw=2.2, end_dots=True, z=6)       # P19 -> +5V
    route_trace(ax, g, [(23, 16), (23, 22)], color="#F97316", lw=2.2, end_dots=True, z=6)     # P1 -> +3.3V
    route_trace(ax, g, [(23, 6), (23, 0)], color="#0F172A", lw=2.2, end_dots=True, z=6)       # P38 -> GND
    route_trace(ax, g, [(10, 16), (10, 21), (0, 21)], color="#0F172A", lw=1.6, linestyle="--", end_dots=True, z=5)  # P14 -> GND

    # 3.3V Rail decoupling 100nF near P1 (c=25, r=21..22 -> Right GND spine)
    route_trace(ax, g, [(25, 0), (25, 21)], color="#0F172A", lw=2.1, z=4)
    place_ceramic_cap(ax, g, (25, 22), (25, 20.8), value="100n", label_pos="right")

    # P24 (IO2 @ c=9, r=6) -> R_LED 1k (c=6..9, r=4) -> LED1 (c=6, r=2..3) -> GND (r=0)
    route_trace(ax, g, [(9, 6), (9, 4)], color="#16A34A", lw=1.6, z=6)
    place_axial_resistor(ax, g, (6, 4), (9, 4), "1k", label="R_LED 1k", label_pos="above", label_dist=0.58)
    place_led_3mm(ax, g, (6, 3), (6, 1.5), label="LED\nP24")
    route_trace(ax, g, [(6, 4), (6, 3)], color="#16A34A", lw=1.5, z=6)
    route_trace(ax, g, [(6, 1.5), (6, 0)], color="#0F172A", lw=1.6, z=6)

    # P25 (IO0 @ c=10, r=6) -> Tactile SW1 (c=10..12, r=2..4) -> GND (c=12, r=0)
    route_trace(ax, g, [(10, 6), (10, 4)], color="#334155", lw=1.6, z=6)
    place_tactile_sw(ax, g, (10, 4), (12, 2), label="SW1 (P25)")
    route_trace(ax, g, [(12, 2), (12, 0)], color="#0F172A", lw=1.6, z=6)


# ---------------------------------------------------------------------------
# 2. Bundok 7x9 cm (38-Pin ESP32) Physical Top-Down Perfboard Map
# ---------------------------------------------------------------------------
def draw_bundok_perfboard() -> Path:
    fig, ax = plt.subplots(figsize=(20.0, 12.2), dpi=200, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 124)
    ax.set_ylim(0, 72)
    ax.axis("off")

    add_banner(
        ax,
        "FINAL GREEN PCB #1 — NODE A (BUNDOK) 7×9 cm PERFBOARD WIRING MAP",
        "38-Pin ESP32 (C6..C24)  |  Exact Hole Coordinates  |  Match W1..W13 Back-Side Jumpers Using Table at Right",
        w=124.0,
        top=71.2,
    )

    g = draw_perfboard_base_7x9(ax)
    left_pts = _draw_left_power_and_switch(ax, g, is_bundok=True)
    _draw_common_bottom_ui(ax, g)

    top_19_1 = [
        (19, "5V", "#FCA5A5", True),
        (18, "11", "#94A3B8", False),
        (17, "10", "#94A3B8", False),
        (16, "9", "#94A3B8", False),
        (15, "IO13 D3", "#5EEAD4", True),
        (14, "GND", "#CBD5E1", True),
        (13, "12", "#94A3B8", False),
        (12, "IO14 D2", "#5EEAD4", True),
        (11, "IO27 D1", "#5EEAD4", True),
        (10, "IO26 D0", "#5EEAD4", True),
        (9, "IO25 SW", "#DDD6FE", True),
        (8, "33", "#94A3B8", False),
        (7, "32", "#94A3B8", False),
        (6, "IO35 SPD", "#5EEAD4", True),
        (5, "IO34 MQ", "#C4B5FD", True),
        (4, "VN ZMPT", "#C4B5FD", True),
        (3, "VP VBAT", "#FDE047", True),
        (2, "EN", "#94A3B8", False),
        (1, "3V3", "#FDBA74", True),
    ]
    bot_20_38 = [
        (20, "6", "#94A3B8", False),
        (21, "7", "#94A3B8", False),
        (22, "8", "#94A3B8", False),
        (23, "15", "#94A3B8", False),
        (24, "IO2 LED", "#86EFAC", True),
        (25, "IO0 SW1", "#F8FAFC", True),
        (26, "4", "#94A3B8", False),
        (27, "IO16 DHT", "#5EEAD4", True),
        (28, "17", "#94A3B8", False),
        (29, "5", "#94A3B8", False),
        (30, "18", "#94A3B8", False),
        (31, "19", "#94A3B8", False),
        (32, "NC", "#94A3B8", False),
        (33, "IO21 SDA", "#7DD3FC", True),
        (34, "RX", "#94A3B8", False),
        (35, "TX", "#94A3B8", False),
        (36, "IO22 SCL", "#7DD3FC", True),
        (37, "23", "#94A3B8", False),
        (38, "GND", "#CBD5E1", True),
    ]
    draw_esp32_38pin_block(ax, g, top_19_1, bot_20_38)

    # Subtle Zone Frames on Right & Bottom
    draw_zone_frame(ax, g, 25, 5.2, 28.6, 14.8, "6. WIND RC", edge_color="#5EEAD4", title_y_top=False)
    draw_zone_frame(ax, g, 13.6, 1.0, 22.4, 4.4, "5. 5V->3V ADC DIVIDERS", edge_color="#DDD6FE", title_y_top=False)

    # --- Top-Right: J5 I2C (4P) + Optional 4.7k Pull-ups + J7 DHT22 + 10k Pull-up ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 21), (30, 20), (30, 19), (30, 18)],
        pin_names=("3V3", "GND", "SDA", "SCL"),
        connector_id="J5 I²C (4P)",
        title="BMP280 + BH1750\nW6(SDA) · W7(SCL)",
        color="#1D4ED8",
        callout_x=83.0,
        callout_y=g.y0 + 19.6 * g.dy,
    )
    route_trace(ax, g, [(30, 21), (30, 22)], color="#F97316", lw=1.6, z=6)
    route_trace(ax, g, [(30, 20), (25, 20)], color="#0F172A", lw=1.4, z=5)
    route_trace(ax, g, [(30, 19), (24, 19)], color="#2563EB", lw=1.55, z=5)
    route_trace(ax, g, [(30, 18), (24, 18)], color="#0284C7", lw=1.55, z=5)
    route_trace(ax, g, [(28, 18), (28, 22)], color="#F97316", lw=1.1, linestyle=":", z=5)
    place_axial_resistor(ax, g, (26, 19), (28, 19), "4.7k", label="4.7k (opt)", label_pos="above", label_dist=0.56, dashed=True)
    place_axial_resistor(ax, g, (26, 18), (28, 18), "4.7k", label="4.7k (opt)", label_pos="below", label_dist=0.56, dashed=True)

    place_jst_xh(
        ax, g,
        pins_cr=[(30, 17), (30, 16), (30, 15)],
        pin_names=("3V3", "DAT", "GND"),
        connector_id="J7 DHT22 (3P)",
        title="Temp / RH Sensor\nData -> W8 (P27)",
        color="#0F766E",
        callout_x=83.0,
        callout_y=g.y0 + 15.6 * g.dy,
    )
    route_trace(ax, g, [(30, 17), (31, 17), (31, 22)], color="#F97316", lw=1.5, z=5)
    route_trace(ax, g, [(30, 15), (29, 15), (29, 14.5), (25, 14.5)], color="#0F172A", lw=1.35, z=5)
    place_axial_resistor(ax, g, (26, 16), (28, 16), "10k", label="R_DHT 10k", label_pos="below", label_dist=0.56)
    route_trace(ax, g, [(28, 16), (28, 17), (30, 17)], color="#F97316", lw=1.35, z=5)
    route_trace(ax, g, [(30, 16), (24, 16)], color="#0D9488", lw=1.55, z=5)

    # --- Mid-Right: J4 WIND 5x TCRT5000 (8P) + 5x (1k + 10nF) RC Filters ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, r) for r in (13, 12, 11, 10, 9, 8, 7, 6)],
        pin_names=("3V3", "GND", "SPD", "D0", "D1", "D2", "D3", "GND"),
        connector_id="J4 WIND (8P)",
        title="Anemometer + Vane\nW9..W13 (Top Pins)",
        color="#0369A1",
        callout_x=83.0,
        callout_y=g.y0 + 9.8 * g.dy,
    )
    route_trace(ax, g, [(30, 13), (31, 13), (31, 22)], color="#F97316", lw=1.4, z=5)
    route_trace(ax, g, [(30, 12), (29, 12), (29, 14.5)], color="#0F172A", lw=1.25, z=5)
    route_trace(ax, g, [(30, 6), (29, 6), (25, 6)], color="#0F172A", lw=1.25, z=5)

    wind_channels = [
        (14, 11, 18, "SPD 1k", -0.25, "W9"),
        (12, 10, 14, "D0 1k", -0.10, "W10"),
        (10, 9,  13, "D1 1k",  0.05, "W11"),
        (8,  8,  12, "D2 1k",  0.20, "W12"),
        (6,  7,   9, "D3 1k",  0.35, "W13"),
    ]
    for r_rc, r_j4, _, r_lbl, w_off, _ in wind_channels:
        route_trace(ax, g, [(30, r_j4), (29.2 + w_off, r_j4), (29.2 + w_off, r_rc), (28, r_rc)], color="#0284C7", lw=1.25, z=5)
        place_axial_resistor(ax, g, (26, r_rc), (28, r_rc), "1k", label=r_lbl, label_pos="above", label_dist=0.50)
        place_ceramic_cap(ax, g, (25, r_rc), (26, r_rc), value="10n", label_pos="below")
        route_trace(ax, g, [(26, r_rc), (24, r_rc)], color="#0F766E", lw=1.45, z=5)  # Local stub to C25 pad

    # --- Bottom-Right: J8 MQ135 (3P) & J9 ZMPT101B (3P Horizontal) + Bottom Strip Dividers ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 4), (30, 3), (30, 2)],
        pin_names=("SW5", "AO", "GND"),
        connector_id="J8 MQ135 (3P)",
        title="Air Quality (W2 SW5V)\nAO->Div->W4 (P5)",
        color="#7C3AED",
        callout_x=83.0,
        callout_y=g.y0 + 3.4 * g.dy,
    )
    route_trace(ax, g, [(29, 4), (30, 4)], color="#DB2777", lw=1.7, z=5)
    route_trace(ax, g, [(30, 2), (25, 2)], color="#0F172A", lw=1.4, z=5)

    # MQ135 10k/15k + 100nF Divider at c=14..17, r=1..4 -> Midpoint (14,4)
    route_trace(ax, g, [(30, 3), (17.5, 3), (17.5, 4), (17, 4)], color="#7C3AED", lw=1.45, z=5)
    place_axial_resistor(ax, g, (14, 4), (17, 4), "10k", label="R_M1 10k", label_pos="below", label_dist=0.55)
    place_axial_resistor(ax, g, (14, 2), (17, 2), "15k", label="R_M2 15k", label_pos="below", label_dist=0.55)
    route_trace(ax, g, [(17, 2), (17, 0)], color="#0F172A", lw=1.4, z=5)
    route_trace(ax, g, [(14, 4), (14, 1)], color="#7C3AED", lw=1.45, z=5)
    place_ceramic_cap(ax, g, (14, 1), (15, 1), value="100n", label_pos="left")
    route_trace(ax, g, [(15, 1), (15, 0)], color="#0F172A", lw=1.35, z=5)

    # J9 ZMPT101B Horizontal 3P at bottom-right (c=26..28, r=1)
    place_jst_xh(
        ax, g,
        pins_cr=[(26, 1), (27, 1), (28, 1)],
        pin_names=("GND", "OUT", "+5V"),
        connector_id="J9 ZMPT (3P)",
        title="12V AC Rig ONLY\nOUT->Div->W5 (P4)",
        color="#B45309",
        orientation="horizontal",
        callout_x=83.0,
        callout_y=g.y0 + 0.65 * g.dy,
    )
    route_trace(ax, g, [(26, 1), (26, 0)], color="#0F172A", lw=1.4, z=5)
    route_trace(ax, g, [(28, 1), (31, 1), (31, 23)], color="#EF4444", lw=1.6, z=5)

    # ZMPT101B 10k/15k + 10nF Divider at c=19..22, r=1..4 -> Midpoint (19,4)
    route_trace(ax, g, [(27, 1), (27, 4.3), (22, 4.3), (22, 4)], color="#B45309", lw=1.45, z=5)
    place_axial_resistor(ax, g, (19, 4), (22, 4), "10k", label="R_Z1 10k", label_pos="below", label_dist=0.55)
    place_axial_resistor(ax, g, (19, 2), (22, 2), "15k", label="R_Z2 15k", label_pos="below", label_dist=0.55)
    route_trace(ax, g, [(22, 2), (22, 0)], color="#0F172A", lw=1.4, z=5)
    route_trace(ax, g, [(19, 4), (19, 1)], color="#B45309", lw=1.45, z=5)
    place_ceramic_cap(ax, g, (19, 1), (20, 1), value="10n", label_pos="left")
    route_trace(ax, g, [(20, 1), (20, 0)], color="#0F172A", lw=1.35, z=5)

    # --- Matching Colored W1..W13 Jumper Tags (BOTH Ends Shown + Right-Side Step Table!) ---
    bundok_wires = [
        # (tag, color, pad_a, off_a, pad_b, off_b, note)
        ("W1",  "#7C3AED", (15, 16), (0.0, 1.3),   left_pts["W1_dst"], (0.2, 1.4),  "SW5V P9 (IO25)"),
        ("W2",  "#DB2777", left_pts["W2_src"], (1.6, 0.0), (29, 4), (-0.25, -0.05),   "SW +5V -> MQ135"),
        ("W3",  "#D97706", left_pts["W3_src"], (1.4, 0.2), (21, 16), (0.0, 1.3),     "VBAT 2.10V (VP)"),
        ("W4",  "#9333EA", (14, 4),  (0.0, 1.0),   (19, 16), (0.0, 1.3),             "MQ 3.00V (IO34)"),
        ("W5",  "#B45309", (19, 4),  (0.0, 1.0),   (20, 16), (0.0, 2.8),             "ZMPT 3.00V (VN)"),
        ("W6",  "#2563EB", (24, 19), (0.05, 0.1),  (18, 6),  (-0.2, -1.2),           "I²C SDA (IO21)"),
        ("W7",  "#0284C7", (24, 18), (0.05, -0.3), (21, 6),  (0.1, -1.2),            "I²C SCL (IO22)"),
        ("W8",  "#0D9488", (24, 16), (0.05, 0.0),  (12, 6),  (0.1, -1.2),            "DHT22 (IO16)"),
        ("W9",  "#0F766E", (24, 14), (0.05, 0.0),  (18, 16), (0.0, 2.8),             "Anemo SPD (35)"),
        ("W10", "#0F766E", (24, 12), (0.05, 0.0),  (14, 16), (0.0, 2.8),             "Vane D0 (IO26)"),
        ("W11", "#0F766E", (24, 10), (0.05, 0.0),  (13, 16), (0.0, 1.3),             "Vane D1 (IO27)"),
        ("W12", "#0F766E", (24, 8),  (0.05, 0.0),  (12, 16), (0.0, 2.8),             "Vane D2 (IO14)"),
        ("W13", "#0F766E", (24, 6),  (0.05, 0.0),  (9, 16),  (0.0, 1.3),             "Vane D3 (IO13)"),
    ]
    for tag, col, pa, oa, pb, ob, _ in bundok_wires:
        place_wire_tag(ax, g, pa, tag, col, offset_cr=oa)
        place_wire_tag(ax, g, pb, tag, col, offset_cr=ob)

    # Right Sidebar: Top = Jumper Table W1..W13, Bottom = Build Steps & Safety Check
    y_after = _render_jumper_table(
        ax,
        "STEP-BY-STEP JUMPER WIRES (W1..W13)",
        [(t, c, pa, pb, n) for (t, c, pa, _, pb, _, n) in bundok_wires],
        x0=93.4,
        y_top=63.8,
        w=29.0,
        accent="#1D4ED8",
    )

    panel_top = y_after - 1.4
    panel_h = panel_top - 7.8
    ax.add_patch(mpatches.FancyBboxPatch((93.4, 7.8), 29.0, panel_h, boxstyle="round,pad=0.25", facecolor="#EFF6FF", edgecolor="#2563EB", lw=1.25, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((93.6, panel_top - 2.4), 28.6, 2.2, boxstyle="round,pad=0.12", facecolor="#1E40AF", edgecolor="none", zorder=3))
    ax.text(107.9, panel_top - 1.3, "BUNDOK ASSEMBLY & SAFETY CHECK", color="#FFFFFF", fontsize=7.4, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(
        94.3,
        panel_top - 3.5,
        "1. Solder solid +5V (R1), +3.3V (R2), GND (R24 & C1/C26 spines).\n"
        "2. Place all 1/4W resistors, ceramic discs, D1, Q1, Q2, LED, SW1.\n"
        "3. Solder 2× 19-pin sockets (C6..C24) + J4/J5/J7/J8/J9 JST-XH plugs.\n"
        "4. Flip board & wire W1..W13 jumpers (count C1..C32, R1..R24).\n"
        "5. Check 5V->P4/P5 = 3.00V, B+->P3 = 2.10V, W2 = 0V BEFORE MCU!\n"
        "   Dim ESP32 pads stay OPEN · J9 ZMPT uses 12V AC rig ONLY.",
        color="#1E293B",
        fontsize=6.2,
        va="top",
        linespacing=1.42,
        zorder=4,
    )

    add_perfboard_footer_legend(
        ax,
        "Node A (Bundok): USB faces LEFT, WROOM antenna faces RIGHT. Leave dim pins (P2, P13, P16–18, P20–22, P32, P34–35) empty.",
        w=124.0,
    )

    out_p = OUT_DIR / "perfboard_bundok_layout.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


# ---------------------------------------------------------------------------
# 3. Kapatagan 7x9 cm (38-Pin ESP32) Physical Top-Down Perfboard Map
# ---------------------------------------------------------------------------
def draw_kapatagan_perfboard() -> Path:
    fig, ax = plt.subplots(figsize=(20.0, 12.2), dpi=200, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 124)
    ax.set_ylim(0, 72)
    ax.axis("off")

    add_banner(
        ax,
        "FINAL GREEN PCB #2 — NODE B (KAPATAGAN) 7×9 cm PERFBOARD WIRING MAP",
        "38-Pin ESP32 (C6..C24)  |  AJ-SR04M / JSN-SR04T + 2× Rain Prox + 470 µF Switched Eye CAM  |  Match W1..W9 Jumpers",
        w=124.0,
        top=71.2,
    )

    g = draw_perfboard_base_7x9(ax)
    left_pts = _draw_left_power_and_switch(ax, g, is_bundok=False)
    _draw_common_bottom_ui(ax, g)

    top_19_1 = [
        (19, "5V", "#FCA5A5", True),
        (18, "11", "#94A3B8", False),
        (17, "10", "#94A3B8", False),
        (16, "9", "#94A3B8", False),
        (15, "13", "#94A3B8", False),
        (14, "GND", "#CBD5E1", True),
        (13, "12", "#94A3B8", False),
        (12, "14", "#94A3B8", False),
        (11, "27", "#94A3B8", False),
        (10, "26", "#94A3B8", False),
        (9, "IO25 CAM", "#FBCFE8", True),
        (8, "IO33 R_R", "#5EEAD4", True),
        (7, "IO32 R_L", "#5EEAD4", True),
        (6, "35", "#94A3B8", False),
        (5, "34", "#94A3B8", False),
        (4, "VN", "#94A3B8", False),
        (3, "VP VBAT", "#FDE047", True),
        (2, "EN", "#94A3B8", False),
        (1, "3V3", "#FDBA74", True),
    ]
    bot_20_38 = [
        (20, "6", "#94A3B8", False),
        (21, "7", "#94A3B8", False),
        (22, "8", "#94A3B8", False),
        (23, "15", "#94A3B8", False),
        (24, "IO2 LED", "#86EFAC", True),
        (25, "IO0 ZERO", "#F8FAFC", True),
        (26, "4", "#94A3B8", False),
        (27, "16", "#94A3B8", False),
        (28, "IO17 TRG", "#7DD3FC", True),
        (29, "5", "#94A3B8", False),
        (30, "IO18 ECH", "#C4B5FD", True),
        (31, "19", "#94A3B8", False),
        (32, "NC", "#94A3B8", False),
        (33, "IO21 SDA", "#7DD3FC", True),
        (34, "RX", "#94A3B8", False),
        (35, "TX", "#94A3B8", False),
        (36, "IO22 SCL", "#7DD3FC", True),
        (37, "23", "#94A3B8", False),
        (38, "GND", "#CBD5E1", True),
    ]
    draw_esp32_38pin_block(ax, g, top_19_1, bot_20_38)

    # Clean Silkscreen Zone Frames
    draw_zone_frame(ax, g, 25, 12.2, 28.6, 15.8, "6. RAIN RC", edge_color="#5EEAD4")
    draw_zone_frame(ax, g, 25, 6.8,  28.6, 10.6, "7. ECHO 5V->3.21V", edge_color="#DDD6FE")
    draw_zone_frame(ax, g, 24.4, 1.0, 28.6, 4.4, "8. 470µF CAM", edge_color="#FBCFE8", title_y_top=False)

    # --- Top-Right: J5 BMP280 I2C (4P) + Optional 4.7k Pull-ups ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 21), (30, 20), (30, 19), (30, 18)],
        pin_names=("3V3", "GND", "SDA", "SCL"),
        connector_id="J5 BMP280 (4P)",
        title="Pressure + Temp (0x76)\nW4(SDA) · W5(SCL)",
        color="#1D4ED8",
        callout_x=83.0,
        callout_y=g.y0 + 19.6 * g.dy,
    )
    route_trace(ax, g, [(30, 21), (30, 22)], color="#F97316", lw=1.6, z=6)
    route_trace(ax, g, [(30, 20), (25, 20)], color="#0F172A", lw=1.4, z=5)
    route_trace(ax, g, [(30, 19), (24, 19)], color="#2563EB", lw=1.55, z=5)
    route_trace(ax, g, [(30, 18), (24, 18)], color="#0284C7", lw=1.55, z=5)
    route_trace(ax, g, [(28, 18), (28, 22)], color="#F97316", lw=1.1, linestyle=":", z=5)
    place_axial_resistor(ax, g, (26, 19), (28, 19), "4.7k", label="4.7k (opt)", label_pos="above", label_dist=0.56, dashed=True)
    place_axial_resistor(ax, g, (26, 18), (28, 18), "4.7k", label="4.7k (opt)", label_pos="below", label_dist=0.56, dashed=True)

    # --- Upper-Mid Right: J4 RAIN PROX (4P) + 2x (1k + 10nF) Optical RC Filters ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 16), (30, 15), (30, 14), (30, 13)],
        pin_names=("3V3", "GND", "R_DO", "L_DO"),
        connector_id="J4 RAIN PROX (4P)",
        title="Dry Rear Sensors\nW6(IO33) · W7(IO32)",
        color="#0F766E",
        callout_x=83.0,
        callout_y=g.y0 + 14.5 * g.dy,
    )
    route_trace(ax, g, [(30, 16), (31, 16), (31, 22)], color="#F97316", lw=1.5, z=5)
    route_trace(ax, g, [(30, 15), (29, 15), (29, 16), (25, 16)], color="#0F172A", lw=1.35, z=5)

    route_trace(ax, g, [(30, 14), (28.8, 14), (28.8, 15), (28, 15)], color="#0F766E", lw=1.4, z=5)
    place_axial_resistor(ax, g, (26, 15), (28, 15), "1k", label="R_RR 1k", label_pos="above", label_dist=0.54)
    place_ceramic_cap(ax, g, (25, 15), (26, 15), value="10n", label_pos="below")
    route_trace(ax, g, [(26, 15), (24, 15)], color="#0F766E", lw=1.45, z=5)

    route_trace(ax, g, [(30, 13), (28, 13)], color="#0F766E", lw=1.4, z=5)
    place_axial_resistor(ax, g, (26, 13), (28, 13), "1k", label="R_RL 1k", label_pos="above", label_dist=0.54)
    place_ceramic_cap(ax, g, (25, 13), (26, 13), value="10n", label_pos="below")
    route_trace(ax, g, [(26, 13), (24, 13)], color="#0F766E", lw=1.45, z=5)

    # --- Lower-Mid Right: J6 AJ-SR04M / JSN-SR04T (4P) + 10k/18k ECHO Divider ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 10), (30, 9), (30, 8), (30, 7)],
        pin_names=("ECHO", "+5V", "GND", "TRIG"),
        connector_id="J6 AJ-SR04M / JSN (4P)",
        title="TRIG -> W8 (P28 IO17)\nECHO -> 10k/18k -> W9 (P30)",
        color="#0891B2",
        callout_x=83.0,
        callout_y=g.y0 + 8.7 * g.dy,
    )
    route_trace(ax, g, [(30, 9), (31, 9), (31, 23)], color="#EF4444", lw=1.6, z=5)  # +5V
    route_trace(ax, g, [(30, 8), (29, 8), (28, 8)], color="#0F172A", lw=1.45, z=5)    # GND into R_E2
    route_trace(ax, g, [(30, 7), (24, 7)], color="#0891B2", lw=1.55, z=5)              # TRIG stub to (24,7)
    route_trace(ax, g, [(30, 10), (28, 10)], color="#7C3AED", lw=1.55, z=5)
    place_axial_resistor(ax, g, (26, 10), (28, 10), "10k", label="R_E1 10k", label_pos="above", label_dist=0.56)
    place_axial_resistor(ax, g, (26, 8), (28, 8), "18k", label="R_E2 18k (3.21V)", label_pos="below", label_dist=0.58)
    route_trace(ax, g, [(26, 10), (26, 8)], color="#7C3AED", lw=1.55, z=5)
    route_trace(ax, g, [(26, 10), (24, 10)], color="#7C3AED", lw=1.55, z=5)            # ECHO 3.21V stub to (24,10)

    # --- Bottom-Right: J7 EYE CAM (2P) + 470 µF Electrolytic + 100 nF Ceramic ---
    place_jst_xh(
        ax, g,
        pins_cr=[(30, 3), (30, 2)],
        pin_names=("SW5", "GND"),
        connector_id="J7 EYE CAM (2P)",
        title="ESP32-CAM Power (2-Wire)\nW2 SW5V + 470µF + 100n",
        color="#BE185D",
        callout_x=83.0,
        callout_y=g.y0 + 2.5 * g.dy,
    )
    route_trace(ax, g, [(24, 3.7), (27, 3.7), (30, 3)], color="#DB2777", lw=1.85, z=5)
    route_trace(ax, g, [(30, 2), (27, 1.3), (25, 1.3)], color="#0F172A", lw=1.6, z=5)
    place_electrolytic_cap(ax, g, (27, 3.7), (27, 1.3), label="470µF\n10V", radius=1.92)
    place_ceramic_cap(ax, g, (25, 3.5), (25, 1.8), value="100n", label_pos="left")
    route_trace(ax, g, [(25, 3.5), (27, 3.7)], color="#DB2777", lw=1.35, z=5)

    # --- Matching Colored W1..W9 Jumper Tags ---
    kapatagan_wires = [
        ("W1", "#7C3AED", (15, 16), (0.0, 1.3),   left_pts["W1_dst"], (0.2, 1.4),  "CAM SW P9 (IO25)"),
        ("W2", "#DB2777", left_pts["W2_src"], (1.6, 0.0), (24, 3.7), (0.05, 0.25),   "SW +5V -> J7/470µ"),
        ("W3", "#D97706", left_pts["W3_src"], (1.4, 0.2), (21, 16), (0.0, 2.8),     "VBAT 2.10V (VP)"),
        ("W4", "#2563EB", (24, 19), (0.05, 0.1),  (18, 6),  (0.0, -1.2),            "BMP280 SDA (21)"),
        ("W5", "#0284C7", (24, 18), (0.05, -0.3), (21, 6),  (0.0, -1.2),            "BMP280 SCL (22)"),
        ("W6", "#0F766E", (24, 15), (0.15, 0.0),  (16, 16), (0.0, 2.8),             "Rain Right (IO33)"),
        ("W7", "#0F766E", (24, 13), (0.15, 0.0),  (17, 16), (0.0, 1.3),             "Rain Left (IO32)"),
        ("W8", "#0891B2", (24, 7),  (0.15, 0.0),  (13, 6),  (0.0, -1.2),            "US TRIG (P28 IO17)"),
        ("W9", "#7C3AED", (24, 10), (0.15, 0.0),  (15, 6),  (0.0, -1.2),            "ECHO 3.21V P30!"),
    ]
    for tag, col, pa, oa, pb, ob, _ in kapatagan_wires:
        place_wire_tag(ax, g, pa, tag, col, offset_cr=oa)
        place_wire_tag(ax, g, pb, tag, col, offset_cr=ob)

    # Right Sidebar: Top = Step-by-Step Jumper Table W1..W9, Bottom = Build & Camera Check
    y_after = _render_jumper_table(
        ax,
        "STEP-BY-STEP JUMPER WIRES (W1..W9)",
        [(t, c, pa, pb, n) for (t, c, pa, _, pb, _, n) in kapatagan_wires],
        x0=93.4,
        y_top=63.8,
        w=29.0,
        accent="#059669",
    )

    panel_top = y_after - 1.4
    panel_h = panel_top - 7.8
    ax.add_patch(mpatches.FancyBboxPatch((93.4, 7.8), 29.0, panel_h, boxstyle="round,pad=0.25", facecolor="#ECFDF5", edgecolor="#059669", lw=1.25, zorder=2))
    ax.add_patch(mpatches.FancyBboxPatch((93.6, panel_top - 2.4), 28.6, 2.2, boxstyle="round,pad=0.12", facecolor="#047857", edgecolor="none", zorder=3))
    ax.text(107.9, panel_top - 1.3, "KAPATAGAN CHECKLIST & CAM WIRING", color="#FFFFFF", fontsize=7.3, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(
        94.3,
        panel_top - 3.6,
        "1. Solder +5V (R1), +3.3V (R2), GND (R24 & C1/C26), then R/C parts.\n"
        "2. Align 470 µF white '–' stripe squarely onto GND right beside J7!\n"
        "3. Solder 2× 19-pin sockets (C6..C24) + J4..J7 JST-XH headers.\n"
        "4. Solder W1..W9 jumpers on back (DOUBLE-CHECK W9 = P30 IO18,\n"
        "   NOT neighboring P29 IO5; leave P32 NC open).\n"
        "5. Test J6 ECHO->P30 = 3.21 V & W2 = 0 V before inserting ESP32.\n"
        "6. Plug ESP32-CAM into J7 using ONLY 2 wires (SW5V & GND).",
        color="#064E3B",
        fontsize=6.3,
        va="top",
        linespacing=1.45,
        zorder=4,
    )

    add_perfboard_footer_legend(
        ax,
        "Node B (Kapatagan): USB faces LEFT, WROOM antenna faces RIGHT. Standalone ESP32-CAM-only bench option is in firmware/README.md.",
        w=124.0,
    )

    out_p = OUT_DIR / "perfboard_kapatagan_layout.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


# ---------------------------------------------------------------------------
# 4. Critical Subcircuits Zoomed-In View (38-Pin ESP32 Labels)
# ---------------------------------------------------------------------------
def draw_subcircuits_closeup() -> Path:
    fig, ax = plt.subplots(figsize=(16, 10.5), dpi=180, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 66)
    ax.axis("off")

    add_banner(
        ax,
        "38-PIN ESP32 CRITICAL SUBCIRCUITS — EXACT PINS & MULTIMETER CHECK VOLTAGES",
        "Zoomed-In Reference Showing ADC1 Dividers, Optical Filters, Pin 9 (IO25) Switch & Hardware I²C (IO21/22)",
    )

    panels = [
        (2.0, 33.2, 47.0, 25.0, "#FFFFFF", "#2563EB", "A. 5 V -> 3.3 V DIVIDERS ON 38-PIN PINS (DO NOT SKIP!)"),
        (51.0, 33.2, 47.0, 25.0, "#FFFFFF", "#0F766E", "B. TCRT5000 OPTICAL RC GLITCH FILTER & BUCKET STATES"),
        (2.0, 3.8, 47.0, 26.8, "#FFFFFF", "#7C3AED", "C. HIGH-SIDE 5 V SWITCH (PIN 9: IO25) + 470 µF CAM CAP"),
        (51.0, 3.8, 47.0, 26.8, "#FFFFFF", "#D97706", "D. HARDWARE I²C (PINS 33 & 36) & SOLAR 1N5819 DIODE"),
    ]
    for x0, y0, w, h, fc, ec, title in panels:
        ax.add_patch(mpatches.FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.35", facecolor=fc, edgecolor=ec, lw=1.6, zorder=1))
        ax.add_patch(mpatches.FancyBboxPatch((x0 + 0.4, y0 + h - 3.6), w - 0.8, 3.1, boxstyle="round,pad=0.15", facecolor=ec, edgecolor="none", zorder=2))
        ax.text(x0 + 1.6, y0 + h - 2.05, title, color="#FFFFFF", fontsize=9.0, fontweight="bold", ha="left", va="center", zorder=3)

    div_rows = [
        (50.2, "ZMPT (P4 VN) & MQ135 (P5 IO34) — Bundok", "5.0 V In", "10 kΩ", "15 kΩ", "Pin = 3.00 V", "#F3E8FF", "#7C3AED"),
        (43.2, "JSN-SR04T ECHO (P30 IO18) — Kapatagan", "5.0 V In", "10 kΩ", "18 kΩ", "Pin = 3.21 V", "#CFFAFE", "#0891B2"),
        (36.2, "18650 Battery Sense (P3 VP/IO36) — Both", "4.2 V B+", "100 kΩ", "100 kΩ", "Pin = 2.10 V", "#FEF3C7", "#D97706"),
    ]
    for ry, title, vin, rtop, rbot, vout, badge_fc, badge_ec in div_rows:
        ax.text(4.0, ry + 2.4, title, color="#0F172A", fontsize=8.2, fontweight="bold")
        ax.text(4.0, ry, vin, color="#DC2626", fontsize=8.0, fontweight="bold", va="center")
        ax.plot([10.5, 14.5], [ry, ry], color="#334155", lw=2.0)
        ax.add_patch(mpatches.Rectangle((14.5, ry - 0.9), 5.6, 1.8, facecolor="#EED9B7", edgecolor="#B45309", lw=1.1, zorder=3))
        ax.text(17.3, ry, rtop, color="#0F172A", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=4)
        ax.plot([20.1, 25.0], [ry, ry], color="#334155", lw=2.0)
        ax.add_patch(mpatches.Circle((23.5, ry), 0.45, facecolor="#0F766E", zorder=4))
        ax.add_patch(mpatches.FancyBboxPatch((25.0, ry - 1.15), 10.6, 2.3, boxstyle="round,pad=0.12", facecolor=badge_fc, edgecolor=badge_ec, lw=1.1, zorder=3))
        ax.text(30.3, ry, vout, color="#0F172A", fontsize=7.6, fontweight="bold", ha="center", va="center", zorder=4)
        ax.plot([23.5, 23.5], [ry, ry - 2.3], color="#334155", lw=1.6)
        ax.plot([23.5, 37.5], [ry - 2.3, ry - 2.3], color="#334155", lw=1.6)
        ax.add_patch(mpatches.Rectangle((37.5, ry - 3.1), 5.4, 1.6, facecolor="#EED9B7", edgecolor="#B45309", lw=1.1, zorder=3))
        ax.text(40.2, ry - 2.3, rbot, color="#0F172A", fontsize=7.4, fontweight="bold", ha="center", va="center", zorder=4)
        ax.plot([42.9, 45.2], [ry - 2.3, ry - 2.3], color="#0F172A", lw=1.8)
        ax.text(46.8, ry - 2.3, "GND", color="#0F172A", fontsize=7.5, fontweight="bold", ha="center", va="center")

    yb = 48.2
    ax.add_patch(mpatches.FancyBboxPatch((53.0, yb - 2.6), 11.5, 5.2, boxstyle="round,pad=0.2", facecolor="#EFF6FF", edgecolor="#2563EB", lw=1.2, zorder=2))
    ax.text(58.75, yb + 0.6, "TCRT5000 / HW-201", color="#1E3A8A", fontsize=8.2, fontweight="bold", ha="center")
    ax.text(58.75, yb - 1.2, "VCC=+3.3V | GND | DO", color="#475569", fontsize=7.4, ha="center")
    ax.plot([64.5, 70.0], [yb, yb], color="#0F766E", lw=2.2)
    ax.add_patch(mpatches.Rectangle((70.0, yb - 0.9), 5.8, 1.8, facecolor="#EED9B7", edgecolor="#B45309", lw=1.1, zorder=3))
    ax.text(72.9, yb, "1 kΩ", color="#0F172A", fontsize=8.0, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([75.8, 84.5], [yb, yb], color="#0F766E", lw=2.2)
    ax.add_patch(mpatches.Circle((80.2, yb), 0.45, facecolor="#0F766E", zorder=4))
    ax.plot([80.2, 80.2], [yb, yb - 2.4], color="#334155", lw=1.8)
    ax.add_patch(mpatches.Circle((80.2, yb - 3.6), 1.35, facecolor="#D97706", edgecolor="#92400E", lw=1.1, zorder=3))
    ax.text(80.2, yb - 3.6, "10nF", color="#FFFFFF", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([80.2, 80.2], [yb - 5.0, yb - 6.5], color="#0F172A", lw=2.0)
    ax.text(80.2, yb - 7.6, "GND", color="#0F172A", fontsize=7.8, fontweight="bold", ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((84.5, yb - 1.8), 11.7, 3.6, boxstyle="round,pad=0.15", facecolor="#CCFBF1", edgecolor="#0F766E", lw=1.2, zorder=3))
    ax.text(90.35, yb, "Bundok: IO35,26,27,14,13\nKap: IO32(P7) & IO33(P8)", color="#065F46", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=4)

    ax.add_patch(mpatches.FancyBboxPatch((53.0, 34.8), 43.0, 4.8, boxstyle="round,pad=0.2", facecolor="#ECFDF5", edgecolor="#059669", lw=1.1, zorder=2))
    ax.text(
        74.5,
        37.2,
        "Kapatagan Bucket State Rule: Left (-6°) = (1,0)  ->  Mid = (0,0)  ->  Right (+6°) = (0,1)\n"
        "IO32/IO33 support RTC interrupt wakeup; 1kΩ + 10nF prevents bounce or false rain triggers.",
        color="#065F46",
        fontsize=7.2,
        fontweight="bold",
        ha="center",
        va="center",
        linespacing=1.4,
    )

    # Panel C
    ax.plot([16.0, 34.0], [23.8, 23.8], color="#EF4444", lw=2.6)
    ax.text(16.0, 24.7, "+5V Bus (from UPS)", color="#DC2626", fontsize=8.0, fontweight="bold", ha="left", va="bottom")
    ax.add_patch(mpatches.FancyBboxPatch((21.5, 18.2), 9.0, 4.2, boxstyle="round,pad=0.15", facecolor="#1E293B", edgecolor="#7C3AED", lw=1.4, zorder=3))
    ax.text(26.0, 20.3, "P-MOSFET\nIRF9540N\n(S -> D)", color="#FFFFFF", fontsize=7.3, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([23.5, 23.5], [22.4, 23.8], color="#EF4444", lw=2.0)
    ax.plot([17.5, 17.5], [23.8, 17.5], color="#334155", lw=1.6)
    ax.add_patch(mpatches.Rectangle((15.8, 19.6), 3.4, 1.5, facecolor="#EED9B7", edgecolor="#B45309", zorder=4))
    ax.text(17.5, 20.35, "10 kΩ", color="#0F172A", fontsize=7.1, fontweight="bold", ha="center", va="center", zorder=5)
    ax.plot([17.5, 21.5], [17.5, 19.3], color="#7C3AED", lw=1.8)

    ax.add_patch(mpatches.FancyBboxPatch((13.5, 11.2), 8.2, 3.6, boxstyle="round,pad=0.15", facecolor="#334155", edgecolor="#0F172A", lw=1.2, zorder=3))
    ax.text(17.6, 13.0, "2N2222A\n(C -> E)", color="#FFFFFF", fontsize=7.3, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([17.5, 17.5], [14.8, 17.5], color="#7C3AED", lw=1.8)
    ax.plot([17.5, 17.5], [11.2, 6.6], color="#0F172A", lw=2.0)
    ax.text(17.5, 5.4, "GND Bus", color="#0F172A", fontsize=7.8, fontweight="bold", ha="center")

    ax.text(4.6, 13.0, "P9: IO25", color="#7C3AED", fontsize=7.8, fontweight="bold", ha="center", va="center")
    ax.plot([7.6, 8.8], [13.0, 13.0], color="#7C3AED", lw=1.8)
    ax.add_patch(mpatches.Rectangle((8.8, 12.2), 3.4, 1.5, facecolor="#EED9B7", edgecolor="#B45309", zorder=4))
    ax.text(10.5, 12.95, "1 kΩ", color="#0F172A", fontsize=7.0, fontweight="bold", ha="center", va="center", zorder=5)
    ax.plot([12.2, 13.5], [13.0, 13.0], color="#7C3AED", lw=1.8)
    ax.plot([8.0, 8.0], [13.0, 6.6], color="#334155", lw=1.4)
    ax.add_patch(mpatches.Rectangle((6.4, 8.6), 3.2, 1.4, facecolor="#EED9B7", edgecolor="#B45309", zorder=4))
    ax.text(8.0, 9.3, "100k", color="#0F172A", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=5)

    ax.plot([30.5, 38.0], [20.3, 20.3], color="#DB2777", lw=2.4)
    ax.text(34.3, 21.5, "Switched +5V", color="#BE185D", fontsize=7.4, fontweight="bold", ha="center")
    ax.plot([34.5, 34.5], [20.3, 15.8], color="#DB2777", lw=1.6)
    ax.add_patch(mpatches.FancyBboxPatch((32.5, 11.4), 4.0, 4.4, boxstyle="round,pad=0.15", facecolor="#0F172A", edgecolor="#DC2626", lw=1.3, zorder=3))
    ax.text(34.5, 13.6, "470 µF\n+5V/GND", color="#FFFFFF", fontsize=6.8, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([34.5, 34.5], [11.4, 6.6], color="#0F172A", lw=1.8)
    ax.plot([17.5, 43.0], [6.6, 6.6], color="#0F172A", lw=2.0)

    ax.add_patch(mpatches.FancyBboxPatch((38.2, 15.6), 9.2, 6.8, boxstyle="round,pad=0.15", facecolor="#FCE7F3", edgecolor="#DB2777", lw=1.3, zorder=3))
    ax.text(42.8, 19.0, "ESP32-CAM\n(Kapatagan)\nOR MQ135\n(Bundok)", color="#831843", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=4)

    # Panel D
    ax.plot([61.5, 76.0], [24.6, 24.6], color="#F97316", lw=2.4)
    ax.text(60.8, 24.6, "+3.3V (P1)", color="#EA580C", fontsize=7.4, fontweight="bold", ha="right", va="center")
    ax.plot([64.5, 64.5], [24.6, 20.5], color="#334155", lw=1.6)
    ax.plot([70.0, 70.0], [24.6, 18.0], color="#334155", lw=1.6)
    ax.add_patch(mpatches.Rectangle((62.8, 22.0), 3.4, 1.3, facecolor="#EED9B7", edgecolor="#B45309", zorder=4))
    ax.text(64.5, 22.65, "4.7k", color="#0F172A", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=5)
    ax.add_patch(mpatches.Rectangle((68.3, 22.0), 3.4, 1.3, facecolor="#EED9B7", edgecolor="#B45309", zorder=4))
    ax.text(70.0, 22.65, "4.7k", color="#0F172A", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=5)

    ax.plot([61.5, 76.0], [20.5, 20.5], color="#2563EB", lw=2.0)
    ax.plot([61.5, 76.0], [18.0, 18.0], color="#0284C7", lw=2.0)
    ax.text(60.8, 20.5, "P33 IO21 SDA", color="#1D4ED8", fontsize=7.2, fontweight="bold", ha="right", va="center")
    ax.text(60.8, 18.0, "P36 IO22 SCL", color="#0369A1", fontsize=7.2, fontweight="bold", ha="right", va="center")

    ax.add_patch(mpatches.FancyBboxPatch((76.2, 20.8), 19.2, 4.4, boxstyle="round,pad=0.15", facecolor="#DBEAFE", edgecolor="#2563EB", lw=1.2, zorder=3))
    ax.text(85.8, 23.0, "Bosch BMP280 (Both Nodes · 0x76)\nVerify Chip ID = 0x58 on boot", color="#1E3A8A", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=4)
    ax.add_patch(mpatches.FancyBboxPatch((76.2, 15.6), 19.2, 4.0, boxstyle="round,pad=0.15", facecolor="#E0F2FE", edgecolor="#0284C7", lw=1.2, zorder=3))
    ax.text(85.8, 17.6, "BH1750 Lux (Bundok · 0x23)\nShares Pins 33 & 36 cleanly", color="#0C4A6E", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=4)

    ax.plot([52.5, 96.5], [13.8, 13.8], color="#E2E8F0", lw=1.2)
    ax.add_patch(mpatches.FancyBboxPatch((53.5, 6.4), 12.0, 4.8, boxstyle="round,pad=0.15", facecolor="#FEF3C7", edgecolor="#D97706", lw=1.2, zorder=3))
    ax.text(59.5, 8.8, "5 V 1 W Solar\nPanel (+ / -)", color="#92400E", fontsize=7.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.plot([65.5, 79.5], [9.4, 9.4], color="#EF4444", lw=2.2)
    ax.add_patch(mpatches.Rectangle((69.5, 8.2), 5.6, 2.4, facecolor="#111827", edgecolor="#000000", zorder=4))
    ax.add_patch(mpatches.Rectangle((73.6, 8.2), 1.0, 2.4, facecolor="#CBD5E1", zorder=5))
    ax.text(72.3, 11.4, "1N5819 (Stripe -> UPS)", color="#0F172A", fontsize=7.3, fontweight="bold", ha="center")
    ax.plot([65.5, 79.5], [7.2, 7.2], color="#0F172A", lw=2.0)
    ax.add_patch(mpatches.FancyBboxPatch((79.5, 6.2), 15.8, 5.2, boxstyle="round,pad=0.15", facecolor="#1E40AF", edgecolor="#1E3A8A", lw=1.2, zorder=3))
    ax.text(87.4, 8.8, "5 V UPS IN+ / GND\n(Never drains at night)", color="#FFFFFF", fontsize=7.4, fontweight="bold", ha="center", va="center", zorder=4)

    out_p = OUT_DIR / "perfboard_subcircuits_closeup.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


# ---------------------------------------------------------------------------
# 5. Physical Fit Inside 158x90x60 mm IP65 Box & 3D Tray (7x9 cm Perfboard)
# ---------------------------------------------------------------------------
def draw_enclosure_fit() -> Path:
    fig, ax = plt.subplots(figsize=(16, 9.2), dpi=180, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 58)
    ax.axis("off")

    add_banner(
        ax,
        "158 × 90 × 60 mm IP65 ENCLOSURE FIT — 7×9 cm PERFBOARD + 38-PIN ESP32",
        "Measured Tray Clearance: 90 mm Length & 70 mm Width Fit Inside internal_electronics_tray.stl (144 × 76 mm)",
        top=57.2,
    )

    ax.add_patch(mpatches.FancyBboxPatch((2.0, 4.0), 53.0, 46.0, boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.5, zorder=1))
    ax.text(28.5, 47.8, "TOP-DOWN PLAN INSIDE 158 × 90 × 60 mm JUNCTION BOX", color="#0F172A", fontsize=9.8, fontweight="bold", ha="center")

    sc = 0.28
    ox, oy = 6.2, 14.5
    ax.add_patch(mpatches.FancyBboxPatch((ox, oy), 158 * sc, 90 * sc, boxstyle="round,pad=0.4", facecolor="#E2E8F0", edgecolor="#334155", lw=2.2, zorder=2))
    for cx_m, cy_m in [(6, 6), (152, 6), (6, 84), (152, 84)]:
        ax.add_patch(mpatches.Circle((ox + cx_m * sc, oy + cy_m * sc), 3.8 * sc, facecolor="#CBD5E1", edgecolor="#475569", lw=1.2, zorder=3))

    tx, ty = ox + 7 * sc, oy + 7 * sc
    ax.add_patch(mpatches.FancyBboxPatch((tx, ty), 144 * sc, 76 * sc, boxstyle="round,pad=0.25", facecolor="#F8FAFC", edgecolor="#0F766E", lw=1.8, linestyle="--", zorder=3))
    ax.text(tx + 72 * sc, ty + 74 * sc, "Tray Inner Bay (139×71 mm clear | 98×68 PCB zone)", color="#0F766E", fontsize=7.2, fontweight="bold", ha="center", zorder=4)

    # 7x9 cm (90 x 70 mm) perfboard seated on PCB side of tray
    px, py = tx + 3.5 * sc, ty + 3.0 * sc
    ax.add_patch(mpatches.Rectangle((px, py), 90 * sc, 70 * sc, facecolor="#047857", edgecolor="#064E3B", lw=1.8, zorder=4))
    ax.text(px + 45 * sc, py + 64 * sc, "7×9 cm Perfboard (90 × 70 mm)", color="#ECFDF5", fontsize=7.3, fontweight="bold", ha="center", zorder=5)

    # 38-pin ESP32 (~55 x 28 mm)
    ax.add_patch(mpatches.Rectangle((px + 12 * sc, py + 21 * sc), 55 * sc, 28 * sc, facecolor="#1E293B", edgecolor="#94A3B8", lw=1.4, zorder=5))
    ax.text(px + 39.5 * sc, py + 35 * sc, "38-Pin ESP32\nDevKit (19×2)", color="#FFFFFF", fontsize=7.3, fontweight="bold", ha="center", va="center", zorder=6)
    ax.add_patch(mpatches.Rectangle((px - 3 * sc, py + 30 * sc), 6 * sc, 10 * sc, facecolor="#94A3B8", edgecolor="#334155", zorder=6))
    ax.text(ox - 0.5, py + 35 * sc, "USB\nGland", color="#DC2626", fontsize=7.0, fontweight="bold", ha="right", va="center")

    bx, by = px + 96 * sc, ty + 39 * sc
    ax.add_patch(mpatches.FancyBboxPatch((bx, by), 42 * sc, 28 * sc, boxstyle="round,pad=0.2", facecolor="#1E40AF", edgecolor="#1E3A8A", lw=1.4, zorder=4))
    ax.text(bx + 21 * sc, by + 14 * sc, "5V 2A UPS\nModule", color="#FFFFFF", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=5)

    cx_bat, cy_bat = px + 96 * sc, ty + 7 * sc
    ax.add_patch(mpatches.FancyBboxPatch((cx_bat, cy_bat), 42 * sc, 25 * sc, boxstyle="round,pad=0.2", facecolor="#0284C7", edgecolor="#0369A1", lw=1.4, zorder=4))
    ax.text(cx_bat + 21 * sc, cy_bat + 12.5 * sc, "18650 Sled\n(3000mAh)", color="#FFFFFF", fontsize=7.2, fontweight="bold", ha="center", va="center", zorder=5)

    ax.annotate("", xy=(ox, oy - 2.6), xytext=(ox + 158 * sc, oy - 2.6), arrowprops=dict(arrowstyle="<->", color="#0F172A", lw=1.4))
    ax.text(ox + 79 * sc, oy - 4.2, "158.0 mm Box Outer Width (7×9 cm fits snug along 71 mm tray width)", color="#0F172A", fontsize=7.8, fontweight="bold", ha="center")
    ax.text(28.5, 6.2, "Tip: 7×9 cm fits snugly on 5 mm standoffs (file 1 mm off 4 corners if tight, or use 6×8 cm for zero trimming).", color="#475569", fontsize=7.5, fontweight="bold", ha="center")

    # Side Cutaway
    ax.add_patch(mpatches.FancyBboxPatch((57.0, 4.0), 41.0, 46.0, boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.5, zorder=1))
    ax.text(77.5, 47.8, "SIDE HEIGHT CLEARANCE (60 mm BOX)", color="#0F172A", fontsize=10.0, fontweight="bold", ha="center")

    sy0 = 12.0
    sh_sc = 0.48
    ax.add_patch(mpatches.Rectangle((63.5, sy0), 27.0, 56 * sh_sc, facecolor="#F1F5F9", edgecolor="#334155", lw=2.2, zorder=2))
    ax.add_patch(mpatches.Rectangle((63.0, sy0 + 56 * sh_sc), 28.0, 4 * sh_sc, facecolor="#475569", edgecolor="#0F172A", lw=1.4, zorder=3))
    ax.add_patch(mpatches.Rectangle((62.8, sy0 + 60 * sh_sc), 28.4, 2.2 * sh_sc, facecolor="#0F172A", zorder=4))
    ax.text(92.0, sy0 + 61 * sh_sc, "2mm Black\nTPU Gasket", color="#0F172A", fontsize=7.2, fontweight="bold", va="center")

    ax.add_patch(mpatches.Rectangle((65.0, sy0 + 1.5 * sh_sc), 24.0, 3.0 * sh_sc, facecolor="#CBD5E1", edgecolor="#0F766E", lw=1.4, zorder=3))
    ax.text(77.0, sy0 + 3.0 * sh_sc, "3D Tray Base", color="#065F46", fontsize=6.6, fontweight="bold", ha="center", va="center", zorder=4)
    ax.add_patch(mpatches.Rectangle((67.0, sy0 + 4.5 * sh_sc), 1.4, 5.0 * sh_sc, facecolor="#94A3B8", edgecolor="#475569", zorder=3))
    ax.add_patch(mpatches.Rectangle((85.6, sy0 + 4.5 * sh_sc), 1.4, 5.0 * sh_sc, facecolor="#94A3B8", edgecolor="#475569", zorder=3))

    ax.add_patch(mpatches.Rectangle((65.8, sy0 + 9.5 * sh_sc), 22.4, 2.2 * sh_sc, facecolor="#047857", edgecolor="#064E3B", lw=1.4, zorder=4))
    ax.annotate("7×9 cm\nPerfboard", xy=(65.8, sy0 + 10.6 * sh_sc), xytext=(62.6, sy0 + 10.6 * sh_sc), color="#047857", fontsize=6.9, fontweight="bold", ha="right", va="center", arrowprops=dict(arrowstyle="-", color="#047857", lw=1.0))

    ax.add_patch(mpatches.Rectangle((67.5, sy0 + 11.7 * sh_sc), 15.2, 8.5 * sh_sc, facecolor="#0F172A", zorder=4))
    ax.add_patch(mpatches.Rectangle((67.0, sy0 + 20.2 * sh_sc), 16.2, 7.5 * sh_sc, facecolor="#1E293B", edgecolor="#60A5FA", lw=1.4, zorder=5))
    ax.text(75.1, sy0 + 24.0 * sh_sc, "38-Pin ESP32", color="#FFFFFF", fontsize=7.1, fontweight="bold", ha="center", va="center", zorder=6)

    ax.add_patch(mpatches.Rectangle((84.6, sy0 + 11.7 * sh_sc), 2.3, 13.0 * sh_sc, facecolor="#DC2626", edgecolor="#7F1D1D", zorder=5))
    ax.text(85.75, sy0 + 26.8 * sh_sc, "470µF", color="#DC2626", fontsize=6.9, fontweight="bold", ha="center")

    ax.annotate("", xy=(91.5, sy0 + 27.7 * sh_sc), xytext=(91.5, sy0 + 55.5 * sh_sc), arrowprops=dict(arrowstyle="<->", color="#0F766E", lw=1.6))
    ax.text(92.2, sy0 + 41.5 * sh_sc, "~26 mm\nSpare\nLid Space!", color="#0F766E", fontsize=7.6, fontweight="bold", va="center")

    ax.text(
        77.5,
        7.5,
        "Total stack height = ~28 mm (vs 54–56 mm inside lid).\n"
        "5 mm M3 standoffs keep solder pins clear of tray floor!",
        color="#334155",
        fontsize=7.8,
        fontweight="bold",
        ha="center",
        va="center",
        linespacing=1.4,
    )

    out_p = OUT_DIR / "perfboard_enclosure_fit.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


def build_combined_2pcb_sheet(bundok_p: Path, kapatagan_p: Path) -> Path:
    """Stitch both final green 7x9 cm perfboard maps onto one printable dual-board reference poster."""
    from PIL import Image, ImageDraw

    im_a = Image.open(bundok_p).convert("RGB")
    im_b = Image.open(kapatagan_p).convert("RGB")
    target_w = max(im_a.width, im_b.width)
    if im_a.width != target_w:
        im_a = im_a.resize((target_w, int(im_a.height * target_w / im_a.width)), Image.Resampling.LANCZOS)
    if im_b.width != target_w:
        im_b = im_b.resize((target_w, int(im_b.height * target_w / im_b.width)), Image.Resampling.LANCZOS)

    pad = 40
    gap = 48
    canvas = Image.new("RGB", (target_w + 2 * pad, im_a.height + im_b.height + 2 * pad + gap), (241, 245, 249))
    canvas.paste(im_a, (pad, pad))
    draw = ImageDraw.Draw(canvas)
    sep_y = pad + im_a.height + gap // 2
    draw.line([(pad + 60, sep_y), (target_w + pad - 60, sep_y)], fill=(148, 163, 184), width=4)
    canvas.paste(im_b, (pad, pad + im_a.height + gap))

    out_p = OUT_DIR / "final_all_2_green_pcbs.png"
    canvas.save(out_p, optimize=True)
    return out_p


def main() -> int:
    bundok_p = draw_bundok_perfboard()
    kapatagan_p = draw_kapatagan_perfboard()
    paths = [
        draw_parts_guide(),
        bundok_p,
        kapatagan_p,
        build_combined_2pcb_sheet(bundok_p, kapatagan_p),
        draw_subcircuits_closeup(),
        draw_enclosure_fit(),
    ]
    for p in paths:
        size_kb = p.stat().st_size / 1024.0
        print(f"Generated {p.relative_to(ROOT)} ({size_kb:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
