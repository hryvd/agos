#!/usr/bin/env python3
"""
Batangan Grid v3.0 — Visual Wiring Photo Generator (Rain Prox + Tipping Bucket + ESP32-CAM)
===========================================================================================
Generates two 200 DPI wiring blueprints in docs/images/perfboard/:
  1. rain_cam_option_a_38pin.png       (Recommended: 38-Pin ESP32 + GPIO25 Switch + Switched ESP32-CAM)
  2. rain_cam_option_b_standalone.png  (Minimal Bench Demo: Single AI-Thinker ESP32-CAM GPIO13/14)
"""

from __future__ import annotations

import math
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

BANDS = {
    "1k": ("#78350F", "#111827", "#DC2626", "#F59E0B"),     # Brown-Black-Red-Gold
    "10k": ("#78350F", "#111827", "#EA580C", "#F59E0B"),    # Brown-Black-Orange-Gold
    "18k": ("#78350F", "#64748B", "#EA580C", "#F59E0B"),    # Brown-Gray-Orange-Gold
    "100k": ("#78350F", "#111827", "#EAB308", "#F59E0B"),   # Brown-Black-Yellow-Gold
}


def add_banner(ax: plt.Axes, title: str, subtitle: str, w: float = 120.0, top: float = 71.2) -> None:
    ax.add_patch(
        mpatches.FancyBboxPatch(
            (1.5, top - 5.4),
            w - 3.0,
            4.8,
            boxstyle="round,pad=0.25",
            facecolor="#0F172A",
            edgecolor="none",
            zorder=2,
        )
    )
    ax.text(w / 2.0, top - 2.1, title, color="#FFFFFF", fontsize=14.4, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(w / 2.0, top - 4.1, subtitle, color="#94A3B8", fontsize=9.3, ha="center", va="center", zorder=3)


def draw_wire(
    ax: plt.Axes,
    pts: Sequence[Tuple[float, float]],
    color: str,
    lw: float = 2.1,
    linestyle: str = "-",
    dot_start: bool = False,
    dot_end: bool = False,
    z: int = 4,
) -> None:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, lw=lw, linestyle=linestyle, solid_capstyle="round", solid_joinstyle="round", zorder=z)
    if dot_start and pts:
        ax.add_patch(mpatches.Circle(pts[0], 0.42, facecolor=color, edgecolor="#0F172A", lw=0.6, zorder=z + 2))
    if dot_end and pts:
        ax.add_patch(mpatches.Circle(pts[-1], 0.42, facecolor=color, edgecolor="#0F172A", lw=0.6, zorder=z + 2))


def badge(
    ax: plt.Axes,
    x: float,
    y: float,
    text: str,
    color: str = "#0F172A",
    bg: str = "#FFFFFF",
    edge: str = "#94A3B8",
    fontsize: float = 6.2,
    ha: str = "center",
    va: str = "center",
    z: int = 12,
) -> None:
    ax.text(
        x,
        y,
        text,
        color=color,
        fontsize=fontsize,
        fontweight="bold",
        ha=ha,
        va=va,
        bbox=dict(facecolor=bg, edgecolor=edge, alpha=0.96, lw=0.85, boxstyle="round,pad=0.18"),
        zorder=z,
    )


def draw_resistor(
    ax: plt.Axes,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    value_key: str,
    label: str,
    label_pos: str = "above",
    label_dist: float = 1.05,
    z: int = 8,
) -> None:
    cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    dist = math.hypot(x2 - x1, y2 - y1)

    ax.plot([x1, x2], [y1, y2], color="#64748B", lw=2.0, zorder=z - 1)
    for px, py in ((x1, y1), (x2, y2)):
        ax.add_patch(mpatches.Circle((px, py), 0.36, facecolor="#CBD5E1", edgecolor="#334155", lw=0.6, zorder=z))

    blen = min(max(dist * 0.62, 3.2), 4.6)
    bh = 1.35
    trans = mtransforms.Affine2D().rotate_around(cx, cy, math.radians(ang)) + ax.transData
    body = mpatches.FancyBboxPatch(
        (cx - blen / 2, cy - bh / 2),
        blen,
        bh,
        boxstyle="round,pad=0.08",
        facecolor="#F1DEC0",
        edgecolor="#92400E",
        lw=1.1,
        zorder=z + 1,
    )
    body.set_transform(trans)
    ax.add_patch(body)

    bw = blen * 0.115
    for ox, col in zip((-blen * 0.30, -blen * 0.10, blen * 0.10, blen * 0.31), BANDS[value_key]):
        rect = mpatches.Rectangle((cx + ox - bw / 2, cy - bh / 2 - 0.06), bw, bh + 0.12, facecolor=col, edgecolor="none", zorder=z + 2)
        rect.set_transform(trans)
        ax.add_patch(rect)

    pos = {
        "above": (cx, cy + label_dist, "center", "bottom"),
        "below": (cx, cy - label_dist, "center", "top"),
        "left": (cx - blen * 0.58 - 0.5, cy, "right", "center"),
        "right": (cx + blen * 0.58 + 0.5, cy, "left", "center"),
    }[label_pos]
    badge(ax, pos[0], pos[1], label, color="#0F172A", bg="#FFFFFF", edge="#94A3B8", fontsize=6.0, ha=pos[2], va=pos[3], z=z + 3)


def draw_ceramic_cap(ax: plt.Axes, cx: float, cy: float, label: str = "10 nF", label_pos: str = "right", z: int = 8) -> None:
    is_100n = "100" in label
    fc = "#F59E0B" if is_100n else "#D97706"
    ec = "#92400E" if is_100n else "#78350F"
    ax.plot([cx, cx], [cy - 1.3, cy + 1.3], color="#64748B", lw=1.8, zorder=z - 1)
    ax.add_patch(mpatches.Ellipse((cx, cy), 1.85, 1.35, facecolor=fc, edgecolor=ec, lw=1.1, zorder=z + 1))
    ax.text(cx, cy, "104" if is_100n else "103", color="#FFFFFF", fontsize=4.6, fontweight="bold", ha="center", va="center", zorder=z + 2)
    off = 1.25 if label_pos in ("left", "right") else 1.05
    if label_pos == "right":
        badge(ax, cx + off, cy, label, color="#78350F", bg="#FEF3C7", edge="#D97706", fontsize=5.8, ha="left", z=z + 3)
    elif label_pos == "left":
        badge(ax, cx - off, cy, label, color="#78350F", bg="#FEF3C7", edge="#D97706", fontsize=5.8, ha="right", z=z + 3)
    elif label_pos == "below":
        badge(ax, cx, cy - off, label, color="#78350F", bg="#FEF3C7", edge="#D97706", fontsize=5.8, va="top", z=z + 3)
    else:
        badge(ax, cx, cy + off, label, color="#78350F", bg="#FEF3C7", edge="#D97706", fontsize=5.8, va="bottom", z=z + 3)


def draw_electrolytic_cap(ax: plt.Axes, cx: float, cy: float, r: float = 2.45, label: str = "470 µF\n10V", z: int = 9) -> None:
    ax.plot([cx, cx], [cy - r - 1.0, cy + r + 1.0], color="#64748B", lw=2.2, zorder=z - 1)
    ax.add_patch(mpatches.Circle((cx, cy), r, facecolor="#0F172A", edgecolor="#94A3B8", lw=1.5, zorder=z + 1))
    # Bold white '-' stripe aligned down toward GND
    ax.add_patch(mpatches.Wedge((cx, cy), r * 0.96, 225, 315, width=r * 0.36, facecolor="#E2E8F0", edgecolor="none", zorder=z + 2))
    ax.text(cx, cy + 0.35, label, color="#FFFFFF", fontsize=5.9, fontweight="bold", ha="center", va="center", zorder=z + 3)
    ax.text(cx + 0.9, cy + r + 0.35, "+", color="#DC2626", fontsize=9.0, fontweight="bold", ha="left", va="bottom", zorder=z + 3)
    ax.text(cx + 0.9, cy - r - 0.35, "– (GND)", color="#0F172A", fontsize=6.4, fontweight="bold", ha="left", va="top", zorder=z + 3)


