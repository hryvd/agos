#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Parametric 3D CAD Remodeling & Optical Disc Generator
===============================================================================
Halo-Free Design | Seamless to Existing 158 x 90 x 60 mm Waterproof Junction Box
100% IR Proximity Sensing (7x Unified TCRT5000 / HW-201 Modules) | Dual BMP280

Outputs:
  cad/shared_3d/
    - junction_box_158x90x60_ref.stl   (reference envelope - DO NOT PRINT)
    - internal_electronics_tray.stl    (drop-in PCB + 18650 + sensor module sled)
    - junction_box_lid_gasket_tpu.stl  (2.0 mm exposed black TPU weather-seal seam)
    - corner_screw_plugs_x4.stl        (4x flush snap-in corner screw plugs)
  cad/kapatagan_3d/
    - kapatagan_junction_drain_collar.stl   (158x90 wrap collar + dual drain + BMP280 bay)
    - kapatagan_tipping_bucket_prox.stl     (real tipping_bucket + balanced dual-wing optical flag)
    - kapatagan_prox_sensor_cartridge.stl   (dry rear dual TCRT5000 housing w/ splash hood)
    - kapatagan_enclosure_sleeve_window.stl (real sleeve extended 20mm + chamfered view window)
    - kapatagan_funnel_debris_screen.stl    (drop-in throat screen for 140x72.8 mm funnel)
    - kapatagan_river_eye_dock.stl          (seamless side base + Ilog catch tray + Eye boom)
    - kapatagan_ilog_ultrasonic_cap.stl     (JSN-SR04T cap for Ø75 mm clear river tube)
    - kapatagan_eye_cam_pod.stl             (hooded ESP32-CAM pod aimed at river scale)
    - kapatagan_nameplate.stl               (flush front bezel badge)
    - kapatagan_complete_assembly.3mf       (full multi-body color assembly)
  cad/bundok_3d/
    - bundok_junction_climate_collar.stl    (158x90 wrap collar + BMP280/DHT22 louvers + BH1750 + isolated MQ135)
    - bundok_kuryente_side_panel.stl        (right-side low-voltage 12V AC barrel/pot/switch bezel)
    - bundok_wind_bar_bottom.stl            (remodeled Ø82 vane + Ø56 anemo IR proximity pods)
    - bundok_wind_bar_top.stl               (light-tight labyrinth top cover + 3x8x4 bearing bosses)
    - bundok_vane_gray_disc_hub.stl         (vane shaft carrier + sunlight labyrinth skirt)
    - bundok_gray_code_disc_2color.stl      (physical 2-level embossed 4-track Gray-code disc)
    - bundok_anemo_speed_disc_hub.stl       (anemometer shaft carrier + 8-stripe speed disc)
    - bundok_pod_service_caps.stl           (bottom trimmer-access service caps)
    - bundok_nameplate.stl                  (flush front bezel badge w/ North arrow)
    - bundok_complete_assembly.3mf          (full multi-body color assembly)
  cad/optical_templates/
    - gray_code_disc_1to1.svg / .png        (300 DPI exact 1:1 printable 4-track Gray disc)
    - anemo_8stripe_disc_1to1.svg / .png    (300 DPI exact 1:1 printable 8-stripe disc)
