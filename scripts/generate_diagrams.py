#!/usr/bin/env python3
"""
Batangan Grid Version 3 — High-Res Engineering Diagram & 3D Assembly Renderer
==============================================================================
Generates 5 publication-grade figures in docs/images/:
  1. system_architecture_v3.png   (Halo-free 2-node architecture, Dual BMP280, 7x Prox)
  2. bundok_3d_assembly.png       (4-view actual STL assembly on 158x90x60 box)
  3. kapatagan_3d_assembly.png    (4-view actual STL assembly on 158x90x60 box)
  4. proximity_sensing_detail.png (3-panel Vane Gray / Anemo / Bucket Prox detail)
  5. junction_box_integration.png (Orthographic cutaway of 158x90x60 box integration)
"""

from __future__ import annotations

import math
import os
from typing import Dict, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

os.makedirs("docs/images", exist_ok=True)


# ---------------------------------------------------------------------------
# 1. System Architecture Diagram (Halo-Free v3)
# ---------------------------------------------------------------------------
def draw_system_architecture() -> None:
    fig, ax = plt.subplots(figsize=(16, 9.5), dpi=180, facecolor="#f8fafc")
    ax.set_facecolor("#f8fafc")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")

    # Title banner
    ax.add_patch(mpatches.FancyBboxPatch((2, 55.5), 96, 5.0, boxstyle="round,pad=0.3",
                                         facecolor="#0f172a", edgecolor="none", zorder=2))
    ax.text(50, 58.6, "BATANGAN GRID v3.0 — TWO-NODE ARCHITECTURE (HALO-FREE)",
            color="#ffffff", fontsize=15, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(50, 56.6, "158 × 90 × 60 mm IP65 Junction Box Anchor  |  Dual Bosch BMP280  |  7× Unified TCRT5000 Proximity Sensors",
            color="#94a3b8", fontsize=10, ha="center", va="center", zorder=3)

    # Bundok Node Container
    ax.add_patch(mpatches.FancyBboxPatch((2.5, 11), 39.5, 42.5, boxstyle="round,pad=0.5",
                                         facecolor="#eff6ff", edgecolor="#1d4ed8", lw=2.0, zorder=1))
    ax.add_patch(mpatches.FancyBboxPatch((3.2, 48.2), 38.1, 4.5, boxstyle="round,pad=0.2",
                                         facecolor="#1e3a8a", edgecolor="none", zorder=2))
    ax.text(22.25, 51.0, "BUNDOK NODE  (Highland / Coast / Power)", color="#ffffff", fontsize=11.5, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(22.25, 49.0, "158×90×60 IP65 Box  |  18650 + 5V Solar / USB-C", color="#bfdbfe", fontsize=8.5, ha="center", va="center", zorder=3)

    bundok_heads = [
        (38.2, "#dbeafe", "#2563eb", "BUNDOK HEAD  ·  Wind, Barometer & Light",
         "• 4× TCRT5000 Staggered Gray-Code Vane (16 pts, Ø82 pod)\n• 1× TCRT5000 8-Stripe Anemometer (Ø56 pod)\n• BMP280 (I²C 0x76, Pressure/Temp) + BH1750 (Lux context)"),
        (27.5, "#e0f2fe", "#0284c7", "BAYBAY HEAD  ·  Coast Climate & Air Index",
         "• DHT22 Humidity & Temp (shared louvered collar)\n• MQ135 Relative Air Index (thermally isolated wing pod)\n• Dual-Thermometer Drift Flag (|ΔT_BMP280 - DHT22| > 1.5°C)"),
        (17.8, "#fef3c7", "#d97706", "KURYENTE HEAD  ·  Low-Voltage AC Bench Rig",
         "• ZMPT101B Isolated AC Sensing (12V AC LOW VOLTAGE ONLY)\n• 200 ms @ 2 kHz RMS + 60 Hz Zero-Cross + Outage Flag"),
    ]
    for y0, fc, ec, head_t, body_t in bundok_heads:
        ax.add_patch(mpatches.FancyBboxPatch((4.2, y0), 36.1, 8.6, boxstyle="round,pad=0.3",
                                             facecolor=fc, edgecolor=ec, lw=1.4, zorder=2))
        ax.text(5.2, y0 + 7.2, head_t, color=ec, fontsize=9.2, fontweight="bold", ha="left", va="center", zorder=3)
        ax.text(5.2, y0 + 3.4, body_t, color="#1e293b", fontsize=8.0, ha="left", va="center", zorder=3, linespacing=1.35)

    # Bundok PCB Pill
    ax.add_patch(mpatches.FancyBboxPatch((4.2, 12.2), 36.1, 4.3, boxstyle="round,pad=0.2",
                                         facecolor="#ffffff", edgecolor="#475569", lw=1.2, zorder=2))
    ax.text(22.25, 14.35, "Bundok 4-Layer PCB (98×68 mm) · ESP32-S3-MINI-1 · Green Status LED Only",
            color="#0f172a", fontsize=8.4, fontweight="bold", ha="center", va="center", zorder=3)

    # Kapatagan Node Container
    ax.add_patch(mpatches.FancyBboxPatch((58.0, 11), 39.5, 42.5, boxstyle="round,pad=0.5",
                                         facecolor="#ecfdf5", edgecolor="#047857", lw=2.0, zorder=1))
    ax.add_patch(mpatches.FancyBboxPatch((58.7, 48.2), 38.1, 4.5, boxstyle="round,pad=0.2",
                                         facecolor="#064e3b", edgecolor="none", zorder=2))
    ax.text(77.75, 51.0, "KAPATAGAN NODE  (Rain / River / Eye / Hub)", color="#ffffff", fontsize=11.5, fontweight="bold", ha="center", va="center", zorder=3)
    ax.text(77.75, 49.0, "158×90×60 IP65 Box  |  USB-C Hub + 18650 Backup", color="#a7f3d0", fontsize=8.5, ha="center", va="center", zorder=3)

    kap_heads = [
        (38.2, "#d1fae5", "#059669", "KAPATAGAN HEAD  ·  Proximity Tipping Bucket + BMP280",
         "• 2× TCRT5000 Dry Rear Cartridge (1,0) ↔ (0,1) — Zero Reed/Magnet\n• Real 140×72.8mm Funnel (82.17 cm² catch area, ~0.2 mm/tip)\n• BMP280 (I²C 0x76): ΔP Barometric Sync & Local Temp c(T)"),
        (27.5, "#cffafe", "#0891b2", "ILOG HEAD  ·  River Column Level & Rise Rate",
         "• JSN-SR04T Waterproof Ultrasonic (25 cm blind zone, overflow mark)\n• Local BMP280 Temp Compensation: c = 331.3 + 0.606·T_local\n• 5-Ping Median + 30s Rise Rate (cm/min) in Ø75mm Clear Column"),
        (17.8, "#f3e8ff", "#7e22ce", "EYE ADD-ON  ·  Event-Triggered Evidence Camera",
         "• AI-Thinker ESP32-CAM (OV2640), Switched 5V + 470 µF Bulk Cap\n• Off at Idle (0 mA) · Boots & Posts SVGA JPEG on Rule Trigger"),
    ]
    for y0, fc, ec, head_t, body_t in kap_heads:
        ax.add_patch(mpatches.FancyBboxPatch((59.7, y0), 36.1, 8.6, boxstyle="round,pad=0.3",
                                             facecolor=fc, edgecolor=ec, lw=1.4, zorder=2))
        ax.text(60.7, y0 + 7.2, head_t, color=ec, fontsize=9.0, fontweight="bold", ha="left", va="center", zorder=3)
        ax.text(60.7, y0 + 3.4, body_t, color="#1e293b", fontsize=8.0, ha="left", va="center", zorder=3, linespacing=1.35)

    # Kapatagan PCB Pill
    ax.add_patch(mpatches.FancyBboxPatch((59.7, 12.2), 36.1, 4.3, boxstyle="round,pad=0.2",
                                         facecolor="#ffffff", edgecolor="#475569", lw=1.2, zorder=2))
    ax.text(77.75, 14.35, "Kapatagan 4-Layer PCB (98×68 mm) · ESP32-S3-MINI-1 · Wi-Fi AP Hub",
            color="#0f172a", fontsize=8.4, fontweight="bold", ha="center", va="center", zorder=3)

    # Center Links (ESP-NOW + Dual BMP280 Sync + 4 Link Rules)
    ax.annotate("", xy=(57.8, 36.0), xytext=(42.2, 36.0),
                arrowprops=dict(arrowstyle="->,head_width=0.5,head_length=0.6", color="#ea580c", lw=3.2), zorder=4)
    ax.add_patch(mpatches.FancyBboxPatch((43.4, 37.5), 13.2, 6.2, boxstyle="round,pad=0.2",
                                         facecolor="#fff7ed", edgecolor="#ea580c", lw=1.5, zorder=3))
    ax.text(50.0, 41.8, "ESP-NOW (1 Hz)", color="#c2410c", fontsize=9.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(50.0, 39.2, "48 B Packet\nFixed Wi-Fi Ch", color="#7c2d12", fontsize=8.0, ha="center", va="center", zorder=4)

    ax.add_patch(mpatches.FancyBboxPatch((43.4, 24.5), 13.2, 8.8, boxstyle="round,pad=0.2",
                                         facecolor="#fef2f2", edgecolor="#dc2626", lw=1.3, zorder=3))
    ax.text(50.0, 31.6, "DUAL BMP280 SYNC", color="#b91c1c", fontsize=8.5, fontweight="bold", ha="center", va="center", zorder=4)
    ax.text(50.0, 27.9, "• ΔP Cross-Node Check\n• 3h Pressure Trend\n• Local T for River c(T)", color="#450a0a", fontsize=7.6, ha="center", va="center", zorder=4, linespacing=1.35)

    # Bottom Bar: 4 Link Rules & Wi-Fi AP Dashboard
    ax.add_patch(mpatches.FancyBboxPatch((2.5, 2.0), 39.5, 6.8, boxstyle="round,pad=0.3",
                                         facecolor="#f1f5f9", edgecolor="#64748b", lw=1.3, zorder=2))
    ax.text(22.25, 6.9, "STAGE STIMULI (BENCH SAFE)", color="#334155", fontsize=9.2, fontweight="bold", ha="center", va="center")
    ax.text(22.25, 4.0, "3-Speed Fan · Hand over BH1750 · Covered Warm Cup · Alcohol Swab\n12V AC Pot/Switch (LOW VOLTAGE) · 50 mL & 250 mL Measured Pours",
            color="#475569", fontsize=8.0, ha="center", va="center", linespacing=1.35)

    ax.add_patch(mpatches.FancyBboxPatch((44.5, 2.0), 53.0, 6.8, boxstyle="round,pad=0.3",
                                         facecolor="#0f172a", edgecolor="#0284c7", lw=1.6, zorder=2))
    ax.text(71.0, 6.9, "BATANGANGRID-DEMO WI-FI DASHBOARD  (QR ACCESS · 6 LIVE TILES · NO INTERNET)",
            color="#38bdf8", fontsize=9.2, fontweight="bold", ha="center", va="center")
    ax.text(71.0, 4.0, "Link Rules:  [1] Storm Watch (Rain+Gust)   [2] Flood Watch (Rain→River+Eye)   [3] Line Check   [4] Corrosion Check",
            color="#e2e8f0", fontsize=8.0, ha="center", va="center")
    ax.annotate("", xy=(77.75, 9.0), xytext=(77.75, 11.0),
                arrowprops=dict(arrowstyle="->,head_width=0.4", color="#0284c7", lw=2.2), zorder=4)

    plt.tight_layout()
    fig.savefig("docs/images/system_architecture_v3.png", dpi=180, facecolor="#f8fafc")
    plt.close(fig)
    print("  [IMG] system_architecture_v3.png")


# ---------------------------------------------------------------------------
# 2 & 3. 4-View Actual 3D Mesh Assembly Renders
# ---------------------------------------------------------------------------
def render_3mf_views(scene_path: str, out_path: str, title: str, explode_z: Dict[str, float]) -> None:
    scene = trimesh.load(scene_path)
    fig = plt.figure(figsize=(15, 10.5), dpi=160, facecolor="#0f172a")
    views = [
        (24, -52, "Isometric View (Assembled)", False),
        (6, -90, "Front Orthographic (XZ)", False),
        (6, 0, "Right Side Profile (YZ)", False),
        (22, -48, "Exploded Vertical Integration Stack", True),
    ]

    # Compute global span across assembled meshes
    all_pts = np.vstack([g.vertices for g in scene.geometry.values()])
    mn, mx = all_pts.min(axis=0), all_pts.max(axis=0)
    center = (mn + mx) / 2.0
    span = max(mx - mn) * 0.56

    for idx, (el, az, vtitle, is_exp) in enumerate(views):
        ax = fig.add_subplot(2, 2, idx + 1, projection="3d", facecolor="#131c2e")
        for name, geom in scene.geometry.items():
            m = geom.copy()
            if is_exp:
                m.apply_translation([0.0, 0.0, explode_z.get(name, 0.0)])
            faces = m.faces
            if len(faces) > 2800:
                step = max(1, len(faces) // 2800)
                faces = faces[::step]
            tris = m.vertices[faces]
            # Distinct intentional palette by part role
            lname = name.lower()
            if "box" in lname:
                rgb = (0.28, 0.31, 0.36)
                alpha = 0.88
            elif "gasket" in lname:
                rgb = (0.08, 0.09, 0.11)
                alpha = 0.96
            elif "tube" in lname:
                rgb = (0.55, 0.82, 0.94)
                alpha = 0.35
            elif "legs" in lname:
                rgb = (0.90, 0.55, 0.18)
                alpha = 0.92
            elif "prox" in lname or "hub" in lname or "panel" in lname or "eye" in lname:
                rgb = (0.18, 0.45, 0.82)
                alpha = 0.92
            elif "tray" in lname:
                rgb = (0.68, 0.72, 0.78)
                alpha = 0.85
            elif "sleeve" in lname or "wind_bar_top" in lname:
                rgb = (0.94, 0.95, 0.97)
                alpha = 0.78
            else:
                rgb = (0.92, 0.94, 0.97)
                alpha = 0.93
            poly = Poly3DCollection(tris, facecolor=rgb, alpha=alpha, edgecolor="#475569", linewidth=0.06)
            ax.add_collection3d(poly)

        z_extra = 45.0 if is_exp else 0.0
        ax.set_xlim(center[0] - span, center[0] + span)
        ax.set_ylim(center[1] - span, center[1] + span)
        ax.set_zlim(center[2] - span * 0.85, center[2] + span * 0.95 + z_extra)
        ax.view_init(elev=el, azim=az)
        ax.set_title(vtitle, color="#f1f5f9", fontsize=11, fontweight="bold", pad=8)
        ax.set_xlabel("X (mm)", color="#94a3b8", fontsize=8)
        ax.set_ylabel("Y (mm)", color="#94a3b8", fontsize=8)
        ax.set_zlabel("Z (mm)", color="#94a3b8", fontsize=8)
        ax.tick_params(colors="#94a3b8", labelsize=7)
        ax.xaxis.pane.fill = False
        ax.yaxis.pane.fill = False
        ax.zaxis.pane.fill = False

    fig.suptitle(title, color="#ffffff", fontsize=14, fontweight="bold", y=0.98)
    plt.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=160, facecolor="#0f172a")
    plt.close(fig)
    print(f"  [IMG] {os.path.basename(out_path)}")


# ---------------------------------------------------------------------------
# 4. 3-Panel Proximity Sensing Detail Diagram
# ---------------------------------------------------------------------------
def draw_proximity_detail() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(17, 6.2), dpi=170, facecolor="#ffffff")

    # Panel A: Bundok 4-Track Staggered Gray-Code Vane Pod
    ax = axes[0]
    ax.set_aspect("equal")
    ax.set_xlim(-46, 46)
    ax.set_ylim(-48, 48)
    ax.axis("off")
    ax.add_patch(mpatches.Circle((0, 0), 41.0, facecolor="#f1f5f9", edgecolor="#334155", lw=2.0))
    ax.add_patch(mpatches.Circle((0, 0), 35.0, facecolor="#e2e8f0", edgecolor="#64748b", lw=1.0, ls="--"))
    tracks = [("D3 (0°)", 0, 13, "#dc2626"), ("D2 (90°)", 90, 19, "#2563eb"),
              ("D1 (180°)", 180, 25, "#059669"), ("D0 (270°)", 270, 31, "#9333ea")]
    for lbl, ang, r, col in tracks:
        ax.add_patch(mpatches.Circle((0, 0), r, fill=False, edgecolor=col, lw=1.4, ls=":"))
        sx = r * math.sin(math.radians(ang))
        sy = r * math.cos(math.radians(ang))
        w, h = (14.4, 8.4) if ang in (0, 180) else (8.4, 14.4)
        ax.add_patch(mpatches.Rectangle((sx - w / 2, sy - h / 2), w, h, facecolor=col, edgecolor="#0f172a", lw=1.2, alpha=0.85, zorder=4))
        ax.text(sx, sy, lbl.split()[0], color="#ffffff", fontsize=8, fontweight="bold", ha="center", va="center", zorder=5)
    ax.add_patch(mpatches.Circle((0, 0), 4.5, facecolor="#475569", edgecolor="#0f172a", lw=1.2, zorder=5))
    ax.text(0, 44.0, "A. Bundok Vane Pod (Ø82 mm)\n4× Staggered TCRT5000 (0°/90°/180°/270°)",
            fontsize=9.5, fontweight="bold", ha="center", va="center", color="#0f172a")
    ax.text(0, -44.5, "3.0 mm Optical Gap · Zero Adjacent Collisions\n16 Sectors @ 22.5° · Hamming Dist = 1",
            fontsize=8.2, ha="center", va="center", color="#334155")

    # Panel B: Bundok Anemometer 8-Stripe Speed Pod
    ax = axes[1]
    ax.set_aspect("equal")
    ax.set_xlim(-38, 38)
    ax.set_ylim(-40, 40)
    ax.axis("off")
    ax.add_patch(mpatches.Circle((0, 0), 28.0, facecolor="#f1f5f9", edgecolor="#334155", lw=2.0))
    ax.add_patch(mpatches.Circle((0, 0), 23.0, facecolor="#111827", edgecolor="#0f172a", lw=1.0))
    for k in range(8):
        ax.add_patch(mpatches.Wedge((0, 0), 21.5, k * 45.0, k * 45.0 + 22.5, width=10.5, facecolor="#ffffff", edgecolor="none"))
    ax.add_patch(mpatches.Circle((0, 0), 10.5, facecolor="#cbd5e1", edgecolor="#334155", lw=1.0))
    ax.add_patch(mpatches.Circle((0, 0), 4.0, facecolor="#475569", edgecolor="#0f172a", lw=1.0))
    # Single vertical TCRT5000 at r=16 mm, 0 deg
    ax.add_patch(mpatches.Rectangle((-7.2, 16.0 - 4.2), 14.4, 8.4, facecolor="#0284c7", edgecolor="#0f172a", lw=1.5, alpha=0.9, zorder=5))
    ax.text(0, 16.0, "SPD", color="#ffffff", fontsize=8, fontweight="bold", ha="center", va="center", zorder=6)
    ax.text(0, 35.5, "B. Bundok Anemometer Pod (Ø56 mm)\n1× TCRT5000 @ r=16 mm, 8-Stripe Disc",
            fontsize=9.5, fontweight="bold", ha="center", va="center", color="#0f172a")
    ax.text(0, -35.0, "8 Pulses / Revolution (4× Reference Reed)\nv = a + b · (pulses / (8·Δt))",
            fontsize=8.2, ha="center", va="center", color="#334155")

    # Panel C: Kapatagan Dry Rear Dual-Proximity Tipping Bucket
    ax = axes[2]
    ax.set_xlim(-35, 35)
    ax.set_ylim(-5, 78)
    ax.axis("off")
    # Pivot & bucket cross-section (rear view)
    ax.add_patch(mpatches.Rectangle((-32, 0), 64, 5, facecolor="#cbd5e1", edgecolor="#475569", lw=1.0))
    ax.text(0, 2.5, "Collar Deck (Z = 82 mm)", fontsize=7.5, ha="center", va="center", color="#1e293b")
    # Dry cartridge outline behind bucket
    ax.add_patch(mpatches.FancyBboxPatch((-22, 14), 44, 54, boxstyle="round,pad=0.3",
                                         facecolor="#eff6ff", edgecolor="#2563eb", lw=1.6, ls="--", zorder=1))
    ax.text(0, 65.5, "Dry Rear Cartridge + Drip Hood", color="#1d4ed8", fontsize=8, fontweight="bold", ha="center")
    # Two TCRT5000 sensors at X=-8, +8
    ax.add_patch(mpatches.Rectangle((-15.2, 20), 14.4, 34, facecolor="#2563eb", edgecolor="#0f172a", lw=1.2, alpha=0.88, zorder=2))
    ax.add_patch(mpatches.Rectangle((+0.8, 20), 14.4, 34, facecolor="#059669", edgecolor="#0f172a", lw=1.2, alpha=0.88, zorder=2))
    ax.text(-8.0, 30, "PROX\nRAIN_L\n(GPIO4)", color="#ffffff", fontsize=7.5, fontweight="bold", ha="center", va="center", zorder=6)
    ax.text(+8.0, 30, "PROX\nRAIN_R\n(GPIO5)", color="#ffffff", fontsize=7.5, fontweight="bold", ha="center", va="center", zorder=6)
    # Show Flag at Left Rest (-6 deg -> X=-6.8) and Right Rest (+6 deg -> X=+6.8)
    ax.add_patch(mpatches.Polygon([(-1, 5), (-12.3, 56), (-1.3, 56)], closed=True, facecolor="#ffffff", edgecolor="#dc2626", lw=1.6, alpha=0.72, zorder=4))
    ax.add_patch(mpatches.Polygon([(1, 5), (+1.3, 56), (+12.3, 56)], closed=True, facecolor="#ffffff", edgecolor="#047857", lw=1.6, ls=":", alpha=0.65, zorder=4))
    ax.add_patch(mpatches.Circle((0, 5), 2.2, facecolor="#0f172a", zorder=5))
    ax.text(-23.5, 57, "Left (-6°)\n(1, 0)", color="#dc2626", fontsize=8, fontweight="bold", ha="center", va="center", zorder=6)
    ax.text(+23.5, 57, "Right (+6°)\n(0, 1)", color="#047857", fontsize=8, fontweight="bold", ha="center", va="center", zorder=6)
    ax.text(0, 74.5, "C. Kapatagan Dual-Proximity Tipping Bucket\nZero Reed · Zero Magnet · 3.3 mm Optical Gap",
            fontsize=9.5, fontweight="bold", ha="center", va="center", color="#0f172a")

    plt.tight_layout()
    fig.savefig("docs/images/proximity_sensing_detail.png", dpi=170, facecolor="#ffffff")
    plt.close(fig)
    print("  [IMG] proximity_sensing_detail.png")


# ---------------------------------------------------------------------------
# 5. Seamless 158x90x60 mm Junction Box Cutaway Integration
# ---------------------------------------------------------------------------
def draw_junction_box_cutaway() -> None:
    fig, ax = plt.subplots(figsize=(15, 7.5), dpi=170, facecolor="#ffffff")
    ax.set_facecolor("#ffffff")
    ax.set_xlim(-105, 105)
    ax.set_ylim(-12, 108)
    ax.set_aspect("equal")
    ax.axis("off")

    # Box outer walls (158 x 60 mm: X=-79..+79, Z=0..60)
    ax.add_patch(mpatches.Rectangle((-79, 0), 158, 60, facecolor="#e2e8f0", edgecolor="#1e293b", lw=2.2, zorder=1))
    ax.add_patch(mpatches.Rectangle((-75, 4), 150, 52, facecolor="#f8fafc", edgecolor="#94a3b8", lw=1.0, zorder=2))
    # Lid line at Z=45
    ax.plot([-79, 79], [45, 45], color="#475569", lw=1.8, ls="--", zorder=3)
    ax.text(0, 47.0, "Junction Box Lid / Body Seam (Z = 45.0 mm)", color="#475569", fontsize=8.2, fontweight="bold", ha="center")

    # Internal Tray (144 x 12 mm: X=-72..+72, Z=4..16)
    ax.add_patch(mpatches.Rectangle((-72, 4), 144, 6, facecolor="#94a3b8", edgecolor="#334155", lw=1.2, zorder=3))
    ax.text(0, 6.8, "3D-Printed Internal Electronics Tray (144 × 76 mm, Z=4..16)", color="#ffffff", fontsize=8, fontweight="bold", ha="center", va="center", zorder=4)

    # 98x68 mm 4-Layer PCB (X=-67..+31, Z=14..22)
    ax.add_patch(mpatches.Rectangle((-67, 14), 98, 6, facecolor="#14532d", edgecolor="#052e16", lw=1.4, zorder=4))
    ax.text(-18, 17, "Tailored 4-Layer Mainboard PCB (98 × 68 mm) + ESP32-S3-MINI-1", color="#dcfce7", fontsize=8.2, fontweight="bold", ha="center", va="center", zorder=5)
    # USB-C port on left edge
    ax.add_patch(mpatches.Rectangle((-79, 14.5), 12, 5, facecolor="#cbd5e1", edgecolor="#0f172a", lw=1.2, zorder=5))
    ax.text(-84, 17, "USB-C\nGland", color="#0f172a", fontsize=8, fontweight="bold", ha="right", va="center")

    # 18650 Battery & Module Bay on right inside box (X=+35..+71, Z=12..34)
    ax.add_patch(mpatches.FancyBboxPatch((36, 13), 34, 19, boxstyle="round,pad=0.3", facecolor="#2563eb", edgecolor="#1e3a8a", lw=1.4, zorder=4))
    ax.text(53, 22.5, "Protected 18650\n3000 mAh Cell\n& Side Module Bay", color="#ffffff", fontsize=8, fontweight="bold", ha="center", va="center", zorder=5)

    # Corner Screw Bosses & Flush Snap-in Plugs at X=±73
    for sx in (-73, 73):
        ax.add_patch(mpatches.Rectangle((sx - 4.5, 45), 9.0, 15.0, facecolor="#cbd5e1", edgecolor="#475569", lw=1.0, zorder=3))
        ax.add_patch(mpatches.Rectangle((sx - 4.5, 62), 9.0, 14.0, facecolor="#e2e8f0", edgecolor="#64748b", lw=1.0, ls=":", zorder=4))
        ax.add_patch(mpatches.Rectangle((sx - 4.7, 74.5), 9.4, 2.5, facecolor="#38bdf8", edgecolor="#0284c7", lw=1.2, zorder=6))

    # Black TPU Shadow-Gap Gasket (Z=60..62, X=-80.7..+80.7)
    ax.add_patch(mpatches.Rectangle((-80.7, 60), 161.4, 2.2, facecolor="#111827", edgecolor="#000000", lw=1.2, zorder=5))
    ax.text(85, 61.1, "2.0 mm Exposed Black TPU\nWeather-Seal Seam (Z=60..62)", color="#111827", fontsize=8.5, fontweight="bold", ha="left", va="center")

    # Seamless 3D Wrap Collar Skirt (Z=50..60) + Deck (Z=62..78)
    collar_pts = [
        (-82.0, 50), (-79.2, 50), (-79.2, 60.2), (-80.7, 60.2), (-80.7, 62.2),
        (-82.0, 62.2), (-82.0, 78), (82.0, 78), (82.0, 62.2), (80.7, 62.2),
        (80.7, 60.2), (79.2, 60.2), (79.2, 50), (82.0, 50), (82.0, 78), (-82.0, 78)
    ]
    ax.add_patch(mpatches.Rectangle((-82.0, 50), 2.8, 12, facecolor="#f1f5f9", edgecolor="#0f172a", lw=1.5, zorder=4))
    ax.add_patch(mpatches.Rectangle((79.2, 50), 2.8, 12, facecolor="#f1f5f9", edgecolor="#0f172a", lw=1.5, zorder=4))
    ax.add_patch(mpatches.Rectangle((-82.0, 62.2), 164.0, 15.8, facecolor="#f8fafc", edgecolor="#0f172a", lw=1.8, zorder=3))
    ax.text(0, 70.0, "Seamless White PETG/ASA Collar (0.4 mm Slip Fit · 10 mm Stepped Skirt · Zero Exposed Screws)",
            color="#0f172a", fontsize=9.0, fontweight="bold", ha="center", va="center", zorder=5)

    # External BMP280 Louvered Climate Bay on Left (-82..-101)
    ax.add_patch(mpatches.Rectangle((-100, 56), 18, 22, facecolor="#fef3c7", edgecolor="#d97706", lw=1.5, zorder=4))
    ax.text(-91, 67, "Louvered\nBMP280\nBay", color="#92400e", fontsize=8.2, fontweight="bold", ha="center", va="center", zorder=5)

    # Dimension Annotations
    ax.annotate("", xy=(79, -5), xytext=(-79, -5), arrowprops=dict(arrowstyle="<->", color="#dc2626", lw=1.8))
    ax.text(0, -8.5, "Existing Waterproof Junction Box: 158.0 × 90.0 × 60.0 mm (R = 6.0 mm)", color="#dc2626", fontsize=9.5, fontweight="bold", ha="center")
    ax.annotate("", xy=(94, 60), xytext=(94, 0), arrowprops=dict(arrowstyle="<->", color="#2563eb", lw=1.6))
    ax.text(96, 30, "60 mm\nBox H", color="#2563eb", fontsize=8.5, fontweight="bold", ha="left", va="center")
    ax.text(73, 83, "Flush Corner\nScrew Plugs (×4)", color="#0284c7", fontsize=8.2, fontweight="bold", ha="center")

    ax.set_title("Seamless 158 × 90 × 60 mm Junction Box Integration Cutaway (Shared by Both Nodes)",
                 fontsize=13.5, fontweight="bold", color="#0f172a", pad=10)
    plt.tight_layout()
    fig.savefig("docs/images/junction_box_integration.png", dpi=170, facecolor="#ffffff")
    plt.close(fig)
    print("  [IMG] junction_box_integration.png")


def main() -> None:
    print("=== Generating Version 3 Diagrams & 3D Assembly Renders ===")
    draw_system_architecture()
    render_3mf_views(
        "cad/bundok_3d/bundok_complete_assembly.3mf",
        "docs/images/bundok_3d_assembly.png",
        "Bundok Node — Remodeled Proximity-Only Wind Station + Climate Collar on 158×90×60 Box",
        {
            "junction_box_ref": 0.0,
            "internal_tray": 15.0,
            "tpu_gasket": 28.0,
            "climate_collar": 45.0,
            "kuryente_panel": 0.0,
            "wind_bar_bottom": 85.0,
            "wind_bar_top": 115.0,
            "vane_hub": 100.0,
            "anemo_hub": 100.0,
            "existing_vane": 130.0,
            "existing_anemo_hub": 130.0,
            "existing_cup_0": 130.0,
            "existing_cup_1": 130.0,
            "existing_cup_2": 130.0,
        },
    )
    render_3mf_views(
        "cad/kapatagan_3d/kapatagan_complete_assembly.3mf",
        "docs/images/kapatagan_3d_assembly.png",
        "Kapatagan Node — Remodeled Proximity Tipping Bucket + River & Eye Dock on 158×90×60 Box",
        {
            "junction_box_ref": 0.0,
            "internal_tray": 15.0,
            "tpu_gasket": 28.0,
            "drain_collar": 45.0,
            "existing_legs": 70.0,
            "bucket_prox": 88.0,
            "prox_cartridge": 72.0,
            "sleeve_window": 110.0,
            "existing_funnel": 145.0,
            "river_eye_dock": -15.0,
            "river_tube_ref": 20.0,
            "ilog_cap": 65.0,
            "eye_pod": 25.0,
        },
    )
    draw_proximity_detail()
    draw_junction_box_cutaway()
    print("[OK] All 5 docs/images/*.png generated successfully.")


if __name__ == "__main__":
    main()