def draw_tcrt5000_module(ax: plt.Axes, x: float, y: float, name: str) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    """Draw blue TCRT5000 / HW-201 IR proximity module centered horizontally at x..x+9, y..y+8. Returns (vcc, do, gnd) pin coords."""
    w, h = 9.0, 6.8
    ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor="#1D4ED8", edgecolor="#1E3A8A", lw=1.4, zorder=5))
    # Dual IR LED head sticking left
    ax.add_patch(mpatches.Rectangle((x - 1.6, y + 1.6), 1.8, 3.6, facecolor="#0F172A", edgecolor="#334155", lw=1.0, zorder=6))
    ax.add_patch(mpatches.Circle((x - 0.7, y + 4.2), 0.58, facecolor="#93C5FD", edgecolor="#1E293B", lw=0.6, zorder=7))
    ax.add_patch(mpatches.Circle((x - 0.7, y + 2.5), 0.58, facecolor="#1E3A8A", edgecolor="#60A5FA", lw=0.6, zorder=7))
    # Blue 10k potentiometer box
    ax.add_patch(mpatches.Rectangle((x + 2.2, y + 2.2), 2.3, 2.3, facecolor="#2563EB", edgecolor="#DBEAFE", lw=0.9, zorder=6))
    ax.add_patch(mpatches.Circle((x + 3.35, y + 3.35), 0.7, facecolor="#E2E8F0", edgecolor="#475569", lw=0.6, zorder=7))
    # LM393 comparator chip
    ax.add_patch(mpatches.Rectangle((x + 5.1, y + 2.4), 1.6, 2.0, facecolor="#1E293B", edgecolor="#64748B", lw=0.7, zorder=6))
    ax.text(x + 3.4, y + 5.65, name, color="#FFFFFF", fontsize=6.4, fontweight="bold", ha="center", va="center", zorder=7)
    ax.text(x + 3.4, y + 1.0, "TCRT5000", color="#BFDBFE", fontsize=5.2, fontweight="bold", ha="center", va="center", zorder=7)

    # 3 right header pins: VCC (top), DO (mid), GND (bot)
    pins = [
        ("VCC", x + w, y + 5.1, "#FDBA74"),
        ("DO",  x + w, y + 3.4, "#5EEAD4"),
        ("GND", x + w, y + 1.7, "#CBD5E1"),
    ]
    coords = []
    for plbl, px, py, pcol in pins:
        ax.add_patch(mpatches.Rectangle((px - 0.2, py - 0.35), 0.9, 0.7, facecolor="#F59E0B", edgecolor="#78350F", lw=0.6, zorder=7))
        ax.text(px - 0.45, py, plbl, color=pcol, fontsize=5.1, fontweight="bold", ha="right", va="center", zorder=8)
        coords.append((px + 0.7, py))
    return coords[0], coords[1], coords[2]


def draw_tipping_bucket_unit(ax: plt.Axes, cx: float, y_base: float, compact: bool = False) -> None:
    """Draw physical cross-section of Kapatagan ±6 deg tipping bucket + centered white blade target."""
    box_h = 16.6 if compact else 19.6
    top_t = y_base + box_h - 1.2
    ax.add_patch(mpatches.FancyBboxPatch((3.0 if compact else 3.2, y_base - 1.0), 29.0, box_h, boxstyle="round,pad=0.2", facecolor="#F8FAFC", edgecolor="#CBD5E1", lw=1.2, zorder=3))
    ax.text(17.7, top_t - 0.9, "DRY REAR TIPPING BUCKET & OPTICAL FLAG", color="#0F766E", fontsize=7.0 if compact else 7.2, fontweight="bold", ha="center", zorder=6)
    ax.text(17.7, top_t - 2.3, "82.17 cm² Funnel -> 0.20 mm/tip (1.64 mL/tip) | Magnet-Free", color="#475569", fontsize=5.9 if compact else 6.1, ha="center", zorder=6)

    # Seesaw pivot triangle
    px, py = cx, y_base + (3.6 if compact else 4.3)
    ax.add_patch(mpatches.Polygon([(px - 1.7, py - 2.0), (px + 1.7, py - 2.0), (px, py)], facecolor="#64748B", edgecolor="#0F172A", lw=1.2, zorder=5))

    # Tilted bucket seesaw (-6 deg rotated)
    trans = mtransforms.Affine2D().rotate_around(px, py, math.radians(-8.5)) + ax.transData
    seesaw = mpatches.Polygon(
        [(px - 8.0, py), (px + 8.0, py), (px + 6.0, py + 2.4), (px, py + 3.0), (px - 6.0, py + 2.4)],
        facecolor="#E2E8F0",
        edgecolor="#334155",
        lw=1.3,
        zorder=6,
    )
    seesaw.set_transform(trans)
    ax.add_patch(seesaw)

    # White matte optical flag rising from rear arm
    flag_h = 4.2 if compact else 5.0
    flag = mpatches.FancyBboxPatch((px - 1.15, py + 2.9), 2.3, flag_h, boxstyle="round,pad=0.06", facecolor="#FFFFFF", edgecolor="#0F766E", lw=1.4, zorder=7)
    flag.set_transform(trans)
    ax.add_patch(flag)
    lbl = ax.text(px, py + 2.9 + flag_h / 2.0, "WHITE\nFLAG", color="#0F766E", fontsize=4.4 if compact else 4.6, fontweight="bold", ha="center", va="center", zorder=8)
    lbl.set_transform(trans)

    # Ghost alternate +6 deg flag outline
    trans_r = mtransforms.Affine2D().rotate_around(px, py, math.radians(8.5)) + ax.transData
    ghost = mpatches.FancyBboxPatch((px - 1.05, py + 2.9), 2.1, flag_h, boxstyle="round,pad=0.05", facecolor="none", edgecolor="#94A3B8", lw=1.0, linestyle="--", zorder=5)
    ghost.set_transform(trans_r)
    ax.add_patch(ghost)

    # Dual IR targets at -6 deg & +6 deg beside the flag
    ty = py + (4.9 if compact else 6.0)
    ax.add_patch(mpatches.FancyBboxPatch((px - 7.3, ty), 3.4, 2.0, boxstyle="round,pad=0.1", facecolor="#0F766E", edgecolor="#064E3B", zorder=6))
    ax.text(px - 5.6, ty + 1.0, "L\n-6°", color="#FFFFFF", fontsize=5.0, fontweight="bold", ha="center", va="center", zorder=7)
    ax.add_patch(mpatches.FancyBboxPatch((px + 3.9, ty), 3.4, 2.0, boxstyle="round,pad=0.1", facecolor="#0284C7", edgecolor="#0C4A6E", zorder=6))
    ax.text(px + 5.6, ty + 1.0, "R\n+6°", color="#FFFFFF", fontsize=5.0, fontweight="bold", ha="center", va="center", zorder=7)
    ax.annotate("", xy=(px - 3.6, ty + 1.0), xytext=(px + 3.6, ty + 1.0), arrowprops=dict(arrowstyle="<->", color="#0F766E", lw=1.25))
    ax.text(px, ty + 2.6, "3.3 mm Optical Gap", color="#0F766E", fontsize=5.3 if compact else 5.5, fontweight="bold", ha="center", zorder=7)

    # Truth table strip
    ax.add_patch(mpatches.FancyBboxPatch((3.8, y_base - 0.5), 27.4, 2.3, boxstyle="round,pad=0.1", facecolor="#ECFDF5", edgecolor="#059669", lw=1.0, zorder=5))
    ax.text(17.5, y_base + 0.65, "Rest -6°: (1,0)  |  Mid 0°: (0,0)  |  Rest +6°: (0,1)\nFirmware counts 1 tip ONLY on verified (1,0) <-> (0,1)", color="#065F46", fontsize=5.5, fontweight="bold", ha="center", va="center", linespacing=1.20, zorder=6)