"""

from __future__ import annotations

import math
import os
from typing import Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import shapely.geometry as sg
import shapely.ops as so
import trimesh

# ---------------------------------------------------------------------------
# Parametric Hardware Constants (mm) — Single Source of Truth
# ---------------------------------------------------------------------------
BOX_L = 158.0
BOX_W = 90.0
BOX_H = 60.0
BOX_R = 6.0
BOX_FIT = 0.4        # Slip clearance per overall dimension (+0.2 mm/side)
SCREW_DX = 146.0     # Corner lid screws at (±73.0, ±39.0)
SCREW_DY = 78.0

SKIRT_WALL = 2.8
SKIRT_DROP = 10.0    # Wraps 10 mm down onto junction box lid (Z=50..60)
GASKET_H = 2.0       # Exposed 2.0 mm black TPU architectural seam (Z=60..62)

# Unified TCRT5000 / HW-201 / FC-51 Proximity Module
PROX_L = 32.0
PROX_W = 14.0
PROX_T = 8.0
PROX_CLR = 0.4       # 32.4 x 14.4 x 8.4 mm pocket
OPTICAL_GAP = 3.0    # Optimal IR reflection distance

# Mainboard PCB (98 x 68 mm, holes at ±44, ±29 from PCB center)
PCB_L = 98.0
PCB_W = 68.0
PCB_HOLE_DX = 88.0
PCB_HOLE_DY = 58.0

# Existing Tipping Bucket Shift into Global Junction Frame (XY centered at 0,0)
TB_SHIFT_Y = -12.5   # Original center is (0, 12.5)
TB_SHIFT_Z = 112.0   # Original legs bottom Z=-30 -> Z_global=82.0 mm (collar deck)

# Bundok Wind Bar Constants (preserving 200.0 mm center-to-center axis span)
VANE_X = 0.0
MAST_X = 110.0
ANEMO_X = 200.0
VANE_TRACKS = [
    # (bit_name, sensor_angle_deg_cw, r_center, r_in, r_out)
    ("D3", 0.0,   13.0, 10.0, 16.0),
    ("D2", 90.0,  19.0, 16.0, 22.0),
    ("D1", 180.0, 25.0, 22.0, 28.0),
    ("D0", 270.0, 31.0, 28.0, 34.0),
]
COMPASS_16 = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]

# River Tube & Eye Cam
TUBE_OD = 75.0
TUBE_SOCKET_ID = 75.6


# ---------------------------------------------------------------------------
# Clean Shapely + Trimesh / Manifold Geometry Helpers
# ---------------------------------------------------------------------------
def rrect(cx: float, cy: float, length: float, width: float, radius: float, segs: int = 16) -> sg.Polygon:
    hw, hh = length / 2.0, width / 2.0
    r = min(radius, hw - 0.05, hh - 0.05)
    box = sg.box(cx - hw, cy - hh, cx + hw, cy + hh)
    if r <= 0.05:
        return box
    return box.buffer(-r, quad_segs=segs).buffer(r, quad_segs=segs)


def extrude_poly(poly, height: float, z0: float = 0.0) -> trimesh.Trimesh:
    if poly.is_empty:
        raise ValueError("Empty polygon passed to extrude_poly")
    if isinstance(poly, sg.MultiPolygon):
        parts = [extrude_poly(g, height, z0) for g in poly.geoms if g.area > 1e-4]
        return bool_union(parts)
    m = trimesh.creation.extrude_polygon(poly, height=height)
    if z0 != 0.0:
        m.apply_translation([0.0, 0.0, z0])
    if not m.is_watertight:
        trimesh.repair.fix_normals(m)
    return m


def bool_union(meshes: List[trimesh.Trimesh]) -> trimesh.Trimesh:
    valid = [m for m in meshes if m is not None and len(m.faces) > 0]
    if len(valid) == 1:
        return valid[0].copy()
    res = trimesh.boolean.union(valid, engine="manifold")
    if not res.is_watertight:
        trimesh.repair.fix_normals(res)
        trimesh.repair.fill_holes(res)
    return res


def bool_diff(a: trimesh.Trimesh, cutters: List[trimesh.Trimesh]) -> trimesh.Trimesh:
    valid = [c for c in cutters if c is not None and len(c.faces) > 0]
    if not valid:
        return a.copy()
    cut_all = valid[0] if len(valid) == 1 else trimesh.boolean.union(valid, engine="manifold")
    res = trimesh.boolean.difference([a, cut_all], engine="manifold")
    if not res.is_watertight:
        trimesh.repair.fix_normals(res)
        trimesh.repair.fill_holes(res)
    return res


def save_stl(mesh: trimesh.Trimesh, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not mesh.is_watertight:
        trimesh.repair.fix_normals(mesh)
    assert mesh.is_watertight, f"Mesh NOT watertight: {path}"
    assert mesh.volume > 0.0, f"Mesh non-positive volume: {path}"
    mesh.export(path)
    b = mesh.bounds
    e = mesh.extents
    print(f"  [STL] {os.path.basename(path):38s} | {e[0]:6.1f} x {e[1]:6.1f} x {e[2]:6.1f} mm | faces={len(mesh.faces):6d} | wt={mesh.is_watertight}")


def colorize(mesh: trimesh.Trimesh, rgba: Tuple[int, int, int, int]) -> trimesh.Trimesh:
    m = mesh.copy()
    m.visual.face_colors = np.tile(np.array(rgba, dtype=np.uint8), (len(m.faces), 1))
    return m


# ---------------------------------------------------------------------------
# 1. Shared Junction-Box Components (cad/shared_3d/)
# ---------------------------------------------------------------------------
def build_shared_parts() -> Dict[str, trimesh.Trimesh]:
    print("=== Building Shared 158x90x60 mm Junction Box Parts ===")
    parts: Dict[str, trimesh.Trimesh] = {}

    # A. Reference 158x90x60 mm Junction Box (DO NOT PRINT)
    base_box = extrude_poly(rrect(0, 0, BOX_L, BOX_W, BOX_R), 45.0, 0.0)
    lid_box = extrude_poly(rrect(0, 0, BOX_L, BOX_W, BOX_R), 15.2, 44.8)
    # Recessed seam groove at Z=44..45.5 to visually distinguish lid
    seam_cut = extrude_poly(rrect(0, 0, BOX_L + 2, BOX_W + 2, BOX_R).difference(rrect(0, 0, BOX_L - 1.2, BOX_W - 1.2, BOX_R - 0.6)), 1.2, 44.4)
    screw_cuts = []
    for sx in (-SCREW_DX / 2.0, SCREW_DX / 2.0):
        for sy in (-SCREW_DY / 2.0, SCREW_DY / 2.0):
            screw_cuts.append(extrude_poly(sg.Point(sx, sy).buffer(4.5, resolution=20), 6.0, 54.5))
    jbox_ref = bool_diff(bool_union([base_box, lid_box]), [seam_cut] + screw_cuts)
    parts["junction_box_158x90x60_ref"] = jbox_ref
    save_stl(jbox_ref, "cad/shared_3d/junction_box_158x90x60_ref.stl")

    # B. Internal Electronics Tray (144 x 76 mm, sits inside box at Z=4..16)
    tray_base_poly = rrect(0, 0, 144.0, 76.0, 4.5)
    # Corner relief cutouts for box internal corner screw columns (R=8.5 at ±73, ±39)
    for sx in (-SCREW_DX / 2.0, SCREW_DX / 2.0):
        for sy in (-SCREW_DY / 2.0, SCREW_DY / 2.0):
            tray_base_poly = tray_base_poly.difference(sg.Point(sx, sy).buffer(8.5, resolution=20))
    tray_floor = extrude_poly(tray_base_poly, 3.0, 4.0)
    # Peripheral rim ribs + left USB cutout
    rim_poly = tray_base_poly.difference(rrect(0, 0, 139.0, 71.0, 3.0))
    tray_rim = extrude_poly(rim_poly, 7.0, 6.8)
    usb_notch = extrude_poly(sg.box(-76.0, -9.0, -64.0, 9.0), 10.0, 6.0)
    # 4x PCB M3 standoffs matching 98x68 mm PCB shifted at X_center=-18.0, Y_center=0.0
    pcb_cx, pcb_cy = -18.0, 0.0
    standoffs = []
    hole_cuts = [usb_notch]
    for dx in (-PCB_HOLE_DX / 2.0, PCB_HOLE_DX / 2.0):
        for dy in (-PCB_HOLE_DY / 2.0, PCB_HOLE_DY / 2.0):
            hx, hy = pcb_cx + dx, pcb_cy + dy
            standoffs.append(extrude_poly(sg.Point(hx, hy).buffer(3.5, resolution=20), 6.0, 6.8))
            hole_cuts.append(extrude_poly(sg.Point(hx, hy).buffer(1.4, resolution=16), 9.0, 4.5))
    # 18650 Battery Cradle walls on right-rear (X=+36..+66, Y=+6..+30)
    bat_wall_1 = extrude_poly(sg.box(36.0, 5.0, 68.0, 7.5), 14.0, 6.8)
    bat_wall_2 = extrude_poly(sg.box(36.0, 29.0, 68.0, 31.5), 14.0, 6.8)
    # Module divider lip on right-front (X=+36..+68, Y=-30..+4)
    mod_wall = extrude_poly(sg.box(35.0, -30.0, 37.5, 4.0), 10.0, 6.8)
    # Cable zip-tie slots in floor
    for ty in (-20.0, 0.0, 20.0):
        hole_cuts.append(extrude_poly(sg.box(30.0, ty - 2.0, 33.5, ty + 2.0), 6.0, 3.5))
    tray = bool_diff(bool_union([tray_floor, tray_rim, bat_wall_1, bat_wall_2, mod_wall] + standoffs), hole_cuts)
    parts["internal_electronics_tray"] = tray
    save_stl(tray, "cad/shared_3d/internal_electronics_tray.stl")

    # C. 2.0 mm Exposed Black TPU Weather-Seal Seam Gasket (Z=60..62)
    gasket_poly = rrect(0, 0, BOX_L + 3.4, BOX_W + 3.4, BOX_R + 1.7).difference(
        rrect(0, 0, BOX_L - 4.0, BOX_W - 4.0, BOX_R - 2.0)
    )
    # Screw pass-through holes in gasket
    for sx in (-SCREW_DX / 2.0, SCREW_DX / 2.0):
        for sy in (-SCREW_DY / 2.0, SCREW_DY / 2.0):
            gasket_poly = gasket_poly.difference(sg.Point(sx, sy).buffer(4.8, resolution=20))
    gasket = extrude_poly(gasket_poly, GASKET_H, BOX_H)
    parts["junction_box_lid_gasket_tpu"] = gasket
    save_stl(gasket, "cad/shared_3d/junction_box_lid_gasket_tpu.stl")

    # D. 4x Flush Snap-In Corner Screw Cover Plugs (on a 36 x 36 mm plate)
    plugs = []
    for ix, px in enumerate((-9.0, 9.0)):
        for iy, py in enumerate((-9.0, 9.0)):
            cap = extrude_poly(sg.Point(px, py).buffer(4.7, resolution=24), 2.0, 0.0)
            stem = extrude_poly(sg.Point(px, py).buffer(3.3, resolution=24), 5.0, 1.8)
            slot = extrude_poly(sg.box(px - 4.0, py - 0.5, px + 4.0, py + 0.5), 4.0, 3.2)
            plugs.append(bool_diff(bool_union([cap, stem]), [slot]))
    plugs_plate = bool_union(plugs)
    parts["corner_screw_plugs_x4"] = plugs_plate
    save_stl(plugs_plate, "cad/shared_3d/corner_screw_plugs_x4.stl")

    return parts


def build_shared_collar_base(extra_top_z: float = 16.0) -> Tuple[trimesh.Trimesh, List[trimesh.Trimesh]]:
    """
    Creates the shared 158x90 mm wrap-around collar base:
      - 10 mm stepped overlap skirt (Z=50..60) with 0.4 mm slip fit over box
      - 2 mm TPU shadow-gap seat (Z=60..62)
      - Solid structural upper flange (Z=62..62+extra_top_z)
      - 4 corner screw access bores at (±73, ±39)
    Returns (collar_shell, corner_cuts).
    """
    outer_l = BOX_L + BOX_FIT + 2.0 * SKIRT_WALL
    outer_w = BOX_W + BOX_FIT + 2.0 * SKIRT_WALL
    outer_r = BOX_R + SKIRT_WALL + 0.2
    inner_l = BOX_L + BOX_FIT
    inner_w = BOX_W + BOX_FIT
    inner_r = BOX_R + 0.2

    skirt_poly = rrect(0, 0, outer_l, outer_w, outer_r).difference(rrect(0, 0, inner_l, inner_w, inner_r))
    skirt = extrude_poly(skirt_poly, SKIRT_DROP + 0.5, BOX_H - SKIRT_DROP)

    # Gasket recess step (Z=60..62) + solid flange (Z=62..62+extra_top_z)
    # Recessed slightly by 1.2 mm on Z=60..62 so the black TPU gasket stands out cleanly!
    neck_poly = rrect(0, 0, BOX_L - 2.0, BOX_W - 2.0, BOX_R - 1.0).difference(rrect(0, 0, 128.0, 62.0, 5.0))
    neck = extrude_poly(neck_poly, GASKET_H + 0.6, BOX_H - 0.2)

    deck_poly = rrect(0, 0, outer_l, outer_w, outer_r)
    deck = extrude_poly(deck_poly, extra_top_z, BOX_H + GASKET_H)

    corner_cuts = []
    for sx in (-SCREW_DX / 2.0, SCREW_DX / 2.0):
        for sy in (-SCREW_DY / 2.0, SCREW_DY / 2.0):
            # Access bore for corner lid screws + snap-in plug
            corner_cuts.append(extrude_poly(sg.Point(sx, sy).buffer(4.9, resolution=24), extra_top_z + 10.0, BOX_H - 1.0))

    return bool_union([skirt, neck, deck]), corner_cuts


def build_bmp280_louver_pod(cx: float, cy: float, z0: float, side: str = "left") -> Tuple[trimesh.Trimesh, trimesh.Trimesh]:
    """
    Creates an external sun-shaded louvered BMP280 micro-climate bay + wire passage
    that merges seamlessly with the collar wall. Returns (pod_solid, internal_cutout).
    """
    sign = -1.0 if side == "left" else 1.0
    # Outer enclosure shell extending from junction collar outward by 18 mm
    w_x, w_y, h_z = 22.0, 34.0, 24.0
    pod_outer = extrude_poly(rrect(cx, cy, w_x, w_y, 5.0), h_z, z0)
    # Inner cavity (BMP280 PCB is 15 x 12 x 4 mm)
    cav = extrude_poly(rrect(cx + sign * 1.0, cy, 16.0, 24.0, 3.0), 17.0, z0 + 3.0)
    # Wire pass-through tunnel straight into collar/box interior
    wire_port = extrude_poly(sg.box(min(cx, cx - sign * 16.0), cy - 5.0, max(cx, cx - sign * 16.0), cy + 5.0), 9.0, z0 + 5.0)
    # 3 Horizontal anti-rain air louver slots on the outer/front faces (avoiding bottom drip)
    louver_cuts = [cav, wire_port]
    for kz in (z0 + 6.0, z0 + 11.5, z0 + 17.0):
        slot = extrude_poly(sg.box(cx - w_x / 2.0 - 1.0, cy - 11.0, cx + w_x / 2.0 + 1.0, cy + 11.0), 2.4, kz)
        louver_cuts.append(slot)
    # Bottom condensation weep slot
    weep = extrude_poly(sg.Point(cx + sign * 4.0, cy).buffer(2.5, resolution=16), 5.0, z0 - 0.5)
    louver_cuts.append(weep)
    return pod_outer, bool_union(louver_cuts)


# ---------------------------------------------------------------------------
# 2. Kapatagan Remodeled 3D Parts (cad/kapatagan_3d/)
# ---------------------------------------------------------------------------
def build_kapatagan_parts(shared: Dict[str, trimesh.Trimesh]) -> Dict[str, trimesh.Trimesh]:
    print("=== Building Kapatagan Remodeled Proximity-Only Parts ===")
    parts: Dict[str, trimesh.Trimesh] = {}

    # Load existing Tipping Bucket STL/3MF assets (READ-ONLY)
    tb_scene = trimesh.load(r"TIPPING BUCKET\Tipping bucket rain meter 100mm v2.3mf")
    orig_bucket = tb_scene.geometry["tipping_bucket"].copy()
    orig_legs = tb_scene.geometry["tipping_bucket_legs"].copy()
    orig_funnel = trimesh.load(r"TIPPING BUCKET\tipping bucket_funnel.stl")
    orig_sides = trimesh.load(r"TIPPING BUCKET\tipping_bucket_enclosure_sides.stl")

    # Compute exact catch area from funnel STL top rim (z=115.0 inner polygon)
    outer_fnl = rrect(0, 0, 140.0, 72.8, 23.0, 32)
    inner_fnl = rrect(0, 0, 134.0, 66.8, 20.0, 32)
    # Exact top knife-edge inner catch opening measured from funnel STL at z=115.95:
    # Outer 140.0 x 72.8 mm (R=23.0), Top inner catch opening 128.8 x 66.6 mm (R=20.5)
    inner_measured = rrect(0, 0, 128.8, 66.6, 20.5, 32)
    parts["funnel_catch_area_cm2"] = inner_measured.area / 100.0
    print(f"  [INFO] Real Funnel Catch Area (128.8x66.6mm rim): {inner_measured.area:.1f} mm^2 ({inner_measured.area/100.0:.2f} cm^2)")

    # A. Kapatagan Junction Drain Collar (wraps 158x90 box Z=50..60, TPU at 60..62, wet drain deck Z=62..84)
    collar_base, corner_cuts = build_shared_collar_base(extra_top_z=22.0)  # Z=62..84
    # Add integrated BMP280 Louvered Bay on Left Wall (X=-86, Y=0, Z=56..80)
    bmp_pod, bmp_cut = build_bmp280_louver_pod(-86.0, 0.0, 56.0, "left")

    # Twin baffled external drain spouts extending beyond the 90 mm box wall (Y=±50)
    spout_f = extrude_poly(sg.box(-14.0, 34.0, 14.0, 52.0), 10.0, 68.0)
    spout_r = extrude_poly(sg.box(-14.0, -52.0, 14.0, -34.0), 10.0, 68.0)

    # Dry rear conduit boss rising at X=-28, Y=-25 (inside rear dry sensor bay)
    conduit_boss = extrude_poly(sg.Point(-28.0, -24.0).buffer(6.5, resolution=20), 18.0, 70.0)

    # Subtract:
    # 1) Sleeve socket groove at Z=80..84.5 (matching 140x72.8 mm, wall 2 mm + 0.4 mm clearance)
    sleeve_groove = extrude_poly(
        rrect(0, 0, 140.6, 73.4, 23.3).difference(rrect(0, 0, 135.4, 68.2, 20.7)),
        5.0, 80.0
    )
    # 2) Wet drain basin pocket inside sleeve (X=[-62, 62], Y=[-12, +32], Z=73..84.5) leaving rear Y=-33..-15 DRY!
    wet_basin = extrude_poly(rrect(0, 8.0, 124.0, 42.0, 10.0), 12.0, 73.0)
    # Front/rear drain channels out through spouts (front wet channel Y=25..55, plus dry wire tunnel -28,-24)
    drain_ch_f = extrude_poly(sg.box(-8.0, 22.0, 8.0, 54.0), 7.0, 72.0)
    drain_ch_r = extrude_poly(sg.box(22.0, -54.0, 38.0, 15.0), 7.0, 72.0)  # Offset right to clear rear sensor bay!
    # 3) Socket cradle for tipping_bucket_legs base (100.4 x 33.4 mm at Z=81.5..85)
    legs_cradle = extrude_poly(sg.box(-50.4, -16.8, 50.4, 16.8), 4.0, 81.5)
    # 4) Dry cable conduit bore (Ø6.0 mm straight into box interior Z=55..90)
    conduit_bore = extrude_poly(sg.Point(-28.0, -24.0).buffer(3.2, resolution=16), 38.0, 52.0)
    # 5) Wire pass-through from junction box interior into center dry electronics access (kept sealed above Z=74)
    # 6) Internal box cavity hollow so collar drops onto box lid cleanly
    box_hollow = extrude_poly(rrect(0, 0, 128.0, 62.0, 5.0), 15.0, 55.0)

    collar_k = bool_diff(
        bool_union([collar_base, bmp_pod, spout_f, spout_r, conduit_boss]),
        corner_cuts + [bmp_cut, sleeve_groove, wet_basin, drain_ch_f, drain_ch_r, legs_cradle, conduit_bore, box_hollow],
    )
    parts["kapatagan_junction_drain_collar"] = collar_k
    save_stl(collar_k, "cad/kapatagan_3d/kapatagan_junction_drain_collar.stl")

    # B. Remodeled Proximity-Only Tipping Bucket (real tipping_bucket + balanced Dual-Wing Optical Flag)
    # Shift bucket into global aligned XY (Y - 12.5), keep local Z=0..55 or shift to global?
    # Export bucket at its print-ready local coordinates (XY centered at 0,0, Z_min=0)
    bkt_shifted = orig_bucket.copy().apply_translation([0.0, TB_SHIFT_Y, 0.0])
    # Add symmetrical balanced Dual-Wing Optical Target Blade on rear trigger arm:
    # At Z_local=53..68, Y_local=-13.2..-11.2, width X=[-5.5, +5.5] (swings ±6.8 mm at ±6° tip!)
    blade = extrude_poly(sg.box(-5.5, -13.2, 5.5, -11.2), 18.0, 50.5)
    gusset = extrude_poly(sg.box(-3.0, -12.8, 3.0, -11.4), 26.0, 26.0)
    bkt_prox = bool_union([bkt_shifted, blade, gusset])
    parts["kapatagan_tipping_bucket_prox"] = bkt_prox
    save_stl(bkt_prox, "cad/kapatagan_3d/kapatagan_tipping_bucket_prox.stl")

    # C. Dry Rear Dual-Proximity Sensor Cartridge (holds 2x TCRT5000 at X=-8.0 and X=+8.0)
    # Extends cleanly all the way down to Z_global=82.0 mm so stanchion & enclosed wire leg bolt
    # straight onto the dry rear collar shelf (zero floating parts!)
    cart_stanchion = extrude_poly(rrect(0.0, -24.8, 34.0, 16.4, 3.0), 60.0, 82.0)  # Z=82..142
    cart_wire_leg = extrude_poly(rrect(-22.0, -24.8, 22.0, 14.0, 3.0), 62.0, 82.0) # covers X=-28,-24 conduit!
    cart_body = extrude_poly(rrect(0.0, -24.8, 44.0, 16.4, 3.0), 46.0, 140.0)      # Z=140..186
    # Base mounting flange with 2x M3 ears seated flush on collar shelf Z=82..87
    cart_foot = extrude_poly(rrect(0.0, -24.8, 62.0, 16.4, 3.0), 5.0, 82.0)
    # Anti-splash overhanging angled drip hood projecting over emitter window (Y=-17.0..-14.6, Z=182..186)
    cart_hood = extrude_poly(rrect(0.0, -20.5, 44.0, 11.5, 2.5), 4.0, 182.0)

    # 2x Precision TCRT5000 / HW-201 pockets: 14.4 mm (X) x 8.4 mm (Y) x 32.4 mm (Z)
    # Centered at X=-8.0 and X=+8.0, Y=-21.0 (emitter face at Y=-16.6, open aperture through front wall!)
    pock_l = extrude_poly(sg.box(-8.0 - 7.2, -25.2, -8.0 + 7.2, -16.8), 32.6, 147.0)
    pock_r = extrude_poly(sg.box(+8.0 - 7.2, -25.2, +8.0 + 7.2, -16.8), 32.6, 147.0)
    # Optical apertures facing +Y toward blade at Z_global = 166..178 (Z_local 54..66)
    ap_l = extrude_poly(sg.box(-8.0 - 4.0, -18.0, -8.0 + 4.0, -15.0), 12.0, 165.0)
    ap_r = extrude_poly(sg.box(+8.0 - 4.0, -18.0, +8.0 + 4.0, -15.0), 12.0, 165.0)
    # Vertical internal dry wire channel running down through stanchion to X=-28, Y=-24 collar conduit!
    wire_slot_h = extrude_poly(sg.box(-30.0, -27.5, 12.0, -22.0), 14.0, 134.0)
    wire_slot_v = extrude_poly(sg.Point(-28.0, -24.0).buffer(3.2, resolution=16), 60.0, 81.5)
    m3_l = extrude_poly(sg.Point(-26.0, -24.8).buffer(1.7, resolution=16), 8.0, 81.0)
    m3_r = extrude_poly(sg.Point(+26.0, -24.8).buffer(1.7, resolution=16), 8.0, 81.0)

    cartridge = bool_diff(
        bool_union([cart_stanchion, cart_wire_leg, cart_body, cart_foot, cart_hood]),
        [pock_l, pock_r, ap_l, ap_r, wire_slot_h, wire_slot_v, m3_l, m3_r],
    )
    parts["kapatagan_prox_sensor_cartridge"] = cartridge
    save_stl(cartridge, "cad/kapatagan_3d/kapatagan_prox_sensor_cartridge.stl")

    # D. Extended Sleeve with Front Viewing Window (from real enclosure_sides.stl)
    sides_shifted = orig_sides.copy().apply_translation([0.0, TB_SHIFT_Y, TB_SHIFT_Z])
    # Extend downward 20 mm (Z=82..104) to seat into drain collar groove AND upward 21 mm (Z=202..225)
    # so the funnel's 135.5x68.3 plug lip (Z=222..225) and 140x72.8 shoulder (Z=225) seat 100% flush!
    ext_ring_poly = rrect(0, 0, 140.0, 72.8, 23.0).difference(rrect(0, 0, 136.0, 68.8, 21.0))
    ext_skirt = extrude_poly(ext_ring_poly, 22.0, 82.0)  # overlaps 2 mm into Z=102..104
    ext_top = extrude_poly(ext_ring_poly, 23.0, 202.0)   # Z=202..225.0 (flush seat for funnel!)
    sleeve_full = bool_union([sides_shifted, ext_skirt, ext_top])
    # Cut chamfered 76 x 44 mm front inspection window (Y=+30..+42, Z=122..166)
    win_cut = extrude_poly(rrect(0.0, 36.0, 76.0, 12.0, 5.0), 44.0, 122.0)
    sleeve_win = bool_diff(sleeve_full, [win_cut])
    parts["kapatagan_enclosure_sleeve_window"] = sleeve_win
    save_stl(sleeve_win, "cad/kapatagan_3d/kapatagan_enclosure_sleeve_window.stl")

    # E. Funnel Debris Screen (drops into 140x72.8 mm funnel throat)
    scr_ring = extrude_poly(sg.Point(0, 0).buffer(20.0, resolution=32).difference(sg.Point(0, 0).buffer(16.0, resolution=32)), 10.0, 0.0)
    scr_base = extrude_poly(sg.Point(0, 0).buffer(16.5, resolution=32), 2.0, 0.0)
    scr_holes = []
    for gx in range(-12, 13, 4):
        for gy in range(-12, 13, 4):
            if gx * gx + gy * gy < 13.5 ** 2:
                scr_holes.append(extrude_poly(sg.Point(gx, gy).buffer(1.1, resolution=12), 4.0, -1.0))
    debris_scr = bool_diff(bool_union([scr_ring, scr_base]), scr_holes)
    parts["kapatagan_funnel_debris_screen"] = debris_scr
    save_stl(debris_scr, "cad/kapatagan_3d/kapatagan_funnel_debris_screen.stl")

    # F. River & Eye Side Dock (snaps flush onto right bottom edge of 158x90x60 box, Z=0..16)
    # Junction box ends at X=+79.0. Dock spans X=+74..+190 for Ø75 tube at (136, 0) + boom to Eye at (136, -155)
    dock_clip = extrude_poly(rrect(68.0, 0.0, 28.0, 96.0, 6.0), 16.0, 0.0)
    box_base_cut = extrude_poly(rrect(0.0, 0.0, BOX_L + BOX_FIT, BOX_W + BOX_FIT, BOX_R + 0.2), 18.0, -1.0)
    river_pad = extrude_poly(sg.Point(136.0, 0.0).buffer(48.0, resolution=48), 14.0, 0.0)
    bridge = extrude_poly(sg.box(74.0, -28.0, 140.0, 28.0), 12.0, 0.0)
    # Eye camera boom arm extending forward to Y=-150
    cam_boom = extrude_poly(rrect(136.0, -82.0, 26.0, 145.0, 6.0), 12.0, 0.0)
    cam_pedestal = extrude_poly(sg.Point(136.0, -150.0).buffer(15.0, resolution=32), 38.0, 0.0)
    # Catch tray lip & Ø75.6 mm tube socket + drain tap notch
    tray_cavity = extrude_poly(sg.Point(136.0, 0.0).buffer(42.5, resolution=48), 8.0, 8.0)
    tube_socket_wall = extrude_poly(sg.Point(136.0, 0.0).buffer(41.0, resolution=48).difference(sg.Point(136.0, 0.0).buffer(TUBE_SOCKET_ID / 2.0, resolution=48)), 14.0, 6.0)
    tap_notch = extrude_poly(sg.box(128.0, 32.0, 144.0, 52.0), 14.0, 8.0)
    cam_post_hole = extrude_poly(sg.Point(136.0, -150.0).buffer(3.2, resolution=16), 20.0, 22.0)

    river_dock = bool_diff(
        bool_union([dock_clip, river_pad, bridge, cam_boom, cam_pedestal, tube_socket_wall]),
        [box_base_cut, tray_cavity, tap_notch, cam_post_hole],
    )
    parts["kapatagan_river_eye_dock"] = river_dock
    save_stl(river_dock, "cad/kapatagan_3d/kapatagan_river_eye_dock.stl")

    # G. Ilog Ultrasonic Cap (Ø75 mm clear tube top cap centering JSN-SR04T Ø22.2 mm transducer)
    cap_top = extrude_poly(sg.Point(0, 0).buffer(41.5, resolution=48), 5.0, 14.0)
    cap_skirt = extrude_poly(sg.Point(0, 0).buffer(41.5, resolution=48).difference(sg.Point(0, 0).buffer(38.1, resolution=48)), 14.5, 0.0)
    cap_boss = extrude_poly(sg.Point(0, 0).buffer(15.0, resolution=32), 14.0, 6.0)
    td_bore = extrude_poly(sg.Point(0, 0).buffer(11.2, resolution=32), 24.0, -1.0)
    cable_slot = extrude_poly(sg.box(-3.0, -43.0, 3.0, -10.0), 8.0, 13.0)
    ilog_cap = bool_diff(bool_union([cap_top, cap_skirt, cap_boss]), [td_bore, cable_slot])
    parts["kapatagan_ilog_ultrasonic_cap"] = ilog_cap
    save_stl(ilog_cap, "cad/kapatagan_3d/kapatagan_ilog_ultrasonic_cap.stl")

    # H. Eye ESP32-CAM Pod (compact hooded pod with Ø9 mm OV2640 lens cutout, NO flash window!)
    pod_box = extrude_poly(rrect(0, 0, 34.0, 22.0, 3.5), 48.0, 0.0)
    visor = extrude_poly(rrect(0, 9.5, 22.0, 10.0, 2.5), 22.0, 22.0)
    pod_cav = extrude_poly(rrect(0, -1.0, 28.0, 14.5, 2.0), 42.0, 3.0)
    lens_hole = extrude_poly(sg.Point(0, 8.0).buffer(4.6, resolution=24), 10.0, 28.0)  # vertical or front
    # Front-facing lens cutout (through +Y wall at Z=32)
    lens_front = trimesh.creation.cylinder(radius=4.8, height=18.0, sections=24)
    lens_front.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2.0, [1, 0, 0]))
    lens_front.apply_translation([0.0, 10.0, 32.0])
    mount_pin = extrude_poly(sg.Point(0, 0).buffer(3.0, resolution=16), 12.0, -10.0)
    eye_pod = bool_diff(bool_union([pod_box, visor, mount_pin]), [pod_cav, lens_front])
    parts["kapatagan_eye_cam_pod"] = eye_pod
    save_stl(eye_pod, "cad/kapatagan_3d/kapatagan_eye_cam_pod.stl")

    # I. Kapatagan Nameplate (flush front bezel badge)
    np_plate = extrude_poly(rrect(0, 0, 76.0, 18.0, 3.0), 2.8, 0.0)
    np_frame = extrude_poly(rrect(0, 0, 70.0, 12.0, 2.0).difference(rrect(0, 0, 66.0, 8.0, 1.5)), 1.0, 2.6)
    k_nameplate = bool_union([np_plate, np_frame])
    parts["kapatagan_nameplate"] = k_nameplate
    save_stl(k_nameplate, "cad/kapatagan_3d/kapatagan_nameplate.stl")

    # J. Complete Color-Coded Kapatagan Assembly (3MF)
    # Clear river tube visual ref (450 mm tall -> let's show 360 mm tall column)
    tube_ref = extrude_poly(sg.Point(136.0, 0.0).buffer(37.5, resolution=48).difference(sg.Point(136.0, 0.0).buffer(34.5, resolution=48)), 340.0, 10.0)
    asm_dict = {
        "junction_box_ref": colorize(shared["junction_box_158x90x60_ref"], [70, 75, 85, 255]),
        "internal_tray": colorize(shared["internal_electronics_tray"], [180, 185, 195, 255]),
        "tpu_gasket": colorize(shared["junction_box_lid_gasket_tpu"], [30, 30, 35, 255]),
        "drain_collar": colorize(collar_k, [242, 244, 247, 255]),
        "existing_legs": colorize(orig_legs.copy().apply_translation([0.0, TB_SHIFT_Y, TB_SHIFT_Z]), [230, 140, 40, 255]),
        "bucket_prox": colorize(bkt_prox.copy().apply_translation([0.0, 0.0, TB_SHIFT_Z]), [250, 250, 250, 255]),
        "prox_cartridge": colorize(cartridge, [45, 110, 190, 255]),
        "sleeve_window": colorize(sleeve_win, [242, 244, 247, 210]),
        "existing_funnel": colorize(orig_funnel.copy().apply_translation([0.0, TB_SHIFT_Y, TB_SHIFT_Z]), [235, 238, 242, 255]),
        "river_eye_dock": colorize(river_dock, [242, 244, 247, 255]),
        "river_tube_ref": colorize(tube_ref, [160, 220, 245, 120]),
        "ilog_cap": colorize(ilog_cap.copy().apply_translation([136.0, 0.0, 345.0]), [242, 244, 247, 255]),
        "eye_pod": colorize(eye_pod.copy().apply_translation([136.0, -150.0, 36.0]), [50, 55, 65, 255]),
    }
    scene_k = trimesh.Scene(asm_dict)
    scene_k.export("cad/kapatagan_3d/kapatagan_complete_assembly.3mf")
    print("  [3MF] kapatagan_complete_assembly.3mf exported OK.")

    return parts


# ---------------------------------------------------------------------------
# 3. Bundok Remodeled 3D Parts + Gray-Code Optical Templates (cad/bundok_3d/)
# ---------------------------------------------------------------------------
def gray_sector_bits(sector_idx: int) -> Tuple[int, int, int, int]:
    """Returns (D3, D2, D1, D0) for 4-bit Gray code sector 0..15."""
    g = sector_idx ^ (sector_idx >> 1)
    return ((g >> 3) & 1, (g >> 2) & 1, (g >> 1) & 1, g & 1)


def generate_optical_templates() -> None:
    """Exports exact 1:1 300 DPI SVG + PNG optical discs for Vane Gray-code and Anemometer."""
    print("=== Generating 1:1 Optical Disc Templates (SVG + PNG) ===")
    os.makedirs("cad/optical_templates", exist_ok=True)

    # 1. Bundok 4-Track Staggered Gray-Code Disc (Ø70 mm OD)
    # Fixed sensor positions on Vane pod: alpha_k in {0, 90, 180, 270} deg CW from +Y (North)
    # When vane rotates clockwise by theta = s * 22.5 deg (or CCW depending on top-down),
    # Disc sector s under sensor k sits at angle (alpha_k + s * 22.5) % 360 on the disc!
    fig, ax = plt.subplots(figsize=(5.5, 5.5), dpi=300)
    ax.set_aspect("equal")
    ax.set_xlim(-48, 48)
    ax.set_ylim(-48, 48)
    ax.axis("off")

    # Outer protractor ring (r = 37..44 mm) for 16-sector bench test
    for s in range(16):
        ang_c = 90.0 - s * 22.5
        rad_a = math.radians(ang_c)
        ax.plot([36.5 * math.cos(rad_a), 40.0 * math.cos(rad_a)],
                [36.5 * math.sin(rad_a), 40.0 * math.sin(rad_a)], color="#475569", lw=0.7)
        ax.text(43.2 * math.cos(rad_a), 43.2 * math.sin(rad_a), COMPASS_16[s],
                fontsize=6.5, fontweight="bold", ha="center", va="center", color="#0f172a")

    # Outer matte disc boundary (r = 35.0 mm -> Ø70.0 mm)
    ax.add_patch(mpatches.Circle((0, 0), 35.0, facecolor="#111111", edgecolor="#000000", lw=1.0, zorder=1))

    # Draw 4 tracks (1 = matte black absorbs IR -> DO HIGH; 0 = white reflects IR -> DO LOW)
    for t_idx, (bit_name, alpha_deg, rc, rin, rout) in enumerate(VANE_TRACKS):
        for s in range(16):
            bits = gray_sector_bits(s)
            bit_val = bits[t_idx]
            # Place white wedge where bit_val == 0
            if bit_val == 0:
                # Disc rotates clockwise with wind vane (+s*22.5). Fixed sensor at alpha_deg reads disc angle (alpha_deg - s*22.5)
                # Wait: if disc rotates CCW or CW, let's fix convention:
                # Vane turns CW by s*22.5 deg -> point on disc originally at (alpha_deg - s*22.5) moves CW by +s*22.5 to alpha_deg!
                # Plot in matplotlib standard angle (90 - angle_cw):
                disc_cw_center = (alpha_deg - s * 22.5) % 360.0
                mpl_c = 90.0 - disc_cw_center
                wedge = mpatches.Wedge((0, 0), rout, mpl_c - 11.25, mpl_c + 11.25,
                                       width=(rout - rin), facecolor="#ffffff", edgecolor="none", zorder=2)
                ax.add_patch(wedge)
        # Subtle track divider rings
        ax.add_patch(mpatches.Circle((0, 0), rin, fill=False, edgecolor="#64748b", lw=0.25, zorder=3))
    ax.add_patch(mpatches.Circle((0, 0), 34.0, fill=False, edgecolor="#64748b", lw=0.25, zorder=3))

    # Center shaft bore Ø6.2 mm + N alignment notch at top (0 deg CW = +Y)
    ax.add_patch(mpatches.Circle((0, 0), 10.0, facecolor="#e2e8f0", edgecolor="#0f172a", lw=0.6, zorder=4))
    ax.add_patch(mpatches.Circle((0, 0), 3.1, facecolor="#ffffff", edgecolor="#0f172a", lw=0.8, zorder=5))
    ax.plot([0, 0], [34.2, 36.2], color="#ef4444", lw=2.0, zorder=6)
    ax.text(0, -6.5, "N-MARK UP\nØ70.0 mm", fontsize=5.5, fontweight="bold", ha="center", va="center", color="#0f172a", zorder=6)
    ax.set_title("Batangan Grid v3 — 4-Track Staggered Gray-Code Disc (1:1 Scale, Ø70 mm)", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    for ext in ("svg", "png"):
        fig.savefig(f"cad/optical_templates/gray_code_disc_1to1.{ext}", dpi=300)
    plt.close(fig)

    # 2. Bundok Anemometer 8-Stripe Speed Disc (Ø46.0 mm OD, track r=11..21 mm)
    fig, ax = plt.subplots(figsize=(4.0, 4.0), dpi=300)
    ax.set_aspect("equal")
    ax.set_xlim(-28, 28)
    ax.set_ylim(-28, 28)
    ax.axis("off")
    ax.add_patch(mpatches.Circle((0, 0), 23.0, facecolor="#111111", edgecolor="#000000", lw=1.0, zorder=1))
    for k in range(8):
        # 8 white stripes (22.5 deg each) alternating with 8 matte-black zones (22.5 deg each)
        a0 = k * 45.0
        wedge = mpatches.Wedge((0, 0), 21.5, a0, a0 + 22.5, width=10.5, facecolor="#ffffff", edgecolor="none", zorder=2)
        ax.add_patch(wedge)
    ax.add_patch(mpatches.Circle((0, 0), 10.5, facecolor="#e2e8f0", edgecolor="#0f172a", lw=0.6, zorder=4))
    ax.add_patch(mpatches.Circle((0, 0), 3.1, facecolor="#ffffff", edgecolor="#0f172a", lw=0.8, zorder=5))
    ax.text(0, -6.5, "8 PULSES/REV\nØ46.0 mm", fontsize=5.5, fontweight="bold", ha="center", va="center", color="#0f172a", zorder=6)
    ax.set_title("Bundok 8-Stripe Speed Disc (1:1, Ø46 mm)", fontsize=8.5, fontweight="bold")
    plt.tight_layout()
    for ext in ("svg", "png"):
        fig.savefig(f"cad/optical_templates/anemo_8stripe_disc_1to1.{ext}", dpi=300)
    plt.close(fig)


def build_bundok_parts(shared: Dict[str, trimesh.Trimesh]) -> Dict[str, trimesh.Trimesh]:
    print("=== Building Bundok Remodeled Proximity-Only Parts ===")
    parts: Dict[str, trimesh.Trimesh] = {}

    ws_dir = "weather-station-one-part-5-the-wind-vane-and-anemometer-model_files"
    orig_vane = trimesh.load(os.path.join(ws_dir, "Vane.stl"))
    orig_vtip = trimesh.load(os.path.join(ws_dir, "VaneTip.stl"))
    orig_afm = trimesh.load(os.path.join(ws_dir, "AnemoFlyersMount.stl"))
    orig_afly = trimesh.load(os.path.join(ws_dir, "AnemoFlyer.stl"))

    # A. Bundok Junction Climate Collar (158x90 wrap collar + Louvered BMP280/DHT22 Tower + BH1750 + Isolated MQ135 + Mast Flange)
    collar_base, corner_cuts = build_shared_collar_base(extra_top_z=10.0)  # Z=62..72
    # Central Sculpted Climate Tower (Ø76 outer, Z=70..124) housing BMP280 + DHT22 behind 45° anti-drip louvers
    tower_base = extrude_poly(sg.Point(0, 0).buffer(38.0, resolution=48), 24.0, 70.0)  # solid Z=70..94
    tower_louver_core = extrude_poly(sg.Point(0, 0).buffer(29.0, resolution=48), 24.0, 92.0)  # inner screen Z=92..116
    louver_fins = []
    for lz in (93.0, 98.5, 104.0, 109.5):
        louver_fins.append(extrude_poly(sg.Point(0, 0).buffer(38.0, resolution=48).difference(sg.Point(0, 0).buffer(28.5, resolution=48)), 2.2, lz))
    tower_cap = extrude_poly(sg.Point(0, 0).buffer(38.0, resolution=48), 10.0, 114.0)  # Z=114..124

    # BH1750 Shoulder Pod (on right side of tower X=+48, Y=0, Z=68..88) with Ø16 mm top lux window
    bh_pod = extrude_poly(rrect(48.0, 0.0, 26.0, 28.0, 6.0), 18.0, 68.0)
    bh_cav = extrude_poly(rrect(48.0, 0.0, 18.0, 20.0, 3.0), 14.0, 66.0)
    bh_win = extrude_poly(sg.Point(48.0, 0.0).buffer(8.0, resolution=24), 8.0, 81.0)

    # Thermally Isolated MQ135 Wing Pod (offset X=-62 mm, separated by thermal air-gap baffle from DHT22/BMP280!)
    mq_bridge = extrude_poly(sg.box(-54.0, -8.0, -34.0, 8.0), 14.0, 68.0)
    mq_pod = extrude_poly(sg.Point(-62.0, 0.0).buffer(19.0, resolution=36), 28.0, 66.0)
    mq_cav = extrude_poly(sg.Point(-62.0, 0.0).buffer(14.0, resolution=36), 24.0, 64.0)
    mq_vents = []
    for vz in (72.0, 79.0, 86.0):
        mq_vents.append(extrude_poly(sg.box(-83.0, -6.0, -41.0, 6.0), 2.5, vz))
        mq_vents.append(extrude_poly(sg.box(-68.0, -21.0, -56.0, 21.0), 2.5, vz))

    # Top Mast Mounting Boss (4x M3 on Ø32 mm bolt circle, central Ø14 mm wire bore)
    mast_bore = extrude_poly(sg.Point(0, 0).buffer(7.0, resolution=24), 60.0, 65.0)
    climate_cav = extrude_poly(sg.Point(0, 0).buffer(24.0, resolution=36).difference(sg.Point(0, 0).buffer(10.0, resolution=24)), 38.0, 74.0)
    wire_chan_bh = extrude_poly(sg.box(10.0, -4.0, 44.0, 4.0), 8.0, 66.0)
    wire_chan_mq = extrude_poly(sg.box(-58.0, -3.5, -10.0, 3.5), 7.0, 70.0)
    mast_m3_holes = []
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        rx = 16.0 * math.cos(math.radians(a_deg))
        ry = 16.0 * math.sin(math.radians(a_deg))
        mast_m3_holes.append(extrude_poly(sg.Point(rx, ry).buffer(1.65, resolution=16), 14.0, 112.0))
    box_hollow = extrude_poly(rrect(0, 0, 128.0, 62.0, 5.0), 15.0, 55.0)

    collar_b = bool_diff(
        bool_union([collar_base, tower_base, tower_louver_core, tower_cap, bh_pod, mq_bridge, mq_pod] + louver_fins),
        corner_cuts + [bh_cav, bh_win, mq_cav, mast_bore, climate_cav, wire_chan_bh, wire_chan_mq, box_hollow] + mq_vents + mast_m3_holes,
    )
    parts["bundok_junction_climate_collar"] = collar_b
    save_stl(collar_b, "cad/bundok_3d/bundok_junction_climate_collar.stl")

    # B. Bundok Kuryente Low-Voltage Side Panel (snaps onto right 90x60 mm wall X=+79..+86)
    panel_shell = extrude_poly(rrect(82.0, 0.0, 8.0, 76.0, 4.0), 42.0, 6.0)
    panel_flange = extrude_poly(rrect(79.0, 0.0, 8.0, 70.0, 3.0), 36.0, 9.0)
    # Cutouts for Barrel Jack (Y=-20, Ø12.2), 10k Potentiometer (Y=0, Ø7.2), Outage Switch (Y=+20, Ø6.2)
    def side_bore(y_pos: float, z_pos: float, rad: float) -> trimesh.Trimesh:
        cyl = trimesh.creation.cylinder(radius=rad, height=20.0, sections=24)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2.0, [0, 1, 0]))
        cyl.apply_translation([81.0, y_pos, z_pos])
        return cyl
    kuryente_panel = bool_diff(
        bool_union([panel_shell, panel_flange]),
        [side_bore(-20.0, 27.0, 6.1), side_bore(0.0, 27.0, 3.6), side_bore(20.0, 27.0, 3.1)],
    )
    parts["bundok_kuryente_side_panel"] = kuryente_panel
    save_stl(kuryente_panel, "cad/bundok_3d/bundok_kuryente_side_panel.stl")

    # C. Remodeled Bundok Wind Bar Bottom (X=0 Vane Ø82 Pod, X=110 Mast Flange, X=200 Anemo Ø56 Pod)
    vane_pod_outer = extrude_poly(sg.Point(VANE_X, 0.0).buffer(41.0, resolution=48), 44.0, -34.0)
    anemo_pod_outer = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(28.0, resolution=48), 44.0, -34.0)
    bar_beam = extrude_poly(sg.box(VANE_X, -13.0, ANEMO_X, 13.0), 20.0, -10.0)
    mast_stem = extrude_poly(sg.Point(MAST_X, 0.0).buffer(21.0, resolution=36), 34.0, -44.0)

    # Hollow cavities & precision 4x vertical TCRT5000 Vane cradles + 1x vertical TCRT5000 Anemo cradle
    vane_cav = extrude_poly(sg.Point(VANE_X, 0.0).buffer(36.5, resolution=48), 42.0, -35.0)
    anemo_cav = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(23.5, resolution=48), 42.0, -35.0)
    wire_conduit = extrude_poly(sg.box(VANE_X + 18.0, -8.5, ANEMO_X - 16.0, 8.5), 14.0, -7.0)
    mast_wire_bore = extrude_poly(sg.Point(MAST_X, 0.0).buffer(7.0, resolution=24), 42.0, -45.0)

    # Create solid sensor cradle carrier ring inside Vane pod (Z=-28..+8) with 4 keyed TCRT5000 slots!
    vane_cradle_block = extrude_poly(sg.Point(VANE_X, 0.0).buffer(37.5, resolution=48), 35.0, -28.0)
    vane_cradle_cuts = [extrude_poly(sg.Point(VANE_X, 0.0).buffer(4.5, resolution=24), 40.0, -30.0)]
    for _, ang_deg, rc, _, _ in VANE_TRACKS:
        # Tangential orientation: radial thickness 8.4 mm, tangential width 14.4 mm
        sx = VANE_X + rc * math.sin(math.radians(ang_deg))
        sy = rc * math.cos(math.radians(ang_deg))
        p_box = sg.box(-7.2, -4.2, 7.2, 4.2)
        p_rot = trimesh.transformations.rotation_matrix(math.radians(-ang_deg), [0, 0, 1])
        m_slot = extrude_poly(p_box, 33.0, -25.0)
        m_slot.apply_transform(p_rot)
        m_slot.apply_translation([sx, sy, 0.0])
        vane_cradle_cuts.append(m_slot)
    # Wire clearance ring beneath cradles (Z=-35..-26)
    vane_cradle_cuts.append(extrude_poly(sg.Point(VANE_X, 0.0).buffer(35.0, resolution=48).difference(sg.Point(VANE_X, 0.0).buffer(9.0, resolution=24)), 8.0, -32.0))
    vane_cradle = bool_diff(vane_cradle_block, vane_cradle_cuts)

    # Create Anemometer sensor cradle inside X=200 pod (1x vertical TCRT5000 at r=16.0 mm, 0 deg)
    anemo_cradle_block = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(24.5, resolution=48), 35.0, -28.0)
    anemo_slot = extrude_poly(sg.box(ANEMO_X - 7.2, 16.0 - 4.2, ANEMO_X + 7.2, 16.0 + 4.2), 33.0, -25.0)
    anemo_shaft_cl = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(4.5, resolution=24), 40.0, -30.0)
    anemo_cradle = bool_diff(anemo_cradle_block, [anemo_slot, anemo_shaft_cl])

    # Lower 3x8x4 mm bearing bosses inside top of pods (Z=+4..+10)
    vane_brg_boss = extrude_poly(sg.Point(VANE_X, 0.0).buffer(6.8, resolution=24), 8.0, 2.0)
    anemo_brg_boss = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(6.8, resolution=24), 8.0, 2.0)
    brg_cut_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(4.02, resolution=24), 5.0, 5.5)
    brg_cut_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(4.02, resolution=24), 5.0, 5.5)

    # Mast 4x M3 mounting bores at Z=-45..-32
    bar_m3_holes = []
    for a_deg in (45.0, 135.0, 225.0, 315.0):
        rx = MAST_X + 16.0 * math.cos(math.radians(a_deg))
        ry = 16.0 * math.sin(math.radians(a_deg))
        bar_m3_holes.append(extrude_poly(sg.Point(rx, ry).buffer(1.65, resolution=16), 16.0, -45.0))

    # Build shell first, hollow cavities, then union sensor cradles back cleanly
    bar_shell = bool_diff(
        bool_union([vane_pod_outer, anemo_pod_outer, bar_beam, mast_stem]),
        [vane_cav, anemo_cav, wire_conduit, mast_wire_bore] + bar_m3_holes,
    )
    wind_bar_bot = bool_diff(
        bool_union([bar_shell, vane_cradle, anemo_cradle, vane_brg_boss, anemo_brg_boss]),
        [brg_cut_v, brg_cut_a, extrude_poly(sg.Point(VANE_X, 0.0).buffer(2.2, resolution=16), 15.0, -2.0),
         extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(2.2, resolution=16), 15.0, -2.0)],
    )
    parts["bundok_wind_bar_bottom"] = wind_bar_bot
    save_stl(wind_bar_bot, "cad/bundok_3d/bundok_wind_bar_bottom.stl")

    # D. Remodeled Wind Bar Top (light-tight labyrinth rim + upper 3x8x4 bearing bosses + North notch)
    top_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(41.0, resolution=48), 14.0, 10.0)
    top_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(28.0, resolution=48), 14.0, 10.0)
    top_bar = extrude_poly(sg.box(VANE_X, -13.0, ANEMO_X, 13.0), 12.0, 10.0)
    # Overhanging sunlight labyrinth rim around discs (Z=23..30)
    lab_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(41.0, resolution=48).difference(sg.Point(VANE_X, 0.0).buffer(38.0, resolution=48)), 7.0, 23.0)
    lab_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(28.0, resolution=48).difference(sg.Point(ANEMO_X, 0.0).buffer(25.0, resolution=48)), 7.0, 23.0)
    # Cuts inside top bar: large disc window openings (to expose sensors at Z=7 to disc at Z=10 -> wait: disc sits INSIDE Z=10..15 or ABOVE Z=24!)
    # Let sensors sit up to Z=8, disc sits at Z=11..13 (3.0 mm optical gap!), enclosed INSIDE the pod below Z=23!
    top_v_cav = extrude_poly(sg.Point(VANE_X, 0.0).buffer(36.8, resolution=48), 11.0, 9.5)
    top_a_cav = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(24.0, resolution=48), 11.0, 9.5)
    top_wire = extrude_poly(sg.box(VANE_X + 20.0, -8.5, ANEMO_X - 16.0, 8.5), 8.0, 9.5)
    # Upper bearing pockets at Z=19..24 (boss Ø14 mm, bore Ø8.05 mm for 3x8x4 bearing, shaft Ø4.0 mm)
    up_boss_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(7.0, resolution=24), 6.0, 19.0)
    up_boss_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(7.0, resolution=24), 6.0, 19.0)
    up_brg_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(4.02, resolution=24), 5.0, 20.0)
    up_brg_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(4.02, resolution=24), 5.0, 20.0)
    shaft_hole_v = extrude_poly(sg.Point(VANE_X, 0.0).buffer(2.2, resolution=16), 20.0, 8.0)
    shaft_hole_a = extrude_poly(sg.Point(ANEMO_X, 0.0).buffer(2.2, resolution=16), 20.0, 8.0)
    # North index notch on front (+Y) rim of Vane pod
    north_notch = extrude_poly(sg.box(-2.0, 37.5, 2.0, 42.0), 4.0, 27.0)

    wind_bar_top = bool_diff(
        bool_union([bool_diff(bool_union([top_v, top_a, top_bar, lab_v, lab_a]), [top_v_cav, top_a_cav, top_wire]), up_boss_v, up_boss_a]),
        [up_brg_v, up_brg_a, shaft_hole_v, shaft_hole_a, north_notch],
    )
    parts["bundok_wind_bar_top"] = wind_bar_top
    save_stl(wind_bar_top, "cad/bundok_3d/bundok_wind_bar_top.stl")

    # E. Vane Gray-Code Disc Hub (sits strictly BELOW upper 3x8x4 bearing at Z=20..24; inner stem stops at Z=19.0!)
    vane_disc_plate = extrude_poly(sg.Point(0, 0).buffer(35.2, resolution=48), 2.0, 11.0)
    vane_stem = extrude_poly(sg.Point(0, 0).buffer(6.0, resolution=24), 8.0, 11.5)  # Z=11.5..19.5 (clears upper bearing Z=20..24!)
    m3_bore = extrude_poly(sg.Point(0, 0).buffer(1.6, resolution=16), 30.0, 8.0)
    vane_hub = bool_diff(bool_union([vane_disc_plate, vane_stem]), [m3_bore])
    parts["bundok_vane_gray_disc_hub"] = vane_hub
    save_stl(vane_hub, "cad/bundok_3d/bundok_vane_gray_disc_hub.stl")

    # E2. Upper Rotor-to-Axle Mating Couplers (mount ABOVE upper bearing Z=25..38 into Vane.stl & AnemoFlyersMount.stl ID=26 mm)
    coupler_v_skirt = extrude_poly(sg.Point(0, 0).buffer(12.8, resolution=36), 12.0, 26.0)
    coupler_v_hub = extrude_poly(sg.Point(0, 0).buffer(6.0, resolution=24), 14.0, 25.0)
    coupler_v = bool_diff(bool_union([coupler_v_skirt, coupler_v_hub]), [extrude_poly(sg.Point(0, 0).buffer(1.6, resolution=16), 18.0, 24.0)])
    coupler_a = coupler_v.copy().apply_translation([40.0, 0.0, 0.0])
    rotor_couplers = bool_union([coupler_v, coupler_a])
    parts["bundok_rotor_axle_couplers"] = rotor_couplers
    save_stl(rotor_couplers, "cad/bundok_3d/bundok_rotor_axle_couplers.stl")

    # F. Physical 2-Level Embossed Gray-Code Disc (Ø70 mm, 0.8mm base + 0.6mm raised white sectors)
    disc_base = extrude_poly(sg.Point(0, 0).buffer(35.0, resolution=64).difference(sg.Point(0, 0).buffer(3.1, resolution=24)), 0.8, 0.0)
    raised_meshes = []
    for t_idx, (_, alpha_deg, _, rin, rout) in enumerate(VANE_TRACKS):
        rin_i = rin + 0.20
        rout_i = rout - 0.20
        for s in range(16):
            if gray_sector_bits(s)[t_idx] == 0:
                disc_cw_center = (alpha_deg - s * 22.5) % 360.0
                a0_deg = 90.0 - disc_cw_center - 10.90
                a1_deg = 90.0 - disc_cw_center + 10.90
                pts = []
                for k in range(7):
                    a = math.radians(a0_deg + (a1_deg - a0_deg) * k / 6.0)
                    pts.append((rout_i * math.cos(a), rout_i * math.sin(a)))
                for k in range(7):
                    a = math.radians(a1_deg - (a1_deg - a0_deg) * k / 6.0)
                    pts.append((rin_i * math.cos(a), rin_i * math.sin(a)))
                raised_meshes.append(extrude_poly(sg.Polygon(pts), 0.70, 0.70))
    gray_disc_stl = bool_union([disc_base] + raised_meshes)
    parts["bundok_gray_code_disc_2color"] = gray_disc_stl
    save_stl(gray_disc_stl, "cad/bundok_3d/bundok_gray_code_disc_2color.stl")

    # G. Anemometer Speed Disc Hub (Ø46 mm disc carrier riding strictly below Z=19.5 bearing seat)
    an_disc_plate = extrude_poly(sg.Point(0, 0).buffer(23.0, resolution=48), 2.0, 11.0)
    an_stem = extrude_poly(sg.Point(0, 0).buffer(6.0, resolution=24), 8.0, 11.5)
    anemo_hub = bool_diff(bool_union([an_disc_plate, an_stem]), [m3_bore])
    parts["bundok_anemo_speed_disc_hub"] = anemo_hub
    save_stl(anemo_hub, "cad/bundok_3d/bundok_anemo_speed_disc_hub.stl")

    # H. Pod Service Caps (bottom trimmer-access caps for Ø82 vane & Ø56 anemo pods)
    cap_v = extrude_poly(sg.Point(0, 0).buffer(39.0, resolution=48), 3.0, 0.0)
    lip_v = extrude_poly(sg.Point(0, 0).buffer(36.2, resolution=48).difference(sg.Point(0, 0).buffer(33.5, resolution=48)), 5.0, 2.5)
    cap_a = extrude_poly(sg.Point(68.0, 0.0).buffer(26.0, resolution=48), 3.0, 0.0)
    lip_a = extrude_poly(sg.Point(68.0, 0.0).buffer(23.2, resolution=48).difference(sg.Point(68.0, 0.0).buffer(20.5, resolution=48)), 5.0, 2.5)
    service_caps = bool_union([cap_v, lip_v, cap_a, lip_a])
    parts["bundok_pod_service_caps"] = service_caps
    save_stl(service_caps, "cad/bundok_3d/bundok_pod_service_caps.stl")

    # I. Bundok Nameplate (flush front bezel badge)
    b_np = bool_union([
        extrude_poly(rrect(0, 0, 76.0, 18.0, 3.0), 2.8, 0.0),
        extrude_poly(rrect(0, 0, 70.0, 12.0, 2.0).difference(rrect(0, 0, 66.0, 8.0, 1.5)), 1.0, 2.6),
    ])
    parts["bundok_nameplate"] = b_np
    save_stl(b_np, "cad/bundok_3d/bundok_nameplate.stl")

    # J. Complete Color-Coded Bundok Assembly (3MF)
    # Wind bar mounts onto collar tower at Z=124.0 with mast stem (X=110, Z=-44 -> shifted by (-110, 0, 168))
    wb_shift = [-MAST_X, 0.0, 168.0]
    cup_meshes = []
    for k in range(3):
        c = orig_afly.copy()
        c.apply_transform(trimesh.transformations.rotation_matrix(k * 2.0 * math.pi / 3.0, [0, 0, 1]))
        c.apply_translation([ANEMO_X - MAST_X, 0.0, 168.0])
        cup_meshes.append(c)

    asm_b = {
        "junction_box_ref": colorize(shared["junction_box_158x90x60_ref"], [70, 75, 85, 255]),
        "internal_tray": colorize(shared["internal_electronics_tray"], [180, 185, 195, 255]),
        "tpu_gasket": colorize(shared["junction_box_lid_gasket_tpu"], [30, 30, 35, 255]),
        "climate_collar": colorize(collar_b, [242, 244, 247, 255]),
        "kuryente_panel": colorize(kuryente_panel, [45, 55, 68, 255]),
        "wind_bar_bottom": colorize(wind_bar_bot.copy().apply_translation(wb_shift), [242, 244, 247, 255]),
        "wind_bar_top": colorize(wind_bar_top.copy().apply_translation(wb_shift), [242, 244, 247, 200]),
        "vane_hub": colorize(vane_hub.copy().apply_translation(wb_shift), [45, 110, 190, 255]),
        "anemo_hub": colorize(anemo_hub.copy().apply_translation([ANEMO_X - MAST_X, 0.0, 168.0]), [45, 110, 190, 255]),
        "existing_vane": colorize(orig_vane.copy().apply_translation(wb_shift), [245, 245, 248, 255]),
        "existing_anemo_hub": colorize(orig_afm.copy().apply_translation([ANEMO_X - MAST_X, 0.0, 168.0]), [245, 245, 248, 255]),
        "existing_cup_0": colorize(cup_meshes[0], [245, 245, 248, 255]),
        "existing_cup_1": colorize(cup_meshes[1], [245, 245, 248, 255]),
        "existing_cup_2": colorize(cup_meshes[2], [245, 245, 248, 255]),
    }
    scene_b = trimesh.Scene(asm_b)
    scene_b.export("cad/bundok_3d/bundok_complete_assembly.3mf")
    print("  [3MF] bundok_complete_assembly.3mf exported OK.")

    return parts


def main() -> None:
    shared = build_shared_parts()
    build_kapatagan_parts(shared)
    generate_optical_templates()
    build_bundok_parts(shared)
    print("\n[SUCCESS] All Halo-free 3D CAD STLs, 3MFs, and optical templates generated!")


if __name__ == "__main__":
    main()
