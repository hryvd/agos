#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Dual-Node KiCad 8 PCB Generator (Halo-Free)
=====================================================================
Generates two manufacturing-ready, 4-layer, sub-100mm KiCad 8 PCB projects:
  1. pcb/bundok_mainboard/     (98.0 x 68.0 mm, 4-layer)
  2. pcb/kapatagan_mainboard/  (98.0 x 68.0 mm, 4-layer)

Both boards share:
  - Identical 98.0 x 68.0 mm outline (R=3 mm corners), 4x M3 mounting holes
  - Identical ESP32-S3-MINI-1-N8 placement with 16x10 mm 4-layer antenna keepout
  - Identical USB-C, BQ24074 solar/18650 power-path, TPS63802 3.3V buck-boost,
    TPS61023 5.0V boost, 3x TPS22918 load switches (SW_PROX, SW_A, SW_B)
  - Identical unified GPIO map (NO LED Halo hardware; GPIO11/12 freed on TP)
  - Dedicated Bosch BMP280 I2C port (J5) on BOTH boards
  - Full RS-274X Gerbers, Excellon DRL, ZIP, BOM (LCSC), CPL, and SVG/PNG renders.
"""

from __future__ import annotations

import csv
import heapq
import io
import json
import math
import os
import zipfile
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import numpy as np

# ---------------------------------------------------------------------------
# Board Constants (all dimensions in mm, origin top-left = (0, 0))
# ---------------------------------------------------------------------------
BOARD_W = 98.0
BOARD_H = 68.0
BOARD_R = 3.0
MOUNT_HOLES = [(5.0, 5.0), (93.0, 5.0), (5.0, 63.0), (93.0, 63.0)]
ANT_KEEPOUT = (41.0, 0.0, 57.0, 10.0)  # xmin, ymin, xmax, ymax (16 x 10 mm)

# Unified GPIO Map (identical on Bundok & Kapatagan)
GPIO_MAP = {
    "BAT_ADC": 1,
    "PROX_WIND_SPD": 2,
    "PROX_RAIN_L": 4,
    "PROX_RAIN_R": 5,
    "ZMPT_ADC": 6,
    "MQ135_ADC": 7,
    "I2C_SDA": 8,
    "I2C_SCL": 9,
    "EN_SW_PROX": 10,
    "SPARE_IO11": 11,
    "SPARE_IO12": 12,
    "EN_5V_BOOST": 13,
    "EN_SW_A": 14,
    "EN_SW_B": 15,
    "DHT22_DATA": 16,
    "US_TRIG": 17,
    "US_ECHO": 18,
    "USB_DN": 19,
    "USB_DP": 20,
    "STATUS_LED": 21,
    "PROX_D0": 38,
    "PROX_D1": 39,
    "PROX_D2": 40,
    "PROX_D3": 41,
    "BOOT_BTN": 0,
}

# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------
@dataclass
class PadDef:
    num: str
    rx: float  # local offset X (mm)
    ry: float  # local offset Y (mm)
    w: float
    h: float
    pad_type: str = "smd"  # smd | thru_hole | np_thru_hole
    drill: float = 0.0
    shape: str = "roundrect"  # rect | roundrect | circle
    net: str = ""


@dataclass
class CompDef:
    ref: str
    value: str
    footprint: str
    lcsc: str
    x: float
    y: float
    rot: float = 0.0  # degrees
    pads: List[PadDef] = field(default_factory=list)
    description: str = ""
    sch_x: float = 0.0
    sch_y: float = 0.0
    sch_group: str = "CORE"


@dataclass
class TraceSeg:
    net: str
    layer: str  # F.Cu | B.Cu
    x1: float
    y1: float
    x2: float
    y2: float
    width: float = 0.25


@dataclass
class ViaDef:
    net: str
    x: float
    y: float
    size: float = 0.60
    drill: float = 0.30


# ---------------------------------------------------------------------------
# Footprint Builders
# ---------------------------------------------------------------------------
def fp_0603(net1: str, net2: str) -> List[PadDef]:
    return [
        PadDef("1", -0.80, 0.0, 0.90, 0.95, "smd", 0.0, "roundrect", net1),
        PadDef("2", +0.80, 0.0, 0.90, 0.95, "smd", 0.0, "roundrect", net2),
    ]


def fp_0805(net1: str, net2: str) -> List[PadDef]:
    return [
        PadDef("1", -0.95, 0.0, 1.00, 1.30, "smd", 0.0, "roundrect", net1),
        PadDef("2", +0.95, 0.0, 1.00, 1.30, "smd", 0.0, "roundrect", net2),
    ]


def fp_sod123(net_a: str, net_k: str) -> List[PadDef]:
    return [
        PadDef("1", -1.65, 0.0, 1.10, 1.20, "smd", 0.0, "roundrect", net_k),
        PadDef("2", +1.65, 0.0, 1.10, 1.20, "smd", 0.0, "roundrect", net_a),
    ]


def fp_sma(net_k: str, net_a: str) -> List[PadDef]:
    return [
        PadDef("1", -2.20, 0.0, 1.80, 2.00, "smd", 0.0, "roundrect", net_k),
        PadDef("2", +2.20, 0.0, 1.80, 2.00, "smd", 0.0, "roundrect", net_a),
    ]


def fp_sot23_3(nets: Tuple[str, str, str]) -> List[PadDef]:
    return [
        PadDef("1", -0.95, +1.00, 0.65, 0.80, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2", +0.95, +1.00, 0.65, 0.80, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3",  0.00, -1.00, 0.65, 0.80, "smd", 0.0, "roundrect", nets[2]),
    ]


def fp_sot23_5(nets: List[str]) -> List[PadDef]:
    return [
        PadDef("1", -0.95, +1.15, 0.60, 0.90, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2",  0.00, +1.15, 0.60, 0.90, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3", +0.95, +1.15, 0.60, 0.90, "smd", 0.0, "roundrect", nets[2]),
        PadDef("4", +0.95, -1.15, 0.60, 0.90, "smd", 0.0, "roundrect", nets[3]),
        PadDef("5", -0.95, -1.15, 0.60, 0.90, "smd", 0.0, "roundrect", nets[4]),
    ]


def fp_sot23_6(nets: List[str]) -> List[PadDef]:
    return [
        PadDef("1", -0.95, +1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[0]),
        PadDef("2",  0.00, +1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[1]),
        PadDef("3", +0.95, +1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[2]),
        PadDef("4", +0.95, -1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[3]),
        PadDef("5",  0.00, -1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[4]),
        PadDef("6", -0.95, -1.15, 0.55, 0.85, "smd", 0.0, "roundrect", nets[5]),
    ]


def fp_qfn_simple(n_per_side: int, pitch: float, span: float, nets: List[str], ep_net: str = "GND") -> List[PadDef]:
    pads: List[PadDef] = []
    idx = 0
    half = (n_per_side - 1) * pitch / 2.0
    # Left (top->bot)
    for i in range(n_per_side):
        pads.append(PadDef(str(idx + 1), -span, -half + i * pitch, 0.75, 0.26, "smd", 0.0, "roundrect", nets[idx]))
        idx += 1
    # Bottom (left->right)
    for i in range(n_per_side):
        pads.append(PadDef(str(idx + 1), -half + i * pitch, +span, 0.26, 0.75, "smd", 0.0, "roundrect", nets[idx]))
        idx += 1
    # Right (bot->top)
    for i in range(n_per_side):
        pads.append(PadDef(str(idx + 1), +span, +half - i * pitch, 0.75, 0.26, "smd", 0.0, "roundrect", nets[idx]))
        idx += 1
    # Top (right->left)
    for i in range(n_per_side):
        pads.append(PadDef(str(idx + 1), +half - i * pitch, -span, 0.26, 0.75, "smd", 0.0, "roundrect", nets[idx]))
        idx += 1
    pads.append(PadDef("EP", 0.0, 0.0, 1.40, 1.40, "smd", 0.0, "rect", ep_net))
    return pads


def fp_inductor_3x3(net1: str, net2: str) -> List[PadDef]:
    return [
        PadDef("1", -1.20, 0.0, 1.10, 2.60, "smd", 0.0, "roundrect", net1),
        PadDef("2", +1.20, 0.0, 1.10, 2.60, "smd", 0.0, "roundrect", net2),
    ]


def fp_jst_sh(n: int, nets: List[str], vertical: bool = True) -> List[PadDef]:
    """JST-SH 1.0 mm pitch horizontal SMT connector with 2 mounting tabs."""
    pads: List[PadDef] = []
    half = (n - 1) * 1.0 / 2.0
    for i in range(n):
        pos = -half + i * 1.0
        if vertical:
            pads.append(PadDef(str(i + 1), 0.0, pos, 1.40, 0.60, "smd", 0.0, "roundrect", nets[i]))
        else:
            pads.append(PadDef(str(i + 1), pos, 0.0, 0.60, 1.40, "smd", 0.0, "roundrect", nets[i]))
    if vertical:
        pads.append(PadDef("MP1", -1.2, -half - 1.2, 1.2, 1.2, "smd", 0.0, "rect", "GND"))
        pads.append(PadDef("MP2", -1.2, +half + 1.2, 1.2, 1.2, "smd", 0.0, "rect", "GND"))
    else:
        pads.append(PadDef("MP1", -half - 1.2, -1.2, 1.2, 1.2, "smd", 0.0, "rect", "GND"))
        pads.append(PadDef("MP2", +half + 1.2, -1.2, 1.2, 1.2, "smd", 0.0, "rect", "GND"))
    return pads


def fp_jst_ph_2(net1: str, net2: str) -> List[PadDef]:
    return [
        PadDef("1", 0.0, -1.0, 1.70, 1.70, "thru_hole", 0.85, "circle", net1),
        PadDef("2", 0.0, +1.0, 1.70, 1.70, "thru_hole", 0.85, "circle", net2),
    ]


def fp_radial_cap(net_p: str, net_n: str) -> List[PadDef]:
    return [
        PadDef("1", -1.75, 0.0, 1.80, 1.80, "thru_hole", 0.90, "circle", net_p),
        PadDef("2", +1.75, 0.0, 1.80, 1.80, "thru_hole", 0.90, "circle", net_n),
    ]


def fp_usbc(nets_map: Dict[str, str]) -> List[PadDef]:
    """USB-C 16-pin SMT + 4 shield TH posts along left board edge (local X=0)."""
    pads: List[PadDef] = [
        PadDef("SH1", -1.5, -4.3, 1.4, 1.8, "thru_hole", 0.8, "roundrect", "GND"),
        PadDef("SH2", -1.5, +4.3, 1.4, 1.8, "thru_hole", 0.8, "roundrect", "GND"),
        PadDef("SH3", +2.5, -4.3, 1.4, 1.8, "thru_hole", 0.8, "roundrect", "GND"),
        PadDef("SH4", +2.5, +4.3, 1.4, 1.8, "thru_hole", 0.8, "roundrect", "GND"),
    ]
    # Single tidy row of accessible 0.8 mm pitch SMT pads along right edge of connector
    pins = [
        ("GND1", "GND"),
        ("VBUS1", "VBUS"),
        ("CC1", nets_map["CC1"]),
        ("DP1", nets_map["DP"]),
        ("DN1", nets_map["DN"]),
        ("CC2", nets_map["CC2"]),
        ("VBUS2", "VBUS"),
        ("GND2", "GND"),
    ]
    for i, (pn, net) in enumerate(pins):
        ry = -2.80 + i * 0.80
        pads.append(PadDef(pn, +3.60, ry, 1.20, 0.48, "smd", 0.0, "roundrect", net))
    return pads


def fp_esp32_s3_mini(pin_nets: Dict[str, str]) -> List[PadDef]:
    """
    ESP32-S3-MINI-1-N8 centered at local (0, 0) where module body spans
    X=-7.7..+7.7 (15.4 mm), Y=-10.25..+10.25 (20.5 mm).
    When placed at board (49.0, 11.2), top Y = 0.95 -> antenna spans Y=0.95..9.8 mm,
    all IO pads sit safely at Y_board >= 10.5 mm (outside the 16x10 mm keepout!).
    """
    pads: List[PadDef] = []
    # Left column: 10 pads at 1.0 mm pitch, Y_local = +0.2 to +9.2
    left_pins = [
        ("GND_L", "GND"),
        ("3V3", "+3V3"),
        ("EN", pin_nets.get("EN", "CHIP_EN")),
        ("IO4", pin_nets.get("IO4", "NC_IO4")),
        ("IO5", pin_nets.get("IO5", "NC_IO5")),
        ("IO6", pin_nets.get("IO6", "NC_IO6")),
        ("IO7", pin_nets.get("IO7", "NC_IO7")),
        ("IO15", "EN_SW_B"),
        ("IO16", pin_nets.get("IO16", "NC_IO16")),
        ("IO17", pin_nets.get("IO17", "NC_IO17")),
    ]
    for i, (pn, net) in enumerate(left_pins):
        pads.append(PadDef(pn, -7.20, +0.20 + i * 1.00, 1.40, 0.55, "smd", 0.0, "roundrect", net))

    # Bottom row: 11 pads at 1.1 mm pitch, X_local = -5.5 to +5.5, Y_local = +9.85
    bot_pins = [
        ("IO18", pin_nets.get("IO18", "NC_IO18")),
        ("IO8", "I2C_SDA"),
        ("IO19", "USB_DN"),
        ("IO20", "USB_DP"),
        ("IO9", "I2C_SCL"),
        ("IO10", "EN_SW_PROX"),
        ("IO11", "SPARE_IO11"),
        ("IO12", "SPARE_IO12"),
        ("IO13", "EN_5V_BOOST"),
        ("IO14", "EN_SW_A"),
        ("IO21", "STATUS_LED"),
    ]
    for i, (pn, net) in enumerate(bot_pins):
        pads.append(PadDef(pn, -5.50 + i * 1.10, +9.85, 0.55, 1.40, "smd", 0.0, "roundrect", net))

    # Right column: 10 pads at 1.0 mm pitch, Y_local = +9.2 down to +0.2
    right_pins = [
        ("IO1", "BAT_ADC"),
        ("IO2", pin_nets.get("IO2", "NC_IO2")),
        ("IO0", "BOOT_BTN"),
        ("IO38", pin_nets.get("IO38", "NC_IO38")),
        ("IO39", pin_nets.get("IO39", "NC_IO39")),
        ("IO40", pin_nets.get("IO40", "NC_IO40")),
        ("IO41", pin_nets.get("IO41", "NC_IO41")),
        ("TXD0", "TP_TX"),
        ("RXD0", "TP_RX"),
        ("GND_R", "GND"),
    ]
    for i, (pn, net) in enumerate(right_pins):
        pads.append(PadDef(pn, +7.20, +9.20 - i * 1.00, 1.40, 0.55, "smd", 0.0, "roundrect", net))

    # Central ground thermal pad (Y_local = +4.5 => Y_board = 15.7 mm, well clear of Y<=10 keepout)
    pads.append(PadDef("EP_GND", 0.0, +4.50, 3.60, 3.60, "smd", 0.0, "rect", "GND"))
    return pads


def fp_tact_switch(net1: str, net2: str) -> List[PadDef]:
    return [
        PadDef("1", -2.2, -1.2, 1.0, 0.9, "smd", 0.0, "roundrect", net1),
        PadDef("2", +2.2, -1.2, 1.0, 0.9, "smd", 0.0, "roundrect", net1),
        PadDef("3", -2.2, +1.2, 1.0, 0.9, "smd", 0.0, "roundrect", net2),
        PadDef("4", +2.2, +1.2, 1.0, 0.9, "smd", 0.0, "roundrect", net2),
    ]


def fp_test_pad(net: str) -> List[PadDef]:
    return [PadDef("1", 0.0, 0.0, 1.50, 1.50, "smd", 0.0, "circle", net)]


def fp_mount_hole() -> List[PadDef]:
    return [PadDef("H1", 0.0, 0.0, 5.80, 5.80, "thru_hole", 3.20, "circle", "GND")]


# ---------------------------------------------------------------------------
# Transform pad local -> board coords
# ---------------------------------------------------------------------------
def pad_abs_xy(comp: CompDef, p: PadDef) -> Tuple[float, float, float, float]:
    rad = math.radians(comp.rot)
    c, s = math.cos(rad), math.sin(rad)
    ax = comp.x + p.rx * c - p.ry * s
    ay = comp.y + p.rx * s + p.ry * c
    if abs(comp.rot % 180.0 - 90.0) < 1e-3:
        return ax, ay, p.h, p.w
    return ax, ay, p.w, p.h


# ---------------------------------------------------------------------------
# Clean Orthogonal Grid Router (0.15 mm grid, exact clearance enforcement)
# ---------------------------------------------------------------------------
def build_obstacle_grids(comps: List[CompDef], res: float = 0.15) -> Tuple[int, int, np.ndarray, np.ndarray, Dict[str, List[Tuple[CompDef, PadDef, float, float]]], Dict[str, int]]:
    nx = int(round(BOARD_W / res)) + 1
    ny = int(round(BOARD_H / res)) + 1
    # -1 = free, >=0 = pad net ID, -2 = hard keepout/board edge, -3 = multiple-net halo conflict
    grid_f = np.full((ny, nx), -1, dtype=np.int32)
    grid_b = np.full((ny, nx), -1, dtype=np.int32)

    margin = int(round(0.75 / res))
    grid_f[:margin, :] = -2
    grid_f[-margin:, :] = -2
    grid_f[:, :margin] = -2
    grid_f[:, -margin:] = -2
    grid_b[:margin, :] = -2
    grid_b[-margin:, :] = -2
    grid_b[:, :margin] = -2
    grid_b[:, -margin:] = -2

    # Antenna keepout (16x10 mm) strictly blocked on all layers
    kx0, ky0, kx1, ky1 = ANT_KEEPOUT
    ix0, iy0 = max(0, int(math.floor(kx0 / res))), max(0, int(math.floor(ky0 / res)))
    ix1, iy1 = min(nx - 1, int(math.ceil(kx1 / res))), min(ny - 1, int(math.ceil(ky1 / res)))
    grid_f[iy0:iy1 + 1, ix0:ix1 + 1] = -2
    grid_b[iy0:iy1 + 1, ix0:ix1 + 1] = -2

    net_list: List[str] = []
    net_to_id: Dict[str, int] = {}
    net_pads: Dict[str, List[Tuple[CompDef, PadDef, float, float]]] = {}

    # Pass 1: assign net IDs & reserve clearances conservatively; Pass 2: stamp actual pad copper
    # so pad centers are NEVER overwritten by a neighbor pad's clearance halo!
    for c in comps:
        for p in c.pads:
            ax, ay, pw, ph = pad_abs_xy(c, p)
            if p.net:
                net_pads.setdefault(p.net, []).append((c, p, ax, ay))
                if p.net not in net_to_id:
                    net_to_id[p.net] = len(net_list)
                    net_list.append(p.net)
                nid = net_to_id[p.net]
            else:
                nid = -2

            # Clearance halo = pad half-size + trace half-width + 0.16 mm
            clr = 0.20 if (pw > 0.35 and ph > 0.35) else 0.14
            x0 = max(0, int(math.floor((ax - pw / 2.0 - clr) / res)))
            x1 = min(nx - 1, int(math.ceil((ax + pw / 2.0 + clr) / res)))
            y0 = max(0, int(math.floor((ay - ph / 2.0 - clr) / res)))
            y1 = min(ny - 1, int(math.ceil((ay + ph / 2.0 + clr) / res)))
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    if grid_f[yy, xx] == -1:
                        grid_f[yy, xx] = nid
                    elif grid_f[yy, xx] not in (nid, -2):
                        grid_f[yy, xx] = -3
            if p.pad_type == "thru_hole":
                for yy in range(y0, y1 + 1):
                    for xx in range(x0, x1 + 1):
                        if grid_b[yy, xx] == -1:
                            grid_b[yy, xx] = nid
                        elif grid_b[yy, xx] not in (nid, -2):
                            grid_b[yy, xx] = -3

    # Pass 2: stamp exact pad copper over halos so every pad center is strictly owned by its net
    for c in comps:
        for p in c.pads:
            ax, ay, pw, ph = pad_abs_xy(c, p)
            nid = net_to_id[p.net] if p.net else -2
            x0 = max(0, int(math.floor((ax - pw / 2.0) / res)))
            x1 = min(nx - 1, int(math.ceil((ax + pw / 2.0) / res)))
            y0 = max(0, int(math.floor((ay - ph / 2.0) / res)))
            y1 = min(ny - 1, int(math.ceil((ay + ph / 2.0) / res)))
            grid_f[y0:y1 + 1, x0:x1 + 1] = nid
            if p.pad_type == "thru_hole":
                grid_b[y0:y1 + 1, x0:x1 + 1] = nid

    return nx, ny, grid_f, grid_b, net_pads, net_to_id


def route_all_nets(comps: List[CompDef], power_nets: set) -> Tuple[List[TraceSeg], List[ViaDef], List[str]]:
    res = 0.15
    nx, ny, pad_f, pad_b, net_pads, net_to_id = build_obstacle_grids(comps, res)
    occ_f = np.full((ny, nx), -1, dtype=np.int32)
    occ_b = np.full((ny, nx), -1, dtype=np.int32)
    via_occ = np.full((ny, nx), -1, dtype=np.int32)

    traces: List[TraceSeg] = []
    vias: List[ViaDef] = []
    unrouted: List[str] = []

    def is_free(layer: int, x: int, y: int, nid: int) -> bool:
        if x < 0 or x >= nx or y < 0 or y >= ny:
            return False
        pg = pad_f if layer == 0 else pad_b
        og = occ_f if layer == 0 else occ_b
        pv = pg[y, x]
        if pv != -1 and pv != nid:
            return False
        ov = og[y, x]
        if ov != -1 and ov != nid:
            return False
        return True

    def can_via(x: int, y: int, nid: int) -> bool:
        if not (is_free(0, x, y, nid) and is_free(1, x, y, nid)):
            return False
        buf = 2  # 0.30 mm buffer around via center -> 0.60 mm via pad + 0.15 mm gap
        for dy in range(-buf, buf + 1):
            for dx in range(-buf, buf + 1):
                xx, yy = x + dx, y + dy
                if xx < 0 or xx >= nx or yy < 0 or yy >= ny:
                    return False
                if pad_f[yy, xx] not in (-1, nid) or pad_b[yy, xx] not in (-1, nid):
                    return False
                if occ_f[yy, xx] not in (-1, nid) or occ_b[yy, xx] not in (-1, nid):
                    return False
                if via_occ[yy, xx] not in (-1, nid):
                    return False
        return True

    def mark_cell(layer: int, x: int, y: int, nid: int, radius: int = 2) -> None:
        og = occ_f if layer == 0 else occ_b
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                xx, yy = x + dx, y + dy
                if 0 <= xx < nx and 0 <= yy < ny:
                    if og[yy, xx] == -1:
                        og[yy, xx] = nid

    # Order nets: USB diff pair first, then VBUS/I2C, short signals, power rails
    priority_order = ["USB_DN", "USB_DP", "VBUS", "I2C_SDA", "I2C_SCL", "CHIP_EN", "BOOT_BTN"]
    all_signal_nets = [
        n for n, plist in net_pads.items()
        if len(plist) >= 2 and not n.startswith("NC_") and n != "GND" and n not in power_nets
    ]
    ordered_nets = [n for n in priority_order if n in all_signal_nets]
    remaining = sorted(
        [n for n in all_signal_nets if n not in ordered_nets],
        key=lambda n: len(net_pads[n]),
    )
    ordered_nets.extend(remaining)
    plane_nets = {"GND", "+3V3", "+5V", "VSYS"}
    for n in sorted(power_nets):
        if n not in plane_nets and n not in ordered_nets and len(net_pads.get(n, [])) >= 2:
            ordered_nets.append(n)

    # A* 2-layer point-to-point router with MST ordering (signals & local rails first so plane vias never trap QFN pins)
    for net in ordered_nets:
        nid = net_to_id[net]
        pts = [(ax, ay) for _, _, ax, ay in net_pads[net]]
        connected = [pts[0]]
        todo = pts[1:]
        edges = []
        while todo:
            best_d = 1e9
            best_p = None
            best_q = None
            for q in todo:
                for p in connected:
                    d = abs(p[0] - q[0]) + abs(p[1] - q[1])
                    if d < best_d:
                        best_d = d
                        best_p, best_q = p, q
            edges.append((best_p, best_q))
            connected.append(best_q)
            todo.remove(best_q)

        w_trace = 0.25 if net in power_nets else 0.20
        for p1, p2 in edges:
            sx, sy = int(round(p1[0] / res)), int(round(p1[1] / res))
            tx, ty = int(round(p2[0] / res)), int(round(p2[1] / res))
            if (sx, sy) == (tx, ty):
                continue

            pq = [(abs(tx - sx) + abs(ty - sy), 0.0, sx, sy, 0, -1)]
            best_g = {(sx, sy, 0): 0.0}
            parent: Dict[Tuple[int, int, int], Optional[Tuple[int, int, int]]] = {(sx, sy, 0): None}
            found = None
            iters = 0
            while pq and iters < 300000:
                iters += 1
                _, g, x, y, lyr, dprev = heapq.heappop(pq)
                if x == tx and y == ty and lyr == 0:
                    found = (x, y, lyr)
                    break
                if g > best_g.get((x, y, lyr), 1e18):
                    continue
                for di, (dx, dy) in enumerate([(1, 0), (-1, 0), (0, 1), (0, -1)]):
                    nx1, ny1 = x + dx, y + dy
                    if not is_free(lyr, nx1, ny1, nid):
                        continue
                    step_cost = 1.0
                    if lyr == 0 and di >= 2:
                        step_cost += 0.25
                    if lyr == 1 and di < 2:
                        step_cost += 0.25
                    if dprev != -1 and dprev != di:
                        step_cost += 0.4
                    ng = g + step_cost
                    st = (nx1, ny1, lyr)
                    if ng < best_g.get(st, 1e18):
                        best_g[st] = ng
                        parent[st] = (x, y, lyr)
                        h = 1.3 * (abs(tx - nx1) + abs(ty - ny1)) + (12.0 if lyr == 1 else 0.0)
                        heapq.heappush(pq, (ng + h, ng, nx1, ny1, lyr, di))
                nlyr = 1 - lyr
                if can_via(x, y, nid):
                    ng = g + 14.0
                    st = (x, y, nlyr)
                    if ng < best_g.get(st, 1e18):
                        best_g[st] = ng
                        parent[st] = (x, y, lyr)
                        h = 1.3 * (abs(tx - x) + abs(ty - y)) + (12.0 if nlyr == 1 else 0.0)
                        heapq.heappush(pq, (ng + h, ng, x, y, nlyr, -1))

            if found is None:
                unrouted.append(f"{net}@({p1[0]:.1f},{p1[1]:.1f})->({p2[0]:.1f},{p2[1]:.1f})")
                continue

            path: List[Tuple[int, int, int]] = []
            cur: Optional[Tuple[int, int, int]] = found
            while cur is not None:
                path.append(cur)
                cur = parent[cur]
            path.reverse()

            seg_start = path[0]
            for idx_p in range(1, len(path)):
                px, py, pl = path[idx_p - 1]
                cx, cy, cl = path[idx_p]
                mark_cell(cl, cx, cy, nid, 2)
                if cl != pl:
                    if (seg_start[0], seg_start[1]) != (px, py):
                        traces.append(TraceSeg(net, "F.Cu" if pl == 0 else "B.Cu",
                                               seg_start[0] * res, seg_start[1] * res,
                                               px * res, py * res, w_trace))
                    vias.append(ViaDef(net, cx * res, cy * res, 0.60, 0.30))
                    via_occ[max(0, cy-2):min(ny, cy+3), max(0, cx-2):min(nx, cx+3)] = nid
                    mark_cell(0, cx, cy, nid, 2)
                    mark_cell(1, cx, cy, nid, 2)
                    seg_start = (cx, cy, cl)
                else:
                    if idx_p + 1 < len(path):
                        nx_p, ny_p, nl_p = path[idx_p + 1]
                        if nl_p == cl and (nx_p - cx) * (cy - seg_start[1]) == (ny_p - cy) * (cx - seg_start[0]):
                            continue
                    if (seg_start[0], seg_start[1]) != (cx, cy):
                        traces.append(TraceSeg(net, "F.Cu" if cl == 0 else "B.Cu",
                                               seg_start[0] * res, seg_start[1] * res,
                                               cx * res, cy * res, w_trace))
                    seg_start = (cx, cy, cl)
            mark_cell(path[0][2], path[0][0], path[0][1], nid, 2)

    # Drop GND & Power Plane vias right beside SMD pads (connecting to In1.Cu/In2.Cu planes)
    for plane_net in ["+3V3", "+5V", "VSYS", "GND"]:
        nid = net_to_id.get(plane_net, -99)
        for comp, pad, ax, ay in net_pads.get(plane_net, []):
            if pad.pad_type == "thru_hole":
                continue
            gx0, gy0 = int(round(ax / res)), int(round(ay / res))
            placed = False
            # Fast BFS on F.Cu (up to 40 cells = 6 mm) to find nearest clear via spot!
            q_via = deque([(gx0, gy0)])
            seen_via = {(gx0, gy0)}
            par_via: Dict[Tuple[int, int], Optional[Tuple[int, int]]] = {(gx0, gy0): None}
            while q_via:
                cx, cy = q_via.popleft()
                if (cx, cy) != (gx0, gy0) and can_via(cx, cy, nid):
                    vx, vy = cx * res, cy * res
                    if not (ANT_KEEPOUT[0] <= vx <= ANT_KEEPOUT[2] and ANT_KEEPOUT[1] <= vy <= ANT_KEEPOUT[3]):
                        # Reconstruct path to via
                        vpath = []
                        cur_v: Optional[Tuple[int, int]] = (cx, cy)
                        while cur_v is not None:
                            vpath.append(cur_v)
                            cur_v = par_via[cur_v]
                        vpath.reverse()
                        s0 = vpath[0]
                        for k in range(1, len(vpath)):
                            vx1, vy1 = vpath[k]
                            mark_cell(0, vx1, vy1, nid, 2)
                            if k + 1 < len(vpath):
                                vx2, vy2 = vpath[k + 1]
                                if (vx2 - vx1) * (vy1 - s0[1]) == (vy2 - vy1) * (vx1 - s0[0]):
                                    continue
                            traces.append(TraceSeg(plane_net, "F.Cu", s0[0] * res, s0[1] * res, vx1 * res, vy1 * res, 0.25))
                            s0 = (vx1, vy1)
                        vias.append(ViaDef(plane_net, vx, vy, 0.60, 0.30))
                        via_occ[max(0, cy-2):min(ny, cy+3), max(0, cx-2):min(nx, cx+3)] = nid
                        mark_cell(0, cx, cy, nid, 2)
                        placed = True
                        break
                if abs(cx - gx0) + abs(cy - gy0) > 45:
                    continue
                for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
                    nx1, ny1 = cx + dx, cy + dy
                    if (nx1, ny1) not in seen_via and is_free(0, nx1, ny1, nid):
                        seen_via.add((nx1, ny1))
                        par_via[(nx1, ny1)] = (cx, cy)
                        q_via.append((nx1, ny1))
            if not placed:
                unrouted.append(f"{plane_net}@({comp.ref}.{pad.num})")

    return traces, vias, unrouted


# ---------------------------------------------------------------------------
# Board Definitions (Bundok & Kapatagan)
# ---------------------------------------------------------------------------
def build_shared_core(board_role: str) -> Tuple[List[CompDef], Dict[str, str]]:
    """Builds the shared 98x68 mm ESP32-S3 + Power + Load Switch core."""
    if board_role == "bundok":
        mcu_pins = {
            "EN": "CHIP_EN",
            "IO4": "NC_IO4",
            "IO5": "NC_IO5",
            "IO6": "ZMPT_ADC",
            "IO7": "MQ135_ADC",
            "IO16": "DHT22_DATA",
            "IO17": "NC_IO17",
            "IO18": "NC_IO18",
            "IO2": "PROX_WIND_SPD",
            "IO38": "PROX_D0",
            "IO39": "PROX_D1",
            "IO40": "PROX_D2",
            "IO41": "PROX_D3",
        }
    else:
        mcu_pins = {
            "EN": "CHIP_EN",
            "IO4": "PROX_RAIN_L",
            "IO5": "PROX_RAIN_R",
            "IO6": "NC_IO6",
            "IO7": "NC_IO7",
            "IO16": "NC_IO16",
            "IO17": "US_TRIG",
            "IO18": "US_ECHO",
            "IO2": "NC_IO2",
            "IO38": "NC_IO38",
            "IO39": "NC_IO39",
            "IO40": "NC_IO40",
            "IO41": "NC_IO41",
        }

    comps: List[CompDef] = []

    # 4 Mounting holes
    for idx, (mx, my) in enumerate(MOUNT_HOLES, start=1):
        comps.append(CompDef(f"H{idx}", "M3_Hole", "MountingHole:M3_3.2mm_Pad", "", mx, my, 0.0, fp_mount_hole(), "M3 chassis mounting", 20 + idx * 12, 20, "MECH"))

    # U1: ESP32-S3-MINI-1-N8 (Top Center, antenna zone Y=0..10 strictly clear)
    comps.append(CompDef("U1", "ESP32-S3-MINI-1-N8", "RF_Module:ESP32-S3-MINI-1", "C2913202", 49.0, 11.2, 0.0,
                         fp_esp32_s3_mini(mcu_pins), "Espressif ESP32-S3-MINI-1 8MB Flash", 150, 75, "MCU"))
    comps.append(CompDef("C1", "10uF", "Capacitor_SMD:C_0603_1608Metric", "C19702", 37.5, 11.5, 90.0, fp_0603("+3V3", "GND"), "MCU decoupling", 115, 50, "MCU"))
    comps.append(CompDef("C2", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 37.5, 16.0, 90.0, fp_0603("+3V3", "GND"), "MCU HF decoupling", 115, 62, "MCU"))
    comps.append(CompDef("R_EN", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 37.5, 20.5, 90.0, fp_0603("+3V3", "CHIP_EN"), "EN pull-up", 115, 75, "MCU"))
    comps.append(CompDef("C_EN", "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", 37.5, 24.5, 90.0, fp_0603("CHIP_EN", "GND"), "EN RC delay", 115, 88, "MCU"))

    # SW1 (BOOT/USER GPIO0) & D1 (Status LED GPIO21)
    comps.append(CompDef("SW1", "BOOT_BTN", "Button_Switch_SMD:SW_SPST_PTS645", "C318884", 62.5, 15.0, 90.0,
                         fp_tact_switch("BOOT_BTN", "GND"), "User / Boot button (GPIO0)", 190, 50, "MCU"))
    comps.append(CompDef("R_BOOT", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 62.5, 10.5, 0.0, fp_0603("+3V3", "BOOT_BTN"), "GPIO0 pull-up", 190, 62, "MCU"))
    comps.append(CompDef("D1", "GREEN_LED", "LED_SMD:LED_0603_1608Metric", "C72043", 62.5, 20.5, 0.0, fp_0603("LED_A", "GND"), "Heartbeat status LED", 190, 75, "MCU"))
    comps.append(CompDef("R_LED", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", 57.5, 23.0, 0.0, fp_0603("STATUS_LED", "LED_A"), "LED current limit", 190, 88, "MCU"))

    # USB-C + ESD + CC Resistors (Left edge)
    comps.append(CompDef("J1", "USB_C_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105", "C2765186", 4.5, 34.0, 0.0,
                         fp_usbc({"CC1": "USB_CC1", "CC2": "USB_CC2", "DP": "USB_DP_CON", "DN": "USB_DN_CON"}),
                         "USB Type-C 16-pin native USB", 30, 50, "POWER"))
    comps.append(CompDef("R_CC1", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 11.5, 30.0, 0.0, fp_0603("USB_CC1", "GND"), "USB-C CC1 pulldown", 50, 42, "POWER"))
    comps.append(CompDef("R_CC2", "5.1k", "Resistor_SMD:R_0603_1608Metric", "C23186", 11.5, 38.0, 0.0, fp_0603("USB_CC2", "GND"), "USB-C CC2 pulldown", 50, 52, "POWER"))
    comps.append(CompDef("U2", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "C7519", 15.0, 34.0, 0.0,
                         fp_sot23_6(["USB_DP_CON", "GND", "USB_DN_CON", "USB_DN", "VBUS", "USB_DP"]),
                         "USB ESD protection", 70, 50, "POWER"))
    comps.append(CompDef("R_DP", "22R", "Resistor_SMD:R_0603_1608Metric", "C23345", 20.5, 31.5, 0.0, fp_0603("USB_DP_CON", "USB_DP"), "USB D+ damping", 90, 42, "POWER"))
    comps.append(CompDef("R_DN", "22R", "Resistor_SMD:R_0603_1608Metric", "C23345", 20.5, 35.0, 0.0, fp_0603("USB_DN_CON", "USB_DN"), "USB D- damping", 90, 52, "POWER"))

    # Solar & Battery Ports (Left Edge)
    comps.append(CompDef("J3", "SOLAR_5V_IN", "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "C131337", 9.0, 16.0, 0.0,
                         fp_jst_ph_2("SOLAR_RAW", "GND"), "5-6V Solar Panel JST-PH", 30, 85, "POWER"))
    comps.append(CompDef("D_SOL", "SS34", "Diode_SMD:D_SMA", "C8678", 15.5, 14.5, 0.0, fp_sma("SOLAR_PROT", "SOLAR_RAW"), "Solar reverse blocking Schottky", 55, 85, "POWER"))
    comps.append(CompDef("D_TVS", "SMBJ6.0A", "Diode_SMD:D_SMA", "C17347", 15.5, 20.5, 0.0, fp_sma("SOLAR_PROT", "GND"), "Solar OVP TVS clamp", 75, 85, "POWER"))
    comps.append(CompDef("J2", "BAT_18650", "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "C131337", 9.0, 52.0, 0.0,
                         fp_jst_ph_2("VBAT", "GND"), "Protected 18650 Li-ion JST-PH", 30, 120, "POWER"))

    # Battery Voltage Divider (GPIO1 ADC1)
    comps.append(CompDef("R_BAT1", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 15.5, 50.0, 0.0, fp_0603("VBAT", "BAT_ADC"), "Battery divider top", 55, 120, "POWER"))
    comps.append(CompDef("R_BAT2", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 15.5, 54.0, 0.0, fp_0603("BAT_ADC", "GND"), "Battery divider bottom", 55, 132, "POWER"))
    comps.append(CompDef("C_BAT", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 20.5, 54.0, 90.0, fp_0603("BAT_ADC", "GND"), "ADC noise filter", 75, 132, "POWER"))

    # U3: BQ24074RGTR Power-Path Charger (16-pin QFN)
    bq_nets = [
        "VBUS", "VBUS", "CHG_EN1", "CHG_EN2",
        "SOLAR_PROT", "VSYS", "VSYS", "GND",
        "GND", "VBAT", "VBAT", "GND",
        "CHG_STAT", "CHG_PG", "ISET", "TS_PIN",
    ]
    comps.append(CompDef("U3", "BQ24074RGTR", "Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm", "C138370", 28.0, 21.5, 0.0,
                         fp_qfn_simple(4, 0.60, 1.95, bq_nets, "GND"), "Power-path Li-ion solar/USB charger", 95, 105, "POWER"))
    comps.append(CompDef("C_CHG1", "4.7uF", "Capacitor_SMD:C_0805_2012Metric", "C1779", 21.5, 20.5, 90.0, fp_0805("VBUS", "GND"), "Charger USB input cap", 75, 105, "POWER"))
    comps.append(CompDef("C_CHG2", "4.7uF", "Capacitor_SMD:C_0805_2012Metric", "C1779", 33.5, 16.0, 0.0, fp_0805("VSYS", "GND"), "Charger VSYS cap", 115, 105, "POWER"))
    comps.append(CompDef("R_ISET", "1.1k", "Resistor_SMD:R_0603_1608Metric", "C21191", 33.5, 26.5, 0.0, fp_0603("ISET", "GND"), "BQ24074 charge current set", 115, 118, "POWER"))
    comps.append(CompDef("R_TS", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 23.0, 15.0, 0.0, fp_0603("TS_PIN", "GND"), "BQ24074 TS bias", 75, 118, "POWER"))
    comps.append(CompDef("R_EN1", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 28.5, 14.5, 0.0, fp_0603("CHG_EN1", "GND"), "Current limit EN1", 95, 128, "POWER"))
    comps.append(CompDef("R_EN2", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 23.5, 26.5, 0.0, fp_0603("CHG_EN2", "VBUS"), "Current limit EN2", 95, 138, "POWER"))

    # U4: TPS63802DLAR 3.3V Buck-Boost (represented cleanly as 6-pin functional power block + L1)
    comps.append(CompDef("U4", "TPS63802DLAR", "Package_DFN_QFN:VSON-10_3x2mm_P0.5mm", "C2651789", 26.5, 40.5, 0.0,
                         fp_sot23_6(["VSYS", "GND", "SW_3V3_A", "SW_3V3_B", "+3V3", "VSYS"]),
                         "3.3V 2A Buck-Boost converter", 95, 160, "POWER"))
    comps.append(CompDef("L1", "1.5uH_3A", "Inductor_SMD:L_1210_3225Metric", "C167220", 32.0, 40.5, 90.0, fp_inductor_3x3("SW_3V3_A", "SW_3V3_B"), "3.3V buck-boost inductor", 115, 160, "POWER"))
    comps.append(CompDef("C_3V3_IN", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", 21.0, 40.5, 90.0, fp_0805("VSYS", "GND"), "3.3V input bulk", 75, 160, "POWER"))
    comps.append(CompDef("C_3V3_OUT", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", 26.5, 45.5, 0.0, fp_0805("+3V3", "GND"), "3.3V output bulk", 135, 160, "POWER"))

    # U5: TPS61023DRLR 5.0V Boost (with EN_5V_BOOST GPIO13 + 100k pulldown)
    comps.append(CompDef("U5", "TPS61023DRLR", "Package_TO_SOT_SMD:SOT-563", "C508532", 26.5, 54.0, 0.0,
                         fp_sot23_6(["SW_5V", "GND", "EN_5V_BOOST", "FB_5V", "+5V", "VSYS"]),
                         "5.0V 600mA+ Boost converter", 95, 195, "POWER"))
    comps.append(CompDef("L2", "1.0uH_3A", "Inductor_SMD:L_1210_3225Metric", "C104431", 32.0, 54.0, 90.0, fp_inductor_3x3("VSYS", "SW_5V"), "5V boost inductor", 115, 195, "POWER"))
    comps.append(CompDef("R_EN5V_PD", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 26.5, 49.5, 0.0, fp_0603("EN_5V_BOOST", "GND"), "5V boost OFF at reset", 75, 195, "POWER"))
    comps.append(CompDef("R_FB5V1", "732k", "Resistor_SMD:R_0603_1608Metric", "C25828", 32.0, 49.5, 0.0, fp_0603("+5V", "FB_5V"), "5V FB top", 135, 195, "POWER"))
    comps.append(CompDef("R_FB5V2", "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", 32.0, 58.5, 0.0, fp_0603("FB_5V", "GND"), "5V FB bottom", 135, 206, "POWER"))
    comps.append(CompDef("C_5V_OUT", "22uF", "Capacitor_SMD:C_0805_2012Metric", "C45783", 26.5, 59.5, 0.0, fp_0805("+5V", "GND"), "5V boost output cap", 155, 195, "POWER"))

    # 3x TPS22918DBVR High-Side Load Switches (U6 SW_PROX, U7 SW_A, U8 SW_B)
    # NO Halo Load Switch & NO Level Shifter!
    sw_specs = [
        ("U6", "SW_PROX", "+3V3", "+3V3_PROX", "EN_SW_PROX", 44.0, 36.0, "R_SWPROX_PD", "C_SWPROX"),
        ("U7", "SW_A", "+5V", "+5V_SWA", "EN_SW_A", 44.0, 47.0, "R_SWA_PD", "C_SWA"),
        ("U8", "SW_B", "+5V", "+5V_SWB", "EN_SW_B", 44.0, 58.0, "R_SWB_PD", "C_SWB"),
    ]
    for idx, (ref, label, vin, vout, en_net, sx, sy, rpd, cap) in enumerate(sw_specs):
        comps.append(CompDef(ref, "TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6", "C134059", sx, sy, 0.0,
                             fp_sot23_6([vin, "GND", en_net, vout, vout, vin]),
                             f"Load switch {label}", 165, 120 + idx * 32, "SWITCH"))
        comps.append(CompDef(rpd, "100k", "Resistor_SMD:R_0603_1608Metric", "C25803", sx - 5.0, sy, 90.0,
                             fp_0603(en_net, "GND"), f"{label} OFF at reset", 145, 120 + idx * 32, "SWITCH"))
        comps.append(CompDef(cap, "1uF", "Capacitor_SMD:C_0603_1608Metric", "C15849", sx + 5.0, sy, 90.0,
                             fp_0603(vout, "GND"), f"{label} output cap", 185, 120 + idx * 32, "SWITCH"))

    # Shared I2C Pull-Ups (4.7 kOhm)
    comps.append(CompDef("R_SDA", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 56.0, 32.0, 0.0, fp_0603("+3V3", "I2C_SDA"), "I2C SDA pull-up", 165, 92, "BUS"))
    comps.append(CompDef("R_SCL", "4.7k", "Resistor_SMD:R_0603_1608Metric", "C23162", 56.0, 36.0, 0.0, fp_0603("+3V3", "I2C_SCL"), "I2C SCL pull-up", 185, 92, "BUS"))

    # Engineering Test Points (including freed GPIO11 & GPIO12!)
    tps = [
        ("TP_3V3", "+3V3", 55.0, 44.0),
        ("TP_5V", "+5V", 55.0, 48.0),
        ("TP_VSYS", "VSYS", 55.0, 52.0),
        ("TP_GND", "GND", 55.0, 56.0),
        ("TP_SDA", "I2C_SDA", 55.0, 60.0),
        ("TP_SCL", "I2C_SCL", 60.0, 60.0),
        ("TP_IO11", "SPARE_IO11", 60.0, 52.0),
        ("TP_IO12", "SPARE_IO12", 60.0, 56.0),
    ]
    for tp_ref, net, tpx, tpy in tps:
        comps.append(CompDef(tp_ref, net, "TestPoint:TestPoint_Pad_D1.5mm", "", tpx, tpy, 0.0,
                             fp_test_pad(net), f"Test pad {net}", 195, 190, "TP"))

    return comps, mcu_pins


def build_bundok_board() -> Tuple[List[CompDef], set]:
    comps, _ = build_shared_core("bundok")

    # J4: 8-pin JST-SH IR Proximity Wind Head (1x Speed + 4x Gray-code Direction)
    comps.append(CompDef("J4", "JST_SH_8P_PROX_WIND", "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal", "C160408",
                         90.0, 18.0, 0.0,
                         fp_jst_sh(8, ["+3V3_PROX", "GND", "PROX_SPD_IN", "PROX_D0_IN", "PROX_D1_IN", "PROX_D2_IN", "PROX_D3_IN", "GND"]),
                         "5x TCRT5000 IR Proximity Wind Head", 240, 45, "SENSORS"))

    # 5x RC glitch filters (1k + 10nF) for wind proximity sensors
    wind_rc = [
        ("PROX_SPD_IN", "PROX_WIND_SPD", 76.0, 12.0, "SPD"),
        ("PROX_D0_IN", "PROX_D0", 76.0, 16.0, "D0"),
        ("PROX_D1_IN", "PROX_D1", 76.0, 20.0, "D1"),
        ("PROX_D2_IN", "PROX_D2", 76.0, 24.0, "D2"),
        ("PROX_D3_IN", "PROX_D3", 76.0, 28.0, "D3"),
    ]
    for idx, (nin, nout, rx, ry, tag) in enumerate(wind_rc):
        comps.append(CompDef(f"R_W{tag}", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", rx, ry, 0.0,
                             fp_0603(nin, nout), f"Wind {tag} series resistor", 215, 36 + idx * 9, "SENSORS"))
        comps.append(CompDef(f"C_W{tag}", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112", rx - 6.0, ry, 0.0,
                             fp_0603(nout, "GND"), f"Wind {tag} RC filter", 227, 36 + idx * 9, "SENSORS"))

    # J5: 4-pin JST-SH BMP280 I2C (Bundok)
    comps.append(CompDef("J5", "JST_SH_4P_BMP280", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 31.0, 0.0,
                         fp_jst_sh(4, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"]),
                         "Bosch BMP280 Pressure/Temp (I2C 0x76)", 240, 95, "SENSORS"))

    # J6: 4-pin JST-SH BH1750 I2C (Light context)
    comps.append(CompDef("J6", "JST_SH_4P_BH1750", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 39.0, 0.0,
                         fp_jst_sh(4, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"]),
                         "BH1750 Ambient Lux Sensor (I2C 0x23)", 240, 120, "SENSORS"))

    # J7: 3-pin JST-SH DHT22 + 10k pull-up
    comps.append(CompDef("J7", "JST_SH_3P_DHT22", "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", "C160403",
                         90.0, 46.5, 0.0,
                         fp_jst_sh(3, ["+3V3", "DHT22_DATA", "GND"]),
                         "DHT22 Coast Humidity/Temp", 240, 145, "SENSORS"))
    comps.append(CompDef("R_DHT", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 78.0, 46.5, 0.0,
                         fp_0603("+3V3", "DHT22_DATA"), "DHT22 data pull-up", 222, 145, "SENSORS"))

    # J8: 3-pin JST-SH MQ135 (+5V_SWB + divider 10k/15k + clamp BAT54S -> GPIO7)
    comps.append(CompDef("J8", "JST_SH_3P_MQ135", "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", "C160403",
                         90.0, 53.5, 0.0,
                         fp_jst_sh(3, ["+5V_SWB", "GND", "MQ135_RAW"]),
                         "MQ135 Air Index (+5V_SWB)", 240, 170, "SENSORS"))
    comps.append(CompDef("R_MQ1", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 80.0, 52.5, 0.0, fp_0603("MQ135_RAW", "MQ135_ADC"), "MQ135 divider top", 215, 170, "SENSORS"))
    comps.append(CompDef("R_MQ2", "15k", "Resistor_SMD:R_0603_1608Metric", "C22809", 74.0, 52.5, 0.0, fp_0603("MQ135_ADC", "GND"), "MQ135 divider bottom", 215, 178, "SENSORS"))
    comps.append(CompDef("C_MQ", "100nF", "Capacitor_SMD:C_0603_1608Metric", "C14663", 68.5, 52.5, 90.0, fp_0603("MQ135_ADC", "GND"), "MQ135 ADC cap", 227, 178, "SENSORS"))
    comps.append(CompDef("D_MQ", "BAT54S", "Package_TO_SOT_SMD:SOT-23", "C37704", 68.5, 47.0, 0.0, fp_sot23_3(("GND", "+3V3", "MQ135_ADC")), "MQ135 3.3V clamp", 227, 165, "SENSORS"))

    # J9: 3-pin JST-SH ZMPT101B (+5V_SWA + divider 10k/15k + 10nF + BAT54S -> GPIO6)
    comps.append(CompDef("J9", "JST_SH_3P_ZMPT101B", "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal", "C160403",
                         90.0, 60.5, 0.0,
                         fp_jst_sh(3, ["+5V_SWA", "GND", "ZMPT_RAW"]),
                         "ZMPT101B Low-Voltage AC Rig", 240, 200, "SENSORS"))
    comps.append(CompDef("R_ZM1", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 80.0, 60.5, 0.0, fp_0603("ZMPT_RAW", "ZMPT_ADC"), "ZMPT divider top", 215, 200, "SENSORS"))
    comps.append(CompDef("R_ZM2", "15k", "Resistor_SMD:R_0603_1608Metric", "C22809", 74.0, 60.5, 0.0, fp_0603("ZMPT_ADC", "GND"), "ZMPT divider bottom", 215, 208, "SENSORS"))
    comps.append(CompDef("C_ZM", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112", 68.5, 60.5, 90.0, fp_0603("ZMPT_ADC", "GND"), "ZMPT anti-alias cap", 227, 208, "SENSORS"))
    comps.append(CompDef("D_ZM", "BAT54S", "Package_TO_SOT_SMD:SOT-23", "C37704", 68.5, 56.0, 0.0, fp_sot23_3(("GND", "+3V3", "ZMPT_ADC")), "ZMPT 3.3V clamp", 227, 195, "SENSORS"))

    power_nets = {"VBUS", "SOLAR_RAW", "SOLAR_PROT", "VBAT", "VSYS", "+3V3", "+5V", "+3V3_PROX", "+5V_SWA", "+5V_SWB"}
    return comps, power_nets


def build_kapatagan_board() -> Tuple[List[CompDef], set]:
    comps, _ = build_shared_core("kapatagan")

    # J4: 4-pin JST-SH Dual IR Proximity Tipping Bucket (+3V3_PROX, GND, PROX_RAIN_L, PROX_RAIN_R)
    comps.append(CompDef("J4", "JST_SH_4P_PROX_RAIN", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 16.0, 0.0,
                         fp_jst_sh(4, ["+3V3_PROX", "GND", "PROX_RL_IN", "PROX_RR_IN"]),
                         "Dual TCRT5000 Tipping Bucket Proximity Cartridge", 240, 48, "SENSORS"))
    for idx, (nin, nout, rx, ry, tag) in enumerate([
        ("PROX_RL_IN", "PROX_RAIN_L", 77.0, 14.0, "RL"),
        ("PROX_RR_IN", "PROX_RAIN_R", 77.0, 19.0, "RR"),
    ]):
        comps.append(CompDef(f"R_{tag}", "1k", "Resistor_SMD:R_0603_1608Metric", "C21190", rx, ry, 0.0,
                             fp_0603(nin, nout), f"Bucket {tag} series resistor", 215, 44 + idx * 12, "SENSORS"))
        comps.append(CompDef(f"C_{tag}", "10nF", "Capacitor_SMD:C_0603_1608Metric", "C57112", rx - 6.0, ry, 0.0,
                             fp_0603(nout, "GND"), f"Bucket {tag} RC filter", 227, 44 + idx * 12, "SENSORS"))

    # J5: 4-pin JST-SH BMP280 I2C (Kapatagan — NEW in v3!)
    comps.append(CompDef("J5", "JST_SH_4P_BMP280", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 27.0, 0.0,
                         fp_jst_sh(4, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"]),
                         "Bosch BMP280 Local Pressure/Temp (I2C 0x76)", 240, 90, "SENSORS"))

    # J6: 4-pin JST-SH JSN-SR04T Waterproof Ultrasonic (+5V_SWA, GND, TRIG, ECHO divider)
    comps.append(CompDef("J6", "JST_SH_4P_ULTRASONIC", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 38.0, 0.0,
                         fp_jst_sh(4, ["+5V_SWA", "GND", "US_TRIG", "US_ECHO_RAW"]),
                         "Ilog JSN-SR04T River Ultrasonic (+5V_SWA)", 240, 128, "SENSORS"))
    comps.append(CompDef("R_ECHO1", "10k", "Resistor_SMD:R_0603_1608Metric", "C25804", 79.0, 38.0, 0.0,
                         fp_0603("US_ECHO_RAW", "US_ECHO"), "Echo 5V->3.2V divider top", 215, 128, "SENSORS"))
    comps.append(CompDef("R_ECHO2", "18k", "Resistor_SMD:R_0603_1608Metric", "C25808", 73.0, 38.0, 0.0,
                         fp_0603("US_ECHO", "GND"), "Echo 5V->3.2V divider bottom", 215, 138, "SENSORS"))
    comps.append(CompDef("D_ECHO", "BAT54S", "Package_TO_SOT_SMD:SOT-23", "C37704", 68.0, 33.5, 0.0,
                         fp_sot23_3(("GND", "+3V3", "US_ECHO")), "Ultrasonic ECHO 3.3V clamp", 227, 138, "SENSORS"))

    # J7: 2-pin JST-PH Heavy 5V Eye Camera Power (+5V_SWB, GND) + 470 uF Bulk Cap
    comps.append(CompDef("J7", "JST_PH_2P_EYE_CAM", "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "C131337",
                         89.0, 52.0, 0.0,
                         fp_jst_ph_2("+5V_SWB", "GND"), "Eye ESP32-CAM Switched 5V Port", 240, 172, "SENSORS"))
    comps.append(CompDef("C_BULK", "470uF_10V", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "C134901",
                         78.0, 52.0, 0.0,
                         fp_radial_cap("+5V_SWB", "GND"), "470uF Eye Camera anti-brownout bulk cap", 215, 172, "SENSORS"))
    comps.append(CompDef("C_CAM_HF", "10uF", "Capacitor_SMD:C_0805_2012Metric", "C15850",
                         71.0, 52.0, 90.0,
                         fp_0805("+5V_SWB", "GND"), "Eye Camera HF decoupling", 227, 184, "SENSORS"))

    # J8: 4-pin JST-SH I2C Expansion / Debug Port
    comps.append(CompDef("J8", "JST_SH_4P_I2C_AUX", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "C160404",
                         90.0, 61.5, 0.0,
                         fp_jst_sh(4, ["+3V3", "GND", "I2C_SDA", "I2C_SCL"]),
                         "Auxiliary I2C Expansion Port", 240, 206, "SENSORS"))

    power_nets = {"VBUS", "SOLAR_RAW", "SOLAR_PROT", "VBAT", "VSYS", "+3V3", "+5V", "+3V3_PROX", "+5V_SWA", "+5V_SWB"}
    return comps, power_nets


# ---------------------------------------------------------------------------
# KiCad 8 Project / Schematic / PCB Writers
# ---------------------------------------------------------------------------
def write_kicad_pro(out_dir: str, name: str) -> None:
    pro = {
        "board": {"design_settings": {"defaults": {"board_outline_line_width": 0.1, "copper_line_width": 0.25}}},
        "meta": {"filename": f"{name}.kicad_pro", "version": 1},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.6, "via_drill": 0.3}]},
        "sheets": [["root", f"{name}.kicad_sch"]],
    }
    with open(os.path.join(out_dir, f"{name}.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)


def write_kicad_sch(out_dir: str, name: str, title: str, comps: List[CompDef]) -> None:
    lines = [
        "(kicad_sch",
        "  (version 20231120)",
        '  (generator "batangan_grid_v3_gen")',
        '  (generator_version "3.0")',
        f'  (uuid "00000000-0000-4000-8000-{abs(hash(name)) % 10**12:012d}")',
        '  (paper "A3")',
        "  (title_block",
        f'    (title "{title}")',
        '    (date "2026-12-03")',
        '    (rev "v3.0")',
        '    (company "Batangan Grid")',
        '    (comment 1 "Halo-Free Design | 158x90x60 mm IP65 Junction Box Fit")',
        '    (comment 2 "Dual BMP280 + 100% IR Proximity Sensing")',
        "  )",
        "  (lib_symbols",
        '    (symbol "Device:Generic_Block" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)',
        '      (property "Reference" "U" (at 0 2.54 0) (effects (font (size 1.27 1.27))))',
        '      (property "Value" "VAL" (at 0 -2.54 0) (effects (font (size 1.27 1.27))))',
        '      (symbol "Generic_Block_0_1"',
        '        (rectangle (start -5.08 -2.54) (end 5.08 2.54) (stroke (width 0.254) (type default)) (fill (type background)))',
        "      )",
        '      (symbol "Generic_Block_1_1"',
        '        (pin passive line (at -7.62 0 0) (length 2.54) (name "1" (effects (font (size 1.0 1.0)))) (number "1" (effects (font (size 1.0 1.0)))))',
        '        (pin passive line (at 7.62 0 180) (length 2.54) (name "2" (effects (font (size 1.0 1.0)))) (number "2" (effects (font (size 1.0 1.0)))))',
        "      )",
        "    )",
        "  )",
    ]
    for idx, c in enumerate(comps):
        sx = round(c.sch_x if c.sch_x else (20 + (idx % 6) * 42), 2)
        sy = round(c.sch_y if c.sch_y else (35 + (idx // 6) * 26), 2)
        uid = f"11111111-0000-4000-8000-{idx:012d}"
        lines.extend([
            f'  (symbol (lib_id "Device:Generic_Block") (at {sx} {sy} 0) (unit 1)',
            "    (in_bom yes) (on_board yes) (dnp no)",
            f'    (uuid "{uid}")',
            f'    (property "Reference" "{c.ref}" (at {sx} {sy-4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Value" "{c.value}" (at {sx} {sy+4.0:.2f} 0) (effects (font (size 1.27 1.27))))',
            f'    (property "Footprint" "{c.footprint}" (at {sx} {sy} 0) (effects (font (size 1.0 1.0)) hide))',
            f'    (property "LCSC" "{c.lcsc}" (at {sx} {sy} 0) (effects (font (size 1.0 1.0)) hide))',
            "  )",
        ])
        # Emit wire stub + net label per unique non-NC pad net around the symbol
        seen_nets = []
        for p in c.pads:
            if p.net and not p.net.startswith("NC_") and p.net not in seen_nets:
                seen_nets.append(p.net)
        for pi, net in enumerate(seen_nets[:6]):
            side = -1 if pi % 2 == 0 else 1
            wy = round(sy - 2.0 + (pi // 2) * 2.0, 2)
            wx1 = round(sx + side * 7.62, 2)
            wx2 = round(sx + side * 12.70, 2)
            ang = 180 if side < 0 else 0
            lines.append(f'  (wire (pts (xy {wx1} {wy}) (xy {wx2} {wy})) (stroke (width 0) (type default)) (uuid "22222222-{idx:04d}-4000-8000-{pi:012d}"))')
            lines.append(f'  (label "{net}" (at {wx2} {wy} {ang}) (fields_autoplaced) (effects (font (size 0.9 0.9))) (uuid "33333333-{idx:04d}-4000-8000-{pi:012d}"))')

    lines.append(")")
    with open(os.path.join(out_dir, f"{name}.kicad_sch"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def rounded_rect_poly(w: float, h: float, r: float, segs: int = 8) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    corners = [
        (w - r, r, -math.pi / 2, 0.0),
        (w - r, h - r, 0.0, math.pi / 2),
        (r, h - r, math.pi / 2, math.pi),
        (r, r, math.pi, 3 * math.pi / 2),
    ]
    for cx, cy, a0, a1 in corners:
        for k in range(segs + 1):
            a = a0 + (a1 - a0) * k / segs
            pts.append((round(cx + r * math.cos(a), 4), round(cy + r * math.sin(a), 4)))
    return pts


def write_kicad_pcb(
    out_dir: str,
    name: str,
    comps: List[CompDef],
    traces: List[TraceSeg],
    vias: List[ViaDef],
    net_to_id: Dict[str, int],
) -> None:
    lines = [
        "(kicad_pcb",
        "  (version 20240108)",
        '  (generator "batangan_grid_v3_pcbgen")',
        '  (generator_version "3.0")',
        "  (general (thickness 1.6) (legacy_teardrops no))",
        '  (paper "A4")',
        "  (layers",
        '    (0 "F.Cu" signal)',
        '    (1 "In1.Cu" power "GND")',
        '    (2 "In2.Cu" power "PWR")',
        '    (31 "B.Cu" signal)',
        '    (36 "B.SilkS" user "B.Silkscreen")',
        '    (37 "F.SilkS" user "F.Silkscreen")',
        '    (38 "B.Mask" user)',
        '    (39 "F.Mask" user)',
        '    (44 "Edge.Cuts" user)',
        '    (46 "B.CrtYd" user "B.Courtyard")',
        '    (47 "F.CrtYd" user "F.Courtyard")',
        "  )",
        "  (setup (pad_to_mask_clearance 0.05) (allow_soldermask_bridges_in_footprints no))",
        '  (net 0 "")',
    ]

    # Nets
    sorted_nets = sorted(net_to_id.items(), key=lambda kv: kv[1])
    for net_name, nid in sorted_nets:
        lines.append(f'  (net {nid + 1} "{net_name}")')

    # Edge.Cuts rounded rectangle outline
    outline_pts = rounded_rect_poly(BOARD_W, BOARD_H, BOARD_R, segs=6)
    for i in range(len(outline_pts)):
        x1, y1 = outline_pts[i]
        x2, y2 = outline_pts[(i + 1) % len(outline_pts)]
        lines.append(f'  (gr_line (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))')

    # Silkscreen title & antenna keepout label
    lines.append(f'  (gr_text "BATANGAN GRID {name.upper()} v3.0" (at 49.0 64.5 0) (layer "F.SilkS") (effects (font (size 1.4 1.4) (thickness 0.2))))')
    lines.append(f'  (gr_text "ANTENNA KEEPOUT (NO COPPER)" (at 49.0 4.5 0) (layer "F.SilkS") (effects (font (size 0.9 0.9) (thickness 0.15))))')

    # Footprints
    for c in comps:
        lines.extend([
            f'  (footprint "{c.footprint}" (layer "F.Cu")',
            f'    (at {c.x:.3f} {c.y:.3f} {c.rot:.1f})',
            f'    (property "Reference" "{c.ref}" (at 0 -2.2 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.15))))',
            f'    (property "Value" "{c.value}" (at 0 2.2 0) (layer "F.Fab") (effects (font (size 0.7 0.7) (thickness 0.12))))',
        ])
        for p in c.pads:
            nid = net_to_id[p.net] + 1 if p.net in net_to_id else 0
            net_str = f'(net {nid} "{p.net}")' if nid > 0 else '(net 0 "")'
            if p.pad_type == "thru_hole":
                lines.append(f'    (pad "{p.num}" thru_hole {p.shape} (at {p.rx:.3f} {p.ry:.3f}) (size {p.w:.3f} {p.h:.3f}) (drill {p.drill:.3f}) (layers "*.Cu" "*.Mask") {net_str})')
            else:
                lines.append(f'    (pad "{p.num}" smd {p.shape} (at {p.rx:.3f} {p.ry:.3f}) (size {p.w:.3f} {p.h:.3f}) (layers "F.Cu" "F.Mask" "F.Paste") (roundrect_rratio 0.2) {net_str})')
        lines.append("  )")

    # Routed segments
    for t in traces:
        nid = net_to_id.get(t.net, -1) + 1
        lines.append(f'  (segment (start {t.x1:.3f} {t.y1:.3f}) (end {t.x2:.3f} {t.y2:.3f}) (width {t.width:.3f}) (layer "{t.layer}") (net {nid}))')

    # Vias
    for v in vias:
        nid = net_to_id.get(v.net, -1) + 1
        lines.append(f'  (via (at {v.x:.3f} {v.y:.3f}) (size {v.size:.3f}) (drill {v.drill:.3f}) (layers "F.Cu" "B.Cu") (net {nid}))')

    # Antenna Keepout Zone (Rule area across all 4 copper layers)
    kx0, ky0, kx1, ky1 = ANT_KEEPOUT
    lines.extend([
        '  (zone (net 0) (net_name "") (layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")',
        '    (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints allowed))',
        f'    (polygon (pts (xy {kx0} {ky0}) (xy {kx1} {ky0}) (xy {kx1} {ky1}) (xy {kx0} {ky1})))',
        "  )",
    ])

    # In1.Cu Solid GND Pour with notch around Antenna Keepout
    gnd_id = net_to_id.get("GND", -1) + 1
    pour_pts = [
        (0.5, 0.5), (kx0 - 0.5, 0.5), (kx0 - 0.5, ky1 + 0.5),
        (kx1 + 0.5, ky1 + 0.5), (kx1 + 0.5, 0.5), (BOARD_W - 0.5, 0.5),
        (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5),
    ]
    pts_str = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in pour_pts)
    lines.extend([
        f'  (zone (net {gnd_id}) (net_name "GND") (layer "In1.Cu")',
        '    (connect_pads (clearance 0.25)) (min_thickness 0.25)',
        f'    (polygon (pts {pts_str}))',
        f'    (filled_polygon (layer "In1.Cu") (pts {pts_str}))',
        "  )",
    ])

    # In2.Cu Split Power Zones (+3V3 left/center, +5V bottom-right, VSYS left-mid)
    pwr_regions = [
        ("+3V3", [(0.8, 10.8), (kx0 - 0.5, 10.8), (kx1 + 0.5, 10.8), (BOARD_W - 0.8, 10.8), (BOARD_W - 0.8, 43.0), (0.8, 43.0)]),
        ("+5V", [(22.0, 44.0), (BOARD_W - 0.8, 44.0), (BOARD_W - 0.8, BOARD_H - 0.8), (22.0, BOARD_H - 0.8)]),
        ("VSYS", [(0.8, 44.0), (21.5, 44.0), (21.5, BOARD_H - 0.8), (0.8, BOARD_H - 0.8)]),
    ]
    for pnet, rpts in pwr_regions:
        pid = net_to_id.get(pnet, -1) + 1
        r_str = " ".join(f"(xy {x:.2f} {y:.2f})" for x, y in rpts)
        lines.extend([
            f'  (zone (net {pid}) (net_name "{pnet}") (layer "In2.Cu")',
            '    (connect_pads (clearance 0.25)) (min_thickness 0.25)',
            f'    (polygon (pts {r_str}))',
            f'    (filled_polygon (layer "In2.Cu") (pts {r_str}))',
            "  )",
        ])

    lines.append(")")
    with open(os.path.join(out_dir, f"{name}.kicad_pcb"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# Manufacturing Export: RS-274X Gerbers, Excellon DRL, ZIP, BOM, CPL
# ---------------------------------------------------------------------------
def _fmt_coord(val_mm: float) -> str:
    return f"{int(round(val_mm * 10000)):07d}"


def write_gerbers_and_drills(mfg_dir: str, name: str, comps: List[CompDef], traces: List[TraceSeg], vias: List[ViaDef]) -> None:
    os.makedirs(mfg_dir, exist_ok=True)
    generated_files: List[str] = []

    def write_gerber(fname: str, draw_fn) -> None:
        p = os.path.join(mfg_dir, fname)
        out = [
            f"G04 Batangan Grid v3.0 {name} - {fname}*",
            "%FSLAX34Y34*%",
            "%MOMM*%",
            "%LPD*%",
        ]
        apertures: Dict[Tuple, int] = {}
        next_d = 10

        def get_ap(kind: str, a: float, b: float = 0.0) -> int:
            nonlocal next_d
            key = (kind, round(a, 3), round(b, 3))
            if key not in apertures:
                apertures[key] = next_d
                next_d += 1
            return apertures[key]

        body: List[str] = []
        draw_fn(get_ap, body)

        for key, dcode in sorted(apertures.items(), key=lambda kv: kv[1]):
            kind, a, b = key
            if kind == "C":
                out.append(f"%ADD{dcode}C,{a:.3f}*%")
            else:
                out.append(f"%ADD{dcode}R,{a:.3f}X{b:.3f}*%")
        out.extend(body)
        out.append("M02*")
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(out) + "\n")
        generated_files.append(p)

    # F.Cu
    def draw_f_cu(get_ap, body):
        for c in comps:
            for p in c.pads:
                ax, ay, pw, ph = pad_abs_xy(c, p)
                d = get_ap("C" if p.shape == "circle" else "R", pw, ph)
                body.append(f"D{d}*")
                body.append(f"X{_fmt_coord(ax)}Y{_fmt_coord(BOARD_H - ay)}D03*")
        for t in traces:
            if t.layer == "F.Cu":
                d = get_ap("C", t.width)
                body.append(f"D{d}*")
                body.append(f"X{_fmt_coord(t.x1)}Y{_fmt_coord(BOARD_H - t.y1)}D02*")
                body.append(f"X{_fmt_coord(t.x2)}Y{_fmt_coord(BOARD_H - t.y2)}D01*")
        for v in vias:
            d = get_ap("C", v.size)
            body.append(f"D{d}*")
            body.append(f"X{_fmt_coord(v.x)}Y{_fmt_coord(BOARD_H - v.y)}D03*")

    # B.Cu
    def draw_b_cu(get_ap, body):
        for c in comps:
            for p in c.pads:
                if p.pad_type == "thru_hole":
                    ax, ay, pw, ph = pad_abs_xy(c, p)
                    d = get_ap("C" if p.shape == "circle" else "R", pw, ph)
                    body.append(f"D{d}*")
                    body.append(f"X{_fmt_coord(ax)}Y{_fmt_coord(BOARD_H - ay)}D03*")
        for t in traces:
            if t.layer == "B.Cu":
                d = get_ap("C", t.width)
                body.append(f"D{d}*")
                body.append(f"X{_fmt_coord(t.x1)}Y{_fmt_coord(BOARD_H - t.y1)}D02*")
                body.append(f"X{_fmt_coord(t.x2)}Y{_fmt_coord(BOARD_H - t.y2)}D01*")
        for v in vias:
            d = get_ap("C", v.size)
            body.append(f"D{d}*")
            body.append(f"X{_fmt_coord(v.x)}Y{_fmt_coord(BOARD_H - v.y)}D03*")

    # Inner Power Planes (In1.Cu GND, In2.Cu PWR - outline boundaries with keepout notch)
    def draw_in_plane(get_ap, body):
        d = get_ap("C", 0.40)
        body.append(f"D{d}*")
        kx0, ky0, kx1, ky1 = ANT_KEEPOUT
        poly = [(0.6, 0.6), (kx0 - 0.5, 0.6), (kx0 - 0.5, ky1 + 0.5), (kx1 + 0.5, ky1 + 0.5), (kx1 + 0.5, 0.6),
                (BOARD_W - 0.6, 0.6), (BOARD_W - 0.6, BOARD_H - 0.6), (0.6, BOARD_H - 0.6), (0.6, 0.6)]
        body.append(f"X{_fmt_coord(poly[0][0])}Y{_fmt_coord(BOARD_H - poly[0][1])}D02*")
        for x, y in poly[1:]:
            body.append(f"X{_fmt_coord(x)}Y{_fmt_coord(BOARD_H - y)}D01*")
        for v in vias:
            dv = get_ap("C", v.size)
            body.append(f"D{dv}*")
            body.append(f"X{_fmt_coord(v.x)}Y{_fmt_coord(BOARD_H - v.y)}D03*")

    def draw_mask(top: bool):
        def _fn(get_ap, body):
            for c in comps:
                for p in c.pads:
                    if top or p.pad_type == "thru_hole":
                        ax, ay, pw, ph = pad_abs_xy(c, p)
                        d = get_ap("C" if p.shape == "circle" else "R", pw + 0.10, ph + 0.10)
                        body.append(f"D{d}*")
                        body.append(f"X{_fmt_coord(ax)}Y{_fmt_coord(BOARD_H - ay)}D03*")
        return _fn

    def draw_silk(top: bool):
        def _fn(get_ap, body):
            d = get_ap("C", 0.15)
            body.append(f"D{d}*")
            if top:
                for c in comps:
                    bw, bh = 2.0, 1.4
                    if c.ref == "U1":
                        bw, bh = 15.4, 20.5
                    elif c.ref.startswith("J"):
                        bw, bh = 4.5, 7.0
                    x0, y0, x1, y1 = c.x - bw / 2, c.y - bh / 2, c.x + bw / 2, c.y + bh / 2
                    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                    body.append(f"X{_fmt_coord(pts[0][0])}Y{_fmt_coord(BOARD_H - pts[0][1])}D02*")
                    for px, py in pts[1:]:
                        body.append(f"X{_fmt_coord(px)}Y{_fmt_coord(BOARD_H - py)}D01*")
            else:
                pts = [(4.0, 4.0), (BOARD_W - 4.0, 4.0), (BOARD_W - 4.0, BOARD_H - 4.0), (4.0, BOARD_H - 4.0), (4.0, 4.0)]
                body.append(f"X{_fmt_coord(pts[0][0])}Y{_fmt_coord(BOARD_H - pts[0][1])}D02*")
                for px, py in pts[1:]:
                    body.append(f"X{_fmt_coord(px)}Y{_fmt_coord(BOARD_H - py)}D01*")
        return _fn

    def draw_edge_cuts(get_ap, body):
        d = get_ap("C", 0.10)
        body.append(f"D{d}*")
        pts = rounded_rect_poly(BOARD_W, BOARD_H, BOARD_R, segs=6)
        pts.append(pts[0])
        body.append(f"X{_fmt_coord(pts[0][0])}Y{_fmt_coord(BOARD_H - pts[0][1])}D02*")
        for x, y in pts[1:]:
            body.append(f"X{_fmt_coord(x)}Y{_fmt_coord(BOARD_H - y)}D01*")

    write_gerber(f"{name}-F_Cu.gbr", draw_f_cu)
    write_gerber(f"{name}-In1_Cu.gbr", draw_in_plane)
    write_gerber(f"{name}-In2_Cu.gbr", draw_in_plane)
    write_gerber(f"{name}-B_Cu.gbr", draw_b_cu)
    write_gerber(f"{name}-F_Mask.gbr", draw_mask(True))
    write_gerber(f"{name}-B_Mask.gbr", draw_mask(False))
    write_gerber(f"{name}-F_Silkscreen.gbr", draw_silk(True))
    write_gerber(f"{name}-B_Silkscreen.gbr", draw_silk(False))
    write_gerber(f"{name}-Edge_Cuts.gbr", draw_edge_cuts)

    # Excellon DRL
    drl_path = os.path.join(mfg_dir, f"{name}.drl")
    drl = [
        "M48",
        "; Batangan Grid v3.0 Excellon Drill",
        "METRIC,TZ",
        "T01C0.300",
        "T02C0.850",
        "T03C3.200",
        "%",
        "T01",
    ]
    for v in vias:
        drl.append(f"X{v.x:.3f}Y{BOARD_H - v.y:.3f}")
    drl.append("T02")
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole" and 0.4 < p.drill < 1.5:
                ax, ay, _, _ = pad_abs_xy(c, p)
                drl.append(f"X{ax:.3f}Y{BOARD_H - ay:.3f}")
    drl.append("T03")
    for c in comps:
        for p in c.pads:
            if p.pad_type == "thru_hole" and p.drill >= 2.0:
                ax, ay, _, _ = pad_abs_xy(c, p)
                drl.append(f"X{ax:.3f}Y{BOARD_H - ay:.3f}")
    drl.append("M30")
    with open(drl_path, "w", encoding="utf-8") as f:
        f.write("\n".join(drl) + "\n")
    generated_files.append(drl_path)

    # Gerber ZIP
    zip_path = os.path.join(mfg_dir, f"{name}_gerbers.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for gf in generated_files:
            zf.write(gf, arcname=os.path.basename(gf))

    # BOM CSV
    bom_path = os.path.join(mfg_dir, f"{name}_bom.csv")
    groups: Dict[Tuple[str, str, str], List[str]] = {}
    for c in comps:
        if c.ref.startswith(("H", "TP_")):
            continue
        k = (c.value, c.footprint, c.lcsc)
        groups.setdefault(k, []).append(c.ref)
    with open(bom_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "Quantity", "LCSC Part #"])
        for (val, fp, lcsc), refs in sorted(groups.items(), key=lambda kv: kv[1][0]):
            w.writerow([val, ",".join(refs), fp, len(refs), lcsc])

    # CPL CSV (Pick and Place)
    cpl_path = os.path.join(mfg_dir, f"{name}_cpl.csv")
    with open(cpl_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X (mm)", "Mid Y (mm)", "Layer", "Rotation"])
        for c in comps:
            if c.ref.startswith(("H", "TP_")):
                continue
            w.writerow([c.ref, f"{c.x:.3f}", f"{BOARD_H - c.y:.3f}", "Top", f"{c.rot:.1f}"])


# ---------------------------------------------------------------------------
# High-DPI Visual Renders (PNG + SVG)
# ---------------------------------------------------------------------------
def render_pcb_and_schematic(
    render_dir: str,
    name: str,
    title: str,
    comps: List[CompDef],
    traces: List[TraceSeg],
    vias: List[ViaDef],
) -> None:
    os.makedirs(render_dir, exist_ok=True)

    # 1. PCB Render (Top + Bottom Copper/Silk/Keepout)
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.2), facecolor="#0d1117")
    for ax, mode in zip(axes, ["TOP (F.Cu + Silkscreen + Keepout)", "BOTTOM (B.Cu + Inner Power Planes)"]):
        ax.set_facecolor("#0f1923")
        # Board outline
        outline = rounded_rect_poly(BOARD_W, BOARD_H, BOARD_R, 10)
        poly_patch = patches.Polygon(outline, closed=True, facecolor="#102a1d" if "TOP" in mode else "#0e222a",
                                     edgecolor="#f0c808", linewidth=2.0, zorder=1)
        ax.add_patch(poly_patch)

        # Antenna keepout
        kx0, ky0, kx1, ky1 = ANT_KEEPOUT
        ko = patches.Rectangle((kx0, ky0), kx1 - kx0, ky1 - ky0, linewidth=1.6, linestyle="--",
                               edgecolor="#ff4d6d", facecolor="#ff4d6d22", zorder=3)
        ax.add_patch(ko)
        ax.text((kx0 + kx1) / 2, (ky0 + ky1) / 2, "ANTENNA\nKEEPOUT\n16x10mm", color="#ff758f",
                fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=10)

        if "BOTTOM" in mode:
            # Draw inner plane outlines subtly
            ax.add_patch(patches.Rectangle((1.0, 11.0), 96.0, 31.5, fill=True, facecolor="#1f4e7844", edgecolor="#4ea8de", lw=0.8, ls=":", zorder=2))
            ax.add_patch(patches.Rectangle((22.0, 44.0), 75.0, 23.0, fill=True, facecolor="#800f2f33", edgecolor="#ff758f", lw=0.8, ls=":", zorder=2))
            ax.add_patch(patches.Rectangle((1.0, 44.0), 20.5, 23.0, fill=True, facecolor="#b5651d33", edgecolor="#f4a261", lw=0.8, ls=":", zorder=2))
            ax.text(78, 22, "In1.Cu: SOLID GND\nIn2.Cu: +3V3 ZONE", color="#8ecae6", fontsize=6.5, fontweight="bold", ha="center", alpha=0.85, zorder=2)
            ax.text(55, 55, "In2.Cu: +5V ZONE", color="#ffb3c1", fontsize=7, fontweight="bold", alpha=0.85, zorder=2)
            ax.text(11, 55, "VSYS", color="#ffd166", fontsize=7, fontweight="bold", alpha=0.85, zorder=2)

        # Traces
        for t in traces:
            show = (t.layer == "F.Cu") if "TOP" in mode else (t.layer == "B.Cu")
            if show:
                col = "#e63946" if t.layer == "F.Cu" else "#3a86ff"
                ax.plot([t.x1, t.x2], [t.y1, t.y2], color=col, linewidth=max(1.0, t.width * 3.5), solid_capstyle="round", zorder=4, alpha=0.9)

        # Vias
        for v in vias:
            ax.add_patch(patches.Circle((v.x, v.y), v.size / 2, facecolor="#e9c46a", edgecolor="#1d3557", linewidth=0.4, zorder=6))
            ax.add_patch(patches.Circle((v.x, v.y), v.drill / 2, facecolor="#0f1923", zorder=7))

        # Pads & Component outlines
        for c in comps:
            for p in c.pads:
                if ("TOP" in mode) or (p.pad_type == "thru_hole"):
                    ax_p, ay_p, pw, ph = pad_abs_xy(c, p)
                    col = "#ffd166" if p.pad_type == "smd" else "#f4a261"
                    if p.shape == "circle":
                        ax.add_patch(patches.Circle((ax_p, ay_p), pw / 2, facecolor=col, edgecolor="#000", lw=0.3, zorder=5))
                    else:
                        ax.add_patch(patches.Rectangle((ax_p - pw / 2, ay_p - ph / 2), pw, ph, facecolor=col, edgecolor="#000", lw=0.25, zorder=5))
                    if p.drill > 0:
                        ax.add_patch(patches.Circle((ax_p, ay_p), p.drill / 2, facecolor="#0b132b", zorder=8))
            if "TOP" in mode and not c.ref.startswith("H"):
                # Component label
                if c.ref == "U1":
                    ax.add_patch(patches.Rectangle((c.x - 7.7, c.y - 10.25), 15.4, 20.5, fill=False, edgecolor="#f8f9fa", lw=1.2, zorder=9))
                    ax.text(c.x, c.y + 3.5, "U1\nESP32-S3\nMINI-1", color="#ffffff", fontsize=6.5, fontweight="bold", ha="center", va="center", zorder=11)
                elif c.ref.startswith(("U", "J", "L", "SW", "D1", "C_BULK")):
                    ax.text(c.x, c.y - 2.6, c.ref, color="#e0fbfc", fontsize=6.2, fontweight="bold", ha="center", va="bottom", zorder=11)

        ax.set_xlim(-3, BOARD_W + 3)
        ax.set_ylim(BOARD_H + 3, -3)  # Y down like KiCad
        ax.set_aspect("equal")
        ax.set_xlabel("X (mm)", color="#adb5bd")
        ax.set_ylabel("Y (mm, top-down)", color="#adb5bd")
        ax.tick_params(colors="#adb5bd")
        ax.set_title(mode, color="#f8f9fa", fontsize=11, fontweight="bold")
        for sp in ax.spines.values():
            sp.set_color("#343a40")

    fig.suptitle(f"{title} — 98.0 × 68.0 mm 4-Layer PCB (Halo-Free, Dual BMP280, Proximity-Only)",
                 color="#ffffff", fontsize=13.5, fontweight="bold")
    plt.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(render_dir, f"{name}_pcb.{ext}"), dpi=180, facecolor=fig.get_facecolor())
    plt.close(fig)

    # 2. Clean Schematic Block Render with orthogonal bus lines & non-overlapping zones
    fig, ax = plt.subplots(figsize=(16, 10), facecolor="#fafbfc")
    ax.set_facecolor("#fafbfc")
    group_boxes = {
        "POWER": (14, 24, 128, 198, "#e3f2fd", "#1565c0", "POWER PATH, SOLAR / 18650 & 3.3V / 5V RAILS"),
        "MCU": (148, 24, 52, 82, "#e8f5e9", "#2e7d32", "ESP32-S3-MINI-1 CORE"),
        "SWITCH": (148, 110, 52, 112, "#fff3e0", "#ef6c00", "LOAD SWITCHES (OFF @ RESET)"),
        "SENSORS": (206, 24, 60, 198, "#f3e5f5", "#6a1b9a", "NODE SENSOR PORTS & CLAMPS"),
    }
    for gk, (gx, gy, gw, gh, fc, ec, lbl) in group_boxes.items():
        ax.add_patch(patches.FancyBboxPatch((gx, gy), gw, gh, boxstyle="round,pad=1.2", facecolor=fc, edgecolor=ec, lw=1.4, alpha=0.50, zorder=1))
        ax.text(gx + gw / 2, gy + 3.0, lbl, color=ec, fontsize=8.0, fontweight="bold", ha="center", va="top", zorder=3)

    # Power & signal backbone lines
    ax.plot([28, 204], [32, 32], color="#d32f2f", lw=1.2, ls="--", alpha=0.55, zorder=2)
    ax.text(145, 30.8, "+3V3 RAIL", color="#b71c1c", fontsize=6.5, fontweight="bold", ha="center")
    ax.plot([95, 204], [218, 218], color="#e65100", lw=1.2, ls="--", alpha=0.55, zorder=2)
    ax.text(174, 216.5, "+5V BOOST RAIL", color="#e65100", fontsize=6.5, fontweight="bold", ha="center")
    ax.plot([196, 208], [92, 92], color="#2e7d32", lw=1.4, alpha=0.7, zorder=2)
    ax.text(202, 90.3, "I2C", color="#1b5e20", fontsize=6.5, fontweight="bold", ha="center")

    # Remap component schematic coordinates cleanly into the non-overlapping 4 zones
    zone_items: Dict[str, List[CompDef]] = {"POWER": [], "MCU": [], "SWITCH": [], "SENSORS": []}
    for c in comps:
        if c.ref.startswith(("H", "TP_")):
            continue
        zkey = c.sch_group if c.sch_group in zone_items else "MCU"
        zone_items[zkey].append(c)

    def draw_sch_box(c: CompDef, sx: float, sy: float, bw: float = 15.5, bh: float = 6.6) -> None:
        ax.add_patch(patches.Rectangle((sx - bw / 2, sy - bh / 2), bw, bh, facecolor="#ffffff", edgecolor="#263238", lw=0.95, zorder=4))
        ax.text(sx, sy + 1.0, c.ref, color="#b71c1c", fontsize=6.2, fontweight="bold", ha="center", va="center", zorder=5)
        ax.text(sx, sy - 1.3, c.value[:14], color="#1a237e", fontsize=5.3, ha="center", va="center", zorder=5)
        # Net stubs on left/right
        nets = []
        for p in c.pads:
            if p.net and not p.net.startswith("NC_") and p.net not in ("GND",) and p.net not in nets:
                nets.append(p.net)
        if nets:
            ax.plot([sx - bw / 2 - 2.5, sx - bw / 2], [sy, sy], color="#455a64", lw=0.7, zorder=3)
            ax.plot([sx + bw / 2, sx + bw / 2 + 2.5], [sy, sy], color="#455a64", lw=0.7, zorder=3)

    # Power grid (left)
    for idx, c in enumerate(zone_items["POWER"]):
        col = idx % 4
        row = idx // 4
        draw_sch_box(c, 32 + col * 31, 43 + row * 22)
    # MCU grid (top-mid)
    for idx, c in enumerate(zone_items["MCU"]):
        col = idx % 2
        row = idx // 2
        draw_sch_box(c, 161 + col * 26, 40 + row * 12.5, bw=17.0, bh=6.4)
    # Switch grid (bot-mid)
    for idx, c in enumerate(zone_items["SWITCH"]):
        col = idx % 2
        row = idx // 2
        draw_sch_box(c, 161 + col * 26, 126 + row * 16.5, bw=17.5, bh=6.6)
    # Sensors grid (right) - compact 14.5 mm pitch so all 11 rows stay strictly inside purple container
    for idx, c in enumerate(zone_items["SENSORS"]):
        col = idx % 2
        row = idx // 2
        draw_sch_box(c, 221 + col * 30, 38 + row * 14.2, bw=20.0, bh=6.6)

    ax.set_xlim(8, 272)
    ax.set_ylim(232, 16)
    ax.axis("off")
    ax.set_title(f"{title} — Schematic Architecture (Halo-Free v3.0)", fontsize=14, fontweight="bold", color="#111827")
    plt.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(os.path.join(render_dir, f"{name}_schematic.{ext}"), dpi=160, facecolor="#fafbfc")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Main Driver
# ---------------------------------------------------------------------------
def generate_project(name: str, title: str, comps: List[CompDef], power_nets: set) -> None:
    proj_dir = os.path.join("pcb", name)
    mfg_dir = os.path.join(proj_dir, "manufacturing")
    render_dir = os.path.join(proj_dir, "renders")
    os.makedirs(proj_dir, exist_ok=True)

    _, _, _, _, _, net_to_id = build_obstacle_grids(comps, 0.15)
    traces, vias, unrouted = route_all_nets(comps, power_nets)
    if unrouted:
        raise RuntimeError(f"[{name}] Unrouted connections: {unrouted}")

    write_kicad_pro(proj_dir, name)
    write_kicad_sch(proj_dir, name, title, comps)
    write_kicad_pcb(proj_dir, name, comps, traces, vias, net_to_id)
    write_gerbers_and_drills(mfg_dir, name, comps, traces, vias)
    render_pcb_and_schematic(render_dir, name, title, comps, traces, vias)
    print(f"[OK] {name}: {len(comps)} components, {len(traces)} routed segments, {len(vias)} vias, 0 unrouted.")


def main() -> None:
    b_comps, b_pwr = build_bundok_board()
    generate_project("bundok_mainboard", "Batangan Grid Bundok Mainboard", b_comps, b_pwr)

    k_comps, k_pwr = build_kapatagan_board()
    generate_project("kapatagan_mainboard", "Batangan Grid Kapatagan Mainboard", k_comps, k_pwr)


if __name__ == "__main__":
    main()