def draw_ai_thinker_cam(
    ax: plt.Axes,
    cx: float,
    cy: float,
    w: float = 16.0,
    h: float = 28.0,
    left_tags: Sequence[Tuple[str, str, str, str]] = (),
    right_tags: Sequence[Tuple[str, str, str, str]] = (),
    sd_warning: bool = False,
) -> Tuple[dict, dict]:
    """
    Draw AI-Thinker ESP32-CAM facing Camera & microSD side UP, Antenna at TOP.
    Returns dicts of left_pin_coords[name] and right_pin_coords[name].
    """
    x0, y0 = cx - w / 2.0, cy - h / 2.0
    # Top antenna tab extension
    ax.add_patch(mpatches.Rectangle((cx - w * 0.34, y0 + h - 0.4), w * 0.68, 3.2, facecolor="#1E293B", edgecolor="#64748B", lw=1.1, zorder=4))
    ax.plot([cx - 3.5, cx - 3.5, cx + 3.5, cx + 3.5], [y0 + h + 0.3, y0 + h + 2.1, y0 + h + 2.1, y0 + h + 0.3], color="#FBBF24", lw=1.6, zorder=5)
    ax.text(cx, y0 + h + 3.5, "VIEW: CAMERA & SD SIDE UP (ANTENNA AT TOP)", color="#0F172A", fontsize=6.4, fontweight="bold", ha="center", zorder=7)

    # Main PCB body
    ax.add_patch(mpatches.FancyBboxPatch((x0, y0), w, h, boxstyle="round,pad=0.18", facecolor="#1E293B", edgecolor="#94A3B8", lw=1.6, zorder=5))

    # microSD metal cage near bottom
    sd_w, sd_h = w * 0.54, h * 0.30
    ax.add_patch(mpatches.Rectangle((cx - sd_w / 2, y0 + 1.1), sd_w, sd_h, facecolor="#CBD5E1", edgecolor="#475569", lw=1.2, zorder=6))
    ax.text(cx, y0 + 1.1 + sd_h / 2, "microSD\n(EMPTY)" if sd_warning else "microSD\nSlot", color="#0F172A", fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=7)

    # OV2640 Camera Module + circular lens in center-top
    cam_s = w * 0.37
    cam_cy = cy + 1.8
    ax.add_patch(mpatches.Rectangle((cx - cam_s / 2, cam_cy - cam_s / 2), cam_s, cam_s, facecolor="#0F172A", edgecolor="#64748B", lw=1.2, zorder=6))
    ax.add_patch(mpatches.Circle((cx, cam_cy), cam_s * 0.34, facecolor="#334155", edgecolor="#94A3B8", lw=1.1, zorder=7))
    ax.add_patch(mpatches.Circle((cx, cam_cy), cam_s * 0.16, facecolor="#38BDF8", edgecolor="#0F172A", lw=0.8, zorder=8))
    ax.text(cx, cam_cy + cam_s * 0.65, "OV2640", color="#E2E8F0", fontsize=5.4, fontweight="bold", ha="center", va="bottom", zorder=7)

    # Onboard Flash LED indicator (IO4) - place label neatly on dark PCB above chip
    ax.add_patch(mpatches.Rectangle((x0 + 2.0, y0 + 2.2), 1.6, 1.6, facecolor="#FDE047", edgecolor="#CA8A04", lw=0.8, zorder=7))
    ax.text(x0 + 2.8, y0 + 4.3, "LED\nOFF", color="#FEF08A", fontsize=4.3, fontweight="bold", ha="center", va="bottom", zorder=7)

    left_names = ["5V", "GND", "IO12", "IO13", "IO15", "IO14", "IO2", "IO4"]
    right_names = ["3V3", "IO16", "IO0", "GND", "VCC", "U0R", "U0T", "GND"]
    ys = [y0 + h - 2.6 - i * ((h - 5.2) / 7.0) for i in range(8)]

    l_coords, r_coords = {}, {}
    l_tag_map = {t[0]: t for t in left_tags}
    r_tag_map = {t[0]: t for t in right_tags}

    for i, (nm, py) in enumerate(zip(left_names, ys)):
        px = x0 + 0.85
        active_col = l_tag_map[nm][2] if nm in l_tag_map else "#64748B"
        ax.add_patch(mpatches.Circle((px, py), 0.48, facecolor="#FBBF24" if nm in l_tag_map else "#475569", edgecolor="#0F172A", lw=0.7, zorder=8))
        ax.text(px + 0.85, py, nm, color="#FFFFFF" if nm in l_tag_map else "#94A3B8", fontsize=5.6, fontweight="bold", ha="left", va="center", zorder=8)
        l_coords[nm] = (x0, py)
        if nm in l_tag_map:
            _, note, bg, fg = l_tag_map[nm]
            if note:
                badge(ax, x0 - 1.2, py, note, color=fg, bg=bg, edge=fg, fontsize=5.1, ha="right", z=10)

    for i, (nm, py) in enumerate(zip(right_names, ys)):
        px = x0 + w - 0.85
        key = f"{nm}_{i}" if nm == "GND" else nm
        disp_key = nm
        ax.add_patch(mpatches.Circle((px, py), 0.48, facecolor="#FBBF24" if (nm in r_tag_map or key in r_tag_map) else "#475569", edgecolor="#0F172A", lw=0.7, zorder=8))
        ax.text(px - 0.85, py, nm, color="#FFFFFF" if (nm in r_tag_map or key in r_tag_map) else "#94A3B8", fontsize=5.6, fontweight="bold", ha="right", va="center", zorder=8)
        r_coords[nm] = (x0 + w, py)
        r_coords[key] = (x0 + w, py)
        tkey = key if key in r_tag_map else (nm if nm in r_tag_map else None)
        if tkey:
            _, note, bg, fg = r_tag_map[tkey]
            if note:
                badge(ax, x0 + w + 1.2, py, note, color=fg, bg=bg, edge=fg, fontsize=5.1, ha="left", z=10)

    return l_coords, r_coords


def add_footer(ax: plt.Axes, note: str, items: Sequence[Tuple[str, str]] = None, z: int = 2) -> None:
    ax.add_patch(mpatches.FancyBboxPatch((1.5, 0.8), 117.0, 5.2, boxstyle="round,pad=0.2", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.2, zorder=z))
    if items is None:
        items = [
            ("#EF4444", "+5V Power"),
            ("#F97316", "+3.3V Sensors"),
            ("#0F172A", "Common GND"),
            ("#0F766E", "RAIN_L (1k+10nF)"),
            ("#0284C7", "RAIN_R (1k+10nF)"),
            ("#7C3AED", "GPIO25 Ctrl"),
            ("#DB2777", "SW_5V -> CAM"),
        ]
    x_c = 2.8
    step = 114.5 / len(items)
    for col, txt in items:
        ax.add_patch(mpatches.Rectangle((x_c, 4.15), 1.8, 0.95, facecolor=col, edgecolor="#334155", lw=0.6, zorder=z + 1))
        ax.text(x_c + 2.2, 4.62, txt, color="#0F172A", fontsize=6.9, fontweight="bold", va="center", zorder=z + 1)
        x_c += step
    ax.text(60.0, 2.05, note, color="#475569", fontsize=7.5, ha="center", va="center", zorder=z + 1)


# ---------------------------------------------------------------------------
# 1. Option A — Recommended: 38-Pin ESP32 + Dual Rain Prox + Switched ESP32-CAM
# ---------------------------------------------------------------------------
def draw_option_a_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(18.5, 11.2), dpi=200, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 72)
    ax.axis("off")

    add_banner(
        ax,
        "OPTION A (RECOMMENDED) — 38-PIN ESP32 + DUAL RAIN PROX + SWITCHED ESP32-CAM",
        "kapatagan_main_38pin.ino + kapatagan_eye_cam.ino  |  Only 2 Power Wires to ESP32-CAM (0 mA Idle)  |  JPEG via Wi-Fi",
    )

    # Outer Section Cards
    ax.add_patch(mpatches.FancyBboxPatch((2.0, 7.6), 31.8, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#0F766E", lw=1.5, zorder=1))
    ax.text(17.9, 62.6, "1. TIPPING BUCKET & 2× TCRT5000", color="#0F766E", fontsize=8.8, fontweight="bold", ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((37.5, 7.6), 44.2, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#2563EB", lw=1.5, zorder=1))
    ax.text(59.6, 62.6, "2. 38-PIN ESP32 CONTROLLER & GPIO25 POWER SWITCH", color="#1E3A8A", fontsize=8.8, fontweight="bold", ha="center")

    ax.add_patch(mpatches.FancyBboxPatch((85.5, 7.6), 32.8, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#BE185D", lw=1.5, zorder=1))
    ax.text(101.9, 62.6, "3. SWITCHED EYE CAMERA (ESP32-CAM)", color="#9D174D", fontsize=8.8, fontweight="bold", ha="center")

    # Left Column: Bucket + 2x TCRT5000 + RC Filters
    draw_tipping_bucket_unit(ax, 17.7, 39.2)

    vcc_l, do_l, gnd_l = draw_tcrt5000_module(ax, 5.2, 26.2, "RAIN_L (IO32)")
    vcc_r, do_r, gnd_r = draw_tcrt5000_module(ax, 5.2, 13.6, "RAIN_R (IO33)")

    # +3.3V bus & GND bus inside Left card (routed cleanly at y=59.8 ABOVE bucket box)
    draw_wire(ax, [vcc_l, (17.5, vcc_l[1]), (17.5, 36.2), (3.4, 36.2), (3.4, 59.8)], "#F97316", lw=2.0, dot_start=True)
    draw_wire(ax, [vcc_r, (17.5, vcc_r[1])], "#F97316", lw=2.0, dot_end=True)
    draw_wire(ax, [gnd_l, (19.0, gnd_l[1]), (19.0, 9.2), (103.5, 9.2)], "#0F172A", lw=2.2, dot_start=True)
    draw_wire(ax, [gnd_r, (19.0, gnd_r[1])], "#0F172A", lw=2.0, dot_end=True)

    # RC Filter Left
    draw_wire(ax, [do_l, (21.5, do_l[1])], "#0F766E", lw=2.1)
    draw_resistor(ax, 21.5, do_l[1], 27.5, do_l[1], "1k", "1 kΩ", label_pos="above", label_dist=0.9)
    draw_wire(ax, [(27.5, do_l[1]), (34.8, do_l[1])], "#0F766E", lw=2.2)
    draw_ceramic_cap(ax, 29.2, do_l[1] - 2.3, "10 nF", label_pos="right")
    draw_wire(ax, [(29.2, do_l[1]), (29.2, do_l[1] - 1.0)], "#0F766E", lw=1.6, dot_start=True)
    draw_wire(ax, [(29.2, do_l[1] - 3.6), (29.2, do_l[1] - 5.2), (19.0, do_l[1] - 5.2)], "#0F172A", lw=1.6, dot_end=True)

    # RC Filter Right
    draw_wire(ax, [do_r, (21.5, do_r[1])], "#0284C7", lw=2.1)
    draw_resistor(ax, 21.5, do_r[1], 27.5, do_r[1], "1k", "1 kΩ", label_pos="above", label_dist=0.9)
    draw_wire(ax, [(27.5, do_r[1]), (36.0, do_r[1])], "#0284C7", lw=2.2)
    draw_ceramic_cap(ax, 29.2, do_r[1] - 2.3, "10 nF", label_pos="right")
    draw_wire(ax, [(29.2, do_r[1]), (29.2, do_r[1] - 1.0)], "#0284C7", lw=1.6, dot_start=True)
    draw_wire(ax, [(29.2, do_r[1] - 3.6), (29.2, 9.2)], "#0F172A", lw=1.6, dot_end=True)

    # Center Column: 38-Pin ESP32 DevKit (x=42.5..76.5, y=34.5..50.5)
    ex0, ey0, ew, eh = 42.2, 34.5, 34.2, 16.0
    ax.add_patch(mpatches.FancyBboxPatch((ex0, ey0), ew, eh, boxstyle="round,pad=0.22", facecolor="#1E293B", edgecolor="#64748B", lw=1.8, zorder=5))
    ax.add_patch(mpatches.Rectangle((ex0 - 1.4, ey0 + eh / 2 - 1.8), 2.4, 3.6, facecolor="#CBD5E1", edgecolor="#475569", lw=1.2, zorder=6))
    ax.text(ex0 - 0.2, ey0 + eh / 2, "USB", color="#0F172A", fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=7)
    ax.add_patch(mpatches.Rectangle((ex0 + ew - 5.8, ey0 + 2.8), 5.0, eh - 5.6, facecolor="#0F172A", edgecolor="#38BDF8", lw=1.1, linestyle="--", zorder=6))
    ax.text(ex0 + ew - 3.3, ey0 + eh / 2, "WROOM\nANT", color="#7DD3FC", fontsize=5.8, fontweight="bold", ha="center", va="center", zorder=7)
    ax.text(ex0 + ew * 0.43, ey0 + eh / 2, "38-Pin ESP32-WROOM-32\n(19×2 Female Header)\nRuns Rain + SoftAP", color="#F8FAFC", fontsize=7.3, fontweight="bold", ha="center", va="center", zorder=7)

    # 19 top pins (P19..P1) and 19 bottom pins (P20..P38)
    pin_xs = [ex0 + 1.6 + i * ((ew - 3.2) / 18.0) for i in range(19)]
    active_top = {
        0:  ("P19:5V",   "#FCA5A5", "#991B1B"),
        5:  ("P14:GND",  "#E2E8F0", "#334155"),
        10: ("P9:IO25",  "#FBCFE8", "#831843"),
        11: ("P8:IO33",  "#BAE6FD", "#0369A1"),
        12: ("P7:IO32",  "#99F6E4", "#0F766E"),
        18: ("P1:3V3",   "#FED7AA", "#9A3412"),
    }
    active_bot = {
        4:  ("P24:IO2",  "#BBF7D0", "#166534"),
        5:  ("P25:IO0",  "#F1F5F9", "#334155"),
        18: ("P38:GND",  "#E2E8F0", "#334155"),
    }
    for i, px in enumerate(pin_xs):
        py_t, py_b = ey0 + eh, ey0
        if i in active_top:
            lbl, bg, fg = active_top[i]
            ax.add_patch(mpatches.Circle((px, py_t), 0.44, facecolor="#FBBF24", edgecolor="#0F172A", lw=0.7, zorder=8))
            ax.text(px, py_t - 0.8, lbl, color=bg, fontsize=5.2, fontweight="bold", ha="center", va="top", rotation=-52, zorder=8)
        else:
            ax.add_patch(mpatches.Circle((px, py_t), 0.25, facecolor="#475569", zorder=7))
        if i in active_bot:
            lbl, bg, fg = active_bot[i]
            ax.add_patch(mpatches.Circle((px, py_b), 0.44, facecolor="#FBBF24", edgecolor="#0F172A", lw=0.7, zorder=8))
            ax.text(px, py_b + 0.8, lbl, color=bg, fontsize=5.2, fontweight="bold", ha="center", va="bottom", rotation=52, zorder=8)
        else:
            ax.add_patch(mpatches.Circle((px, py_b), 0.25, facecolor="#475569", zorder=7))

    # Connect Left RC filters -> Top corridor -> P7(IO32 @ idx 12) & P8(IO33 @ idx 11)
    draw_wire(ax, [(34.8, do_l[1]), (34.8, 57.5), (pin_xs[12], 57.5), (pin_xs[12], ey0 + eh)], "#0F766E", lw=2.1, dot_end=True)
    draw_wire(ax, [(36.0, do_r[1]), (36.0, 55.6), (pin_xs[11], 55.6), (pin_xs[11], ey0 + eh)], "#0284C7", lw=2.1, dot_end=True)

    # +3.3V from P1 (idx 18) -> top rail (y=59.8) -> left card corner (x=3.4)
    draw_wire(ax, [(pin_xs[18], ey0 + eh), (pin_xs[18], 59.8), (3.4, 59.8)], "#F97316", lw=2.1, dot_start=True)

    # P14 (GND) -> GND spine & P38 (GND) -> GND bus (y=9.2)
    draw_wire(ax, [(pin_xs[5], ey0 + eh), (pin_xs[5], 53.6), (39.0, 53.6), (39.0, 9.2)], "#0F172A", lw=1.8, linestyle="--", dot_start=True)
    draw_wire(ax, [(pin_xs[18], ey0), (pin_xs[18], 9.2)], "#0F172A", lw=2.2, dot_start=True)

    # 5V 2A UPS Power block (Bottom-Left of Center column, x=40.0..52.2, y=10.5..18.5)
    ax.add_patch(mpatches.FancyBboxPatch((39.5, 11.2), 13.0, 7.6, boxstyle="round,pad=0.16", facecolor="#1E3A8A", edgecolor="#93C5FD", lw=1.4, zorder=6))
    ax.text(46.0, 15.0, "5V 2A UPS\n+ 18650\n(Main Supply)", color="#FFFFFF", fontsize=6.4, fontweight="bold", ha="center", va="center", zorder=7)
    draw_wire(ax, [(43.8, 18.8), (43.8, 22.8), (40.2, 22.8), (40.2, 53.0), (pin_xs[0], 53.0), (pin_xs[0], ey0 + eh)], "#EF4444", lw=2.2, dot_end=True)
    draw_wire(ax, [(46.0, 11.2), (46.0, 9.2)], "#0F172A", lw=2.0, dot_end=True)

    # Status LED (P24 idx 4) & Tactile SW1 (P25 idx 5) below ESP32 (y=22..33)
    draw_wire(ax, [(pin_xs[4], ey0), (pin_xs[4], 29.8)], "#16A34A", lw=1.8, dot_start=True)
    draw_resistor(ax, pin_xs[4], 29.8, pin_xs[4] - 4.2, 29.8, "1k", "1k", label_pos="above", label_dist=0.7)
    ax.add_patch(mpatches.Circle((pin_xs[4] - 4.2, 26.2), 1.15, facecolor="#22C55E", edgecolor="#14532D", lw=1.2, zorder=7))
    badge(ax, pin_xs[4] - 6.0, 26.2, "Green\nLED", color="#14532D", bg="#DCFCE7", edge="#16A34A", fontsize=5.2, ha="right")
    draw_wire(ax, [(pin_xs[4] - 4.2, 29.8), (pin_xs[4] - 4.2, 27.35)], "#16A34A", lw=1.6)
    draw_wire(ax, [(pin_xs[4] - 4.2, 25.05), (pin_xs[4] - 4.2, 22.0), (39.0, 22.0)], "#0F172A", lw=1.6, dot_end=True)

    draw_wire(ax, [(pin_xs[5], ey0), (pin_xs[5], 28.0)], "#334155", lw=1.8, dot_start=True)
    ax.add_patch(mpatches.FancyBboxPatch((pin_xs[5] - 1.2, 24.4), 2.4, 2.4, boxstyle="round,pad=0.08", facecolor="#E2E8F0", edgecolor="#475569", lw=1.2, zorder=7))
    ax.add_patch(mpatches.Circle((pin_xs[5], 25.6), 0.7, facecolor="#0F172A", zorder=8))
    badge(ax, pin_xs[5] + 1.8, 25.6, "SW1\n(IO0)", color="#0F172A", bg="#F8FAFC", edge="#475569", fontsize=5.2, ha="left")
    draw_wire(ax, [(pin_xs[5], 24.4), (pin_xs[5], 21.0), (39.0, 21.0)], "#0F172A", lw=1.6, dot_end=True)

    # High-Side 5V Switch Box (Bottom-Right of Center Column, x=54.6..80.8, y=10.8..31.8)
    ax.add_patch(mpatches.FancyBboxPatch((54.6, 10.8), 26.2, 21.0, boxstyle="round,pad=0.2", facecolor="#F5F3FF", edgecolor="#7C3AED", lw=1.4, zorder=3))
    ax.text(62.2, 29.8, "HIGH-SIDE SWITCH\n(GPIO25 -> 0 mA IDLE)", color="#5B21B6", fontsize=6.0, fontweight="bold", ha="center", va="center", linespacing=1.18, zorder=6)

    # Feed +5V from UPS -> Q2 Source (74.5, 25.0)
    draw_wire(ax, [(43.8, 22.8), (53.8, 22.8), (53.8, 28.0), (74.5, 28.0), (74.5, 25.0)], "#EF4444", lw=2.0, dot_start=True)

    # Q2 IRF9540N TO-220 (centered x=71.5, y=25.0)
    ax.add_patch(mpatches.Rectangle((67.5, 25.8), 8.0, 1.3, facecolor="#94A3B8", edgecolor="#475569", lw=0.9, zorder=6))
    ax.add_patch(mpatches.Circle((71.5, 26.45), 0.38, facecolor="#F8FAFC", edgecolor="#475569", zorder=7))
    ax.add_patch(mpatches.Rectangle((67.5, 24.0), 8.0, 1.8, facecolor="#0F172A", edgecolor="#475569", lw=1.0, zorder=7))
    ax.text(71.5, 24.9, "IRF9540N", color="#FFFFFF", fontsize=5.6, fontweight="bold", ha="center", va="center", zorder=8)
    for px_q, ql in ((68.5, "G"), (71.5, "D"), (74.5, "S")):
        ax.text(px_q, 23.3, ql, color="#5B21B6", fontsize=5.6, fontweight="bold", ha="center", va="top", zorder=8)

    # 10k pullup between Gate (68.5) and Source (74.5)
    draw_wire(ax, [(68.5, 24.0), (68.5, 20.8)], "#7C3AED", lw=1.5)
    draw_wire(ax, [(74.5, 24.0), (74.5, 20.8)], "#EF4444", lw=1.5)
    draw_resistor(ax, 68.5, 20.8, 74.5, 20.8, "10k", "10 kΩ Gate PU", label_pos="below", label_dist=0.8)

    # Q1 2N2222A TO-92 (centered x=64.0, y=13.5)
    ax.add_patch(mpatches.FancyBboxPatch((61.3, 12.6), 5.4, 2.0, boxstyle="round,pad=0.1", facecolor="#1E293B", edgecolor="#64748B", lw=1.0, zorder=7))
    ax.text(64.0, 13.6, "2N2222A", color="#FFFFFF", fontsize=5.2, fontweight="bold", ha="center", va="center", zorder=8)
    ax.text(61.2, 11.4, "E", color="#0F172A", fontsize=5.4, fontweight="bold", ha="right", va="top", zorder=8)
    ax.text(64.0, 12.1, "B", color="#7C3AED", fontsize=5.4, fontweight="bold", ha="center", va="top", zorder=8)
    ax.text(66.5, 13.8, "C", color="#7C3AED", fontsize=5.4, fontweight="bold", ha="left", va="bottom", zorder=8)
    draw_wire(ax, [(62.0, 12.6), (62.0, 9.2)], "#0F172A", lw=1.8, dot_end=True)  # E -> GND
    draw_wire(ax, [(66.0, 14.6), (66.0, 22.0), (68.5, 22.0)], "#7C3AED", lw=1.6, dot_end=True)  # C -> Q2 Gate

    # P9 (IO25 @ idx 10) -> right around x=79.5 (outside text!) -> into 100k pulldown + 1k base resistor -> Q1 Base
    draw_wire(ax, [(pin_xs[10], ey0 + eh), (pin_xs[10], 54.0), (79.5, 54.0), (79.5, 16.5), (58.2, 16.5)], "#7C3AED", lw=1.9, dot_start=True)
    draw_resistor(ax, 58.2, 16.5, 64.0, 16.5, "1k", "1 kΩ", label_pos="above", label_dist=0.75)
    draw_wire(ax, [(64.0, 16.5), (64.0, 14.6)], "#7C3AED", lw=1.6)
    draw_resistor(ax, 58.2, 16.5, 58.2, 11.8, "100k", "100k\nPD", label_pos="left", label_dist=0.65)
    draw_wire(ax, [(58.2, 11.8), (58.2, 9.2)], "#0F172A", lw=1.7, dot_end=True)

    # Right Column: Switched ESP32-CAM + 470uF + 100nF + Wi-Fi Link Box
    ax.add_patch(mpatches.FancyBboxPatch((87.2, 50.2), 29.4, 11.0, boxstyle="round,pad=0.2", facecolor="#EFF6FF", edgecolor="#2563EB", lw=1.4, zorder=4))
    ax.text(101.9, 59.3, "WI-FI SNAPSHOT LINK (ZERO SIGNAL WIRES)", color="#1D4ED8", fontsize=6.9, fontweight="bold", ha="center", zorder=6)
    ax.text(
        88.2,
        54.5,
        "1. GPIO25 HIGH -> SW_5V powers ESP32-CAM (~5 V)\n"
        "2. Joins 'BatanganGrid-Demo' (Ch 6, 192.168.4.20)\n"
        "3. POST http://192.168.4.1/api/cam/upload (SVGA/VGA)\n"
        "4. GPIO25 LOW -> Camera 0 mA OFF (< 1/min auto)",
        color="#1E293B",
        fontsize=6.1,
        va="center",
        linespacing=1.30,
        zorder=6,
    )

    l_cam, r_cam = draw_ai_thinker_cam(
        ax,
        cx=107.4,
        cy=29.5,
        w=15.6,
        h=26.2,
        left_tags=[
            ("5V",  "Pin 1: 5V IN", "#FCE7F3", "#BE185D"),
            ("GND", "Pin 2: GND",   "#E2E8F0", "#0F172A"),
        ],
        right_tags=[],
        sd_warning=False,
    )
    badge(ax, 107.4, 14.3, "GPIO4 Flash LED: Forced OFF in Firmware", color="#92400E", bg="#FEF3C7", edge="#D97706", fontsize=5.3, z=10)

    # ONLY 2 WIRES TO ESP32-CAM: SW_5V (pink) + GND (black) w/ 470uF + 100nF RIGHT at the input
    draw_wire(ax, [(71.5, 24.0), (71.5, 22.8), (83.0, 22.8), (83.0, l_cam["5V"][1]), l_cam["5V"]], "#DB2777", lw=2.5, dot_start=True, dot_end=True)
    badge(ax, 84.8, l_cam["5V"][1] + 2.0, "ONLY 2 WIRES\nTO CAM (J7)", color="#9D174D", bg="#FCE7F3", edge="#DB2777", fontsize=5.8)

    # Common GND wire up to CAM GND
    draw_wire(ax, [(103.5, 9.2), (94.0, 9.2), (94.0, l_cam["GND"][1]), l_cam["GND"]], "#0F172A", lw=2.4, dot_end=True)

    # Anti-Brownout 470 uF + 100 nF Caps bridged across SW_5V and GND right outside J7!
    draw_electrolytic_cap(ax, 87.8, 17.5, r=2.2, label="470 µF\n10V")
    draw_wire(ax, [(87.8, 20.8), (87.8, l_cam["5V"][1])], "#DB2777", lw=1.8, dot_end=True)
    draw_wire(ax, [(87.8, 14.2), (87.8, 9.2)], "#0F172A", lw=1.8, dot_end=True)

    draw_ceramic_cap(ax, 92.4, 18.0, "100 nF", label_pos="below")
    draw_wire(ax, [(92.4, 19.3), (92.4, l_cam["5V"][1])], "#DB2777", lw=1.5, dot_end=True)
    draw_wire(ax, [(92.4, 16.7), (92.4, 9.2)], "#0F172A", lw=1.5, dot_end=True)

    add_footer(
        ax,
        "Pre-Power Safety Check: Confirm SW_5V = 0.0 V at boot, 470 µF white '–' stripe points to GND, and TCRT5000 runs on +3.3 V before inserting ESP32/CAM.",
    )

    out_p = OUT_DIR / "rain_cam_option_a_38pin.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


def draw_aj_sr04m_module(ax: plt.Axes, x: float, y: float) -> Tuple[Tuple[float, float], Tuple[float, float], Tuple[float, float], Tuple[float, float]]:
    """Draw AJ-SR04M waterproof transducer probe + driver PCB. Returns (p5v, echo, trig, gnd) pin coords."""
    # Round waterproof ultrasonic probe on left
    px_c, py_c = x - 2.3, y + 3.0
    ax.plot([px_c + 1.1, x], [py_c, y + 3.0], color="#475569", lw=2.2, zorder=4)
    ax.add_patch(mpatches.Circle((px_c, py_c), 1.45, facecolor="#334155", edgecolor="#0F172A", lw=1.2, zorder=6))
    ax.add_patch(mpatches.Circle((px_c, py_c), 0.92, facecolor="#CBD5E1", edgecolor="#475569", lw=0.8, zorder=7))
    ax.text(px_c, py_c - 1.9, "Probe", color="#334155", fontsize=4.6, fontweight="bold", ha="center", va="top", zorder=7)

    # Blue driver PCB
    w, h = 9.0, 6.2
    ax.add_patch(mpatches.FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.12", facecolor="#0369A1", edgecolor="#0C4A6E", lw=1.4, zorder=5))
    ax.add_patch(mpatches.Rectangle((x + 1.2, y + 1.6), 3.0, 2.2, facecolor="#1E293B", edgecolor="#64748B", lw=0.8, zorder=6))
    ax.text(x + 2.7, y + 5.1, "AJ-SR04M", color="#FFFFFF", fontsize=6.0, fontweight="bold", ha="center", va="center", zorder=7)
    ax.text(x + 2.7, y + 0.75, "Mode 0 (5V)", color="#BAE6FD", fontsize=4.7, fontweight="bold", ha="center", va="center", zorder=7)

    pins = [
        ("5V",   x + w, y + 5.1, "#FCA5A5"),
        ("ECHO", x + w, y + 3.7, "#DDD6FE"),
        ("TRIG", x + w, y + 2.3, "#A5F3FC"),
        ("GND",  x + w, y + 0.9, "#CBD5E1"),
    ]
    coords = []
    for plbl, px, py, pcol in pins:
        ax.add_patch(mpatches.Rectangle((px - 0.2, py - 0.30), 0.85, 0.60, facecolor="#F59E0B", edgecolor="#78350F", lw=0.55, zorder=7))
        ax.text(px - 0.45, py, plbl, color=pcol, fontsize=4.8, fontweight="bold", ha="right", va="center", zorder=8)
        coords.append((px + 0.65, py))
    return coords[0], coords[1], coords[2], coords[3]


# ---------------------------------------------------------------------------
# 2. Option B — Standalone Bench Demo: Single AI-Thinker ESP32-CAM + AJ-SR04M
# ---------------------------------------------------------------------------
def draw_option_b_diagram() -> Path:
    fig, ax = plt.subplots(figsize=(18.5, 11.2), dpi=200, facecolor="#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, 120)
    ax.set_ylim(0, 72)
    ax.axis("off")

    add_banner(
        ax,
        "OPTION B (BENCH NODE) — SINGLE AI-THINKER ESP32-CAM + RAIN PROX + AJ-SR04M",
        "standalone_cam_rain_demo.ino  |  GPIO13/14 Rain Prox + GPIO15/12 AJ-SR04M (10k/18k!) + OV2640  |  microSD Slot Empty",
    )

    # Three Section Cards (give clean 4-unit vertical corridor x=35.4..39.5 between Left & Center)
    ax.add_patch(mpatches.FancyBboxPatch((1.8, 7.6), 33.4, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#0F766E", lw=1.5, zorder=1))
    ax.text(18.5, 62.6, "1. RAIN PROX, BUCKET & AJ-SR04M", color="#0F766E", fontsize=8.4, fontweight="bold", ha="center", zorder=6)

    ax.add_patch(mpatches.FancyBboxPatch((39.5, 7.6), 43.2, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#2563EB", lw=1.5, zorder=1))
    ax.text(61.1, 62.6, "2. AI-THINKER ESP32-CAM PIN MAP", color="#1E3A8A", fontsize=8.6, fontweight="bold", ha="center", zorder=6)

    ax.add_patch(mpatches.FancyBboxPatch((85.0, 7.6), 33.5, 56.6, boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#D97706", lw=1.5, zorder=1))
    ax.text(101.75, 62.6, "3. 5V POWER, 470µF CAP & FLASHING", color="#92400E", fontsize=8.6, fontweight="bold", ha="center", zorder=6)

    # Left Column: Compact Bucket top (y=41.5..58.0) + AJ-SR04M (y=33.8..40.0) + TCRT-L (y=22.8..29.6) + TCRT-R (y=12.0..18.8)
    draw_tipping_bucket_unit(ax, 18.6, 42.3, compact=True)

    us_5v, us_echo, us_trig, us_gnd = draw_aj_sr04m_module(ax, 6.2, 33.8)
    vcc_l, do_l, gnd_l = draw_tcrt5000_module(ax, 6.2, 22.8, "RAIN_L (IO13)")
    vcc_r, do_r, gnd_r = draw_tcrt5000_module(ax, 6.2, 12.0, "RAIN_R (IO14)")

    # Center Column: Large AI-Thinker ESP32-CAM
    l_cam, r_cam = draw_ai_thinker_cam(
        ax,
        cx=61.2,
        cy=28.0,
        w=17.8,
        h=31.0,
        left_tags=[
            ("5V",   "5V IN (2A)",        "#FEE2E2", "#DC2626"),
            ("GND",  "GND Bus",           "#E2E8F0", "#0F172A"),
            ("IO12", "US ECHO (10k/18k)", "#EDE9FE", "#5B21B6"),
            ("IO13", "RAIN_L (1k+10nF)",  "#CCFBF1", "#0F766E"),
            ("IO15", "US TRIG (Direct)",  "#CFFAFE", "#0E7490"),
            ("IO14", "RAIN_R (1k+10nF)",  "#E0F2FE", "#0369A1"),
            ("IO2",  "X FLASH STRAP",     "#FFF1F2", "#BE123C"),
            ("IO4",  "X FLASH LED (OFF)", "#FFF1F2", "#BE123C"),
        ],
        right_tags=[
            ("3V3",  "3.3V OUT -> TCRT",  "#FFEDD5", "#C2410C"),
            ("IO16", "X PSRAM CS",        "#FFF1F2", "#BE123C"),
            ("IO0",  "GND ONLY TO FLASH", "#EDE9FE", "#5B21B6"),
            ("GND_3","FTDI GND",          "#E2E8F0", "#0F172A"),
            ("VCC",  "OUT ONLY (Leave)",  "#F1F5F9", "#475569"),
            ("U0R",  "<- FTDI TX",        "#EFF6FF", "#1D4ED8"),
            ("U0T",  "-> FTDI RX",        "#EFF6FF", "#1D4ED8"),
            ("GND_7","Common GND",        "#E2E8F0", "#0F172A"),
        ],
        sd_warning=True,
    )

    # Connect +3.3V from ESP32-CAM Right Top Pin (3V3) around TOP (y=59.2, cleanly above bucket!) -> Left VCC rail (x=18.2)
    draw_wire(ax, [r_cam["3V3"], (80.6, r_cam["3V3"][1]), (80.6, 59.4), (3.0, 59.4), (3.0, 32.0), (18.2, 32.0), (18.2, vcc_r[1])], "#F97316", lw=2.0, dot_start=True)
    draw_wire(ax, [vcc_l, (18.2, vcc_l[1])], "#F97316", lw=1.9, dot_end=True)
    draw_wire(ax, [vcc_r, (18.2, vcc_r[1])], "#F97316", lw=1.9, dot_end=True)

    # Common GND spine (y=9.2) linking sensors + AJ-SR04M + CAM Left/Right GND + Power Supply GND
    draw_wire(ax, [gnd_l, (19.6, gnd_l[1]), (19.6, 9.2), (96.0, 9.2)], "#0F172A", lw=2.2, dot_start=True)
    draw_wire(ax, [gnd_r, (19.6, gnd_r[1])], "#0F172A", lw=2.0, dot_end=True)
    draw_wire(ax, [us_gnd, (19.6, us_gnd[1])], "#0F172A", lw=1.9, dot_end=True)
    draw_wire(ax, [l_cam["GND"], (38.8, l_cam["GND"][1]), (38.8, 9.2)], "#0F172A", lw=2.1, dot_start=True, dot_end=True)
    draw_wire(ax, [r_cam["GND_7"], (73.5, r_cam["GND_7"][1]), (73.5, 9.2)], "#0F172A", lw=2.0, dot_start=True, dot_end=True)

    # AJ-SR04M 5V -> join Top +5V Bus (y=60.8) along clean left margin x=2.3 (below bucket box at 40.6!)
    draw_wire(ax, [us_5v, (17.0, us_5v[1]), (17.0, 40.5), (2.3, 40.5), (2.3, 60.8), (41.0, 60.8)], "#EF4444", lw=2.0, dot_start=True, dot_end=True)

    # AJ-SR04M ECHO (y=37.5) -> 10k (Brown-Black-Orange) -> midpoint (x=27.2) -> 18k (Brown-Gray-Orange) to GND -> IO12
    draw_wire(ax, [us_echo, (21.5, us_echo[1])], "#7C3AED", lw=2.0)
    draw_resistor(ax, 21.5, us_echo[1], 27.2, us_echo[1], "10k", "10 kΩ", label_pos="above", label_dist=0.72)
    draw_resistor(ax, 27.2, us_echo[1], 27.2, 32.8, "18k", "18 kΩ\n(3.21V)", label_pos="right", label_dist=0.80)
    draw_wire(ax, [(27.2, 32.8), (27.2, 32.1), (19.6, 32.1)], "#0F172A", lw=1.6, dot_end=True)
    draw_wire(ax, [(27.2, us_echo[1]), (35.8, us_echo[1]), (35.8, l_cam["IO12"][1]), l_cam["IO12"]], "#7C3AED", lw=2.1, dot_start=True, dot_end=True)

    # AJ-SR04M TRIG (y=36.1) -> direct cyan wire via x=37.4 -> IO15
    draw_wire(ax, [us_trig, (21.0, us_trig[1]), (21.0, 31.1), (37.4, 31.1), (37.4, l_cam["IO15"][1]), l_cam["IO15"]], "#0891B2", lw=2.0, dot_end=True)

    # RC Filter Left -> CAM IO13 (corridor x=36.6)
    draw_wire(ax, [do_l, (22.0, do_l[1])], "#0F766E", lw=2.1)
    draw_resistor(ax, 22.0, do_l[1], 28.0, do_l[1], "1k", "1 kΩ", label_pos="above", label_dist=0.75)
    draw_ceramic_cap(ax, 29.6, do_l[1] - 2.3, "10 nF", label_pos="right")
    draw_wire(ax, [(29.6, do_l[1]), (29.6, do_l[1] - 1.0)], "#0F766E", lw=1.6, dot_start=True)
    draw_wire(ax, [(29.6, do_l[1] - 3.6), (29.6, do_l[1] - 5.2), (19.6, do_l[1] - 5.2)], "#0F172A", lw=1.6, dot_end=True)
    draw_wire(ax, [(28.0, do_l[1]), (36.6, do_l[1]), (36.6, l_cam["IO13"][1]), l_cam["IO13"]], "#0F766E", lw=2.1, dot_end=True)

    # RC Filter Right -> CAM IO14 (corridor x=38.1)
    draw_wire(ax, [do_r, (22.0, do_r[1])], "#0284C7", lw=2.1)
    draw_resistor(ax, 22.0, do_r[1], 28.0, do_r[1], "1k", "1 kΩ", label_pos="above", label_dist=0.75)
    draw_ceramic_cap(ax, 29.6, do_r[1] - 2.3, "10 nF", label_pos="right")
    draw_wire(ax, [(29.6, do_r[1]), (29.6, do_r[1] - 1.0)], "#0284C7", lw=1.6, dot_start=True)
    draw_wire(ax, [(29.6, do_r[1] - 3.6), (29.6, 9.2)], "#0F172A", lw=1.6, dot_end=True)
    draw_wire(ax, [(28.0, do_r[1]), (38.1, do_r[1]), (38.1, l_cam["IO14"][1]), l_cam["IO14"]], "#0284C7", lw=2.1, dot_end=True)

    # Right Column Top: 5V 2A Supply + 470uF Cap + 100nF
    ax.add_patch(mpatches.FancyBboxPatch((86.8, 43.2), 29.8, 17.5, boxstyle="round,pad=0.2", facecolor="#FEF2F2", edgecolor="#DC2626", lw=1.35, zorder=3))
    ax.text(101.7, 59.1, "REGULATED 5 V 2 A SUPPLY", color="#991B1B", fontsize=7.2, fontweight="bold", ha="center", zorder=6)

    ax.add_patch(mpatches.FancyBboxPatch((89.2, 47.2), 10.6, 8.0, boxstyle="round,pad=0.14", facecolor="#991B1B", edgecolor="#FCA5A5", lw=1.3, zorder=5))
    ax.text(94.5, 51.2, "5V 2A\nUSB / UPS\nSupply", color="#FFFFFF", fontsize=6.4, fontweight="bold", ha="center", va="center", zorder=6)

    # Exit +5V cleanly LEFT out of box via x=87.6 -> y=60.8 (ABOVE title!) -> CAM 5V Left Pin 1
    draw_wire(ax, [(99.8, 53.5), (113.5, 53.5)], "#EF4444", lw=2.0, dot_start=True)
    draw_wire(ax, [(89.2, 53.5), (87.6, 53.5), (87.6, 60.8), (41.0, 60.8), (41.0, l_cam["5V"][1]), l_cam["5V"]], "#EF4444", lw=2.3, dot_end=True)
    # GND from 5V Supply down to y=9.2
    draw_wire(ax, [(94.5, 47.2), (94.5, 44.6), (87.8, 44.6), (87.8, 9.2)], "#0F172A", lw=2.0, dot_end=True)

    # 470 uF + 100 nF inside Top Right box across +5V (y=53.5) and GND (y=44.6)
    draw_electrolytic_cap(ax, 107.0, 49.0, r=2.15, label="470 µF\n10V")
    draw_wire(ax, [(107.0, 52.1), (107.0, 53.5)], "#EF4444", lw=1.8, dot_end=True)
    draw_wire(ax, [(107.0, 45.9), (107.0, 44.6), (94.5, 44.6)], "#0F172A", lw=1.8, dot_start=True, dot_end=True)

    draw_ceramic_cap(ax, 113.5, 49.0, "100 nF", label_pos="below")
    draw_wire(ax, [(113.5, 50.3), (113.5, 53.5)], "#EF4444", lw=1.5)
    draw_wire(ax, [(113.5, 47.7), (113.5, 44.6), (107.0, 44.6)], "#0F172A", lw=1.5)

    # Right Column Mid: Flashing Instructions (ESP32-CAM-MB vs FTDI)
    ax.add_patch(mpatches.FancyBboxPatch((86.8, 22.8), 29.8, 18.2, boxstyle="round,pad=0.2", facecolor="#EFF6FF", edgecolor="#2563EB", lw=1.35, zorder=3))
    ax.text(101.7, 39.2, "HOW TO FLASH ESP32-CAM", color="#1D4ED8", fontsize=7.2, fontweight="bold", ha="center", zorder=6)
    ax.text(
        87.8,
        31.0,
        "• Board: AI Thinker ESP32-CAM (PSRAM Enabled)\n"
        "• Method 1 (Easy): Snap onto ESP32-CAM-MB USB dock\n"
        "• Method 2 (FTDI Adapter):\n"
        "   5V -> 5V | GND -> GND | TX -> U0R | RX -> U0T\n"
        "   Jumper IO0 <-> GND before powering up,\n"
        "   click Upload, REMOVE jumper & press RST!\n"
        "• Leave microSD empty (shares IO12/13/14/15).",
        color="#1E293B",
        fontsize=6.1,
        va="center",
        linespacing=1.32,
        zorder=6,
    )

    # Right Column Bottom: Scope & Option A Upgrade Note
    ax.add_patch(mpatches.FancyBboxPatch((86.8, 9.2), 29.8, 11.4, boxstyle="round,pad=0.2", facecolor="#FFFBEB", edgecolor="#D97706", lw=1.35, zorder=3))
    ax.text(101.7, 19.0, "OPTION B CAPABILITIES & LIMITS", color="#B45309", fontsize=6.9, fontweight="bold", ha="center", zorder=6)
    ax.text(
        87.8,
        14.0,
        "• Runs: 2× Rain Prox + AJ-SR04M + OV2640 + SoftAP\n"
        "• No BMP280, VBAT ADC1, microSD, or 0 mA switched CAM\n"
        "• Browse 'BatanganGrid-Demo' -> http://192.168.4.1",
        color="#78350F",
        fontsize=6.05,
        va="center",
        linespacing=1.36,
        zorder=6,
    )

    add_footer(
        ax,
        "Safety Check: Verify AJ-SR04M ECHO 10kΩ/18kΩ divider reads <= 3.25 V on IO12 (keeps IO12 LOW at boot) & 470 µF '–' stripe faces GND.",
        items=[
            ("#EF4444", "+5V Power"),
            ("#F97316", "+3.3V TCRT"),
            ("#0F172A", "Common GND"),
            ("#7C3AED", "ECHO 10k/18k (IO12)"),
            ("#0891B2", "TRIG (IO15)"),
            ("#0F766E", "RAIN_L (IO13)"),
            ("#0284C7", "RAIN_R (IO14)"),
        ],
    )

    out_p = OUT_DIR / "rain_cam_option_b_standalone.png"
    fig.savefig(out_p, bbox_inches="tight", pad_inches=0.18)
    plt.close(fig)
    return out_p


if __name__ == "__main__":
    p1 = draw_option_a_diagram()
    print(f"Generated {p1.relative_to(ROOT)} ({p1.stat().st_size / 1024:.1f} KB)")
    p2 = draw_option_b_diagram()
    print(f"Generated {p2.relative_to(ROOT)} ({p2.stat().st_size / 1024:.1f} KB)")
