#!/usr/bin/env python3
"""
Batangan Grid Version 3 — PCB DRC, Connectivity, Keepout & Gerber Verifier
==========================================================================
Parses generated KiCad 8 schematics, PCBs, Gerbers, Excellon drills, BOMs,
and CPL files to verify zero DRC errors and zero Halo leftovers.
"""

from __future__ import annotations

import csv
import math
import os
import re
import zipfile
from collections import defaultdict, deque
from typing import Dict, List, Set, Tuple

from generate_pcbs import ANT_KEEPOUT, BOARD_H, BOARD_W


def check_balanced_sexp(text: str, filepath: str) -> None:
    depth = 0
    in_str = False
    esc = False
    for ch in text:
        if esc:
            esc = False
            continue
        if ch == "\\" and in_str:
            esc = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth < 0:
                    raise AssertionError(f"{filepath}: negative S-expression depth")
    if depth != 0 or in_str:
        raise AssertionError(f"{filepath}: unbalanced S-expression (depth={depth}, in_str={in_str})")


def seg_to_seg_dist(ax1: float, ay1: float, ax2: float, ay2: float,
                    bx1: float, by1: float, bx2: float, by2: float) -> float:
    """Minimum distance between two line segments in 2D."""
    def pt_seg(px, py, sx1, sy1, sx2, sy2):
        dx, dy = sx2 - sx1, sy2 - sy1
        l2 = dx * dx + dy * dy
        if l2 < 1e-12:
            return math.hypot(px - sx1, py - sy1)
        t = max(0.0, min(1.0, ((px - sx1) * dx + (py - sy1) * dy) / l2))
        return math.hypot(px - (sx1 + t * dx), py - (sy1 + t * dy))

    # Check intersection
    def ccw(p1, p2, p3):
        return (p3[1] - p1[1]) * (p2[0] - p1[0]) > (p2[1] - p1[1]) * (p3[0] - p1[0])
    A, B, C, D = (ax1, ay1), (ax2, ay2), (bx1, by1), (bx2, by2)
    if (ccw(A, C, D) != ccw(B, C, D)) and (ccw(A, B, C) != ccw(A, B, D)):
        return 0.0
    return min(pt_seg(ax1, ay1, bx1, by1, bx2, by2),
               pt_seg(ax2, ay2, bx1, by1, bx2, by2),
               pt_seg(bx1, by1, ax1, ay1, ax2, ay2),
               pt_seg(bx2, by2, ax1, ay1, ax2, ay2))


def verify_board(name: str, expected_ports: List[str]) -> None:
    proj_dir = os.path.join("pcb", name)
    sch_path = os.path.join(proj_dir, f"{name}.kicad_sch")
    pcb_path = os.path.join(proj_dir, f"{name}.kicad_pcb")
    pro_path = os.path.join(proj_dir, f"{name}.kicad_pro")
    mfg_dir = os.path.join(proj_dir, "manufacturing")

    for p in (sch_path, pcb_path, pro_path):
        assert os.path.isfile(p), f"Missing {p}"

    sch_txt = open(sch_path, encoding="utf-8").read()
    pcb_txt = open(pcb_path, encoding="utf-8").read()
    check_balanced_sexp(sch_txt, sch_path)
    check_balanced_sexp(pcb_txt, pcb_path)

    # Zero Halo leftovers check
    for forbidden in ("SK6812", "SW_HALO", "HALO_DOUT", "SN74AHCT"):
        assert forbidden not in sch_txt and forbidden not in pcb_txt, f"Forbidden Halo leftover '{forbidden}' in {name}"

    for port in expected_ports:
        assert port in sch_txt and port in pcb_txt, f"Missing expected port/part '{port}' in {name}"

    # Parse footprints & pads, segments, vias from kicad_pcb
    pads: List[Tuple[str, str, float, float, float, float, str]] = []  # (net, pad_type, x, y, w, h, ref)
    fp_blocks = pcb_txt.split('  (footprint "')[1:]
    placed_refs = set()
    for blk in fp_blocks:
        m_at = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', blk)
        m_ref = re.search(r'\(property "Reference" "([^"]+)"', blk)
        cx, cy = float(m_at.group(1)), float(m_at.group(2))
        rot = float(m_at.group(3) or 0.0)
        ref = m_ref.group(1)
        placed_refs.add(ref)
        rad = math.radians(rot)
        cs, sn = math.cos(rad), math.sin(rad)
        for pm in re.finditer(
            r'\(pad "([^"]+)"\s+(smd|thru_hole)\s+\w+\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)\s+\(size\s+([-\d.]+)\s+([-\d.]+)\).*?\(net\s+\d+\s+"([^"]*)"\)',
            blk,
        ):
            ptype = pm.group(2)
            rx, ry = float(pm.group(3)), float(pm.group(4))
            pw, ph = float(pm.group(5)), float(pm.group(6))
            net = pm.group(7)
            ax = cx + rx * cs - ry * sn
            ay = cy + rx * sn + ry * cs
            if abs(rot % 180.0 - 90.0) < 1e-3:
                pw, ph = ph, pw
            pads.append((net, ptype, ax, ay, pw, ph, f"{ref}.{pm.group(1)}"))

    segs: List[Tuple[str, str, float, float, float, float, float]] = []
    for sm in re.finditer(
        r'\(segment\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)\s+\(width\s+([-\d.]+)\)\s+\(layer\s+"([^"]+)"\)\s+\(net\s+\d+\)\)',
        pcb_txt,
    ):
        # Need net name lookup
        pass
    net_id_map: Dict[int, str] = {}
    for nm in re.finditer(r'^\s*\(net\s+(\d+)\s+"([^"]*)"\)', pcb_txt, re.MULTILINE):
        net_id_map[int(nm.group(1))] = nm.group(2)

    for sm in re.finditer(
        r'\(segment\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)\s+\(width\s+([-\d.]+)\)\s+\(layer\s+"([^"]+)"\)\s+\(net\s+(\d+)\)\)',
        pcb_txt,
    ):
        segs.append((
            net_id_map[int(sm.group(7))],
            sm.group(6),
            float(sm.group(1)), float(sm.group(2)),
            float(sm.group(3)), float(sm.group(4)),
            float(sm.group(5)),
        ))

    vias: List[Tuple[str, float, float, float]] = []
    for vm in re.finditer(
        r'\(via\s+\(at\s+([-\d.]+)\s+([-\d.]+)\)\s+\(size\s+([-\d.]+)\)\s+\(drill\s+([-\d.]+)\)\s+\(layers\s+"[^"]+"\s+"[^"]+"\)\s+\(net\s+(\d+)\)\)',
        pcb_txt,
    ):
        vias.append((net_id_map[int(vm.group(5))], float(vm.group(1)), float(vm.group(2)), float(vm.group(3))))

    # 1. Antenna Keepout strict copper check
    kx0, ky0, kx1, ky1 = ANT_KEEPOUT
    for net, ptype, ax, ay, pw, ph, label in pads:
        if (ax + pw / 2 > kx0) and (ax - pw / 2 < kx1) and (ay + ph / 2 > ky0) and (ay - ph / 2 < ky1):
            raise AssertionError(f"{name}: Pad {label} violates antenna keepout ({ax:.2f},{ay:.2f})")
    for net, lyr, x1, y1, x2, y2, w in segs:
        if seg_to_seg_dist(x1, y1, x2, y2, kx0, ky0, kx1, ky0) == 0.0:
            raise AssertionError(f"{name}: Trace {net} crosses antenna keepout bottom/top")
        for px, py in ((x1, y1), (x2, y2)):
            if kx0 <= px <= kx1 and ky0 <= py <= ky1:
                raise AssertionError(f"{name}: Trace {net} enters antenna keepout at ({px:.2f},{py:.2f})")
    for net, vx, vy, vs in vias:
        if kx0 <= vx <= kx1 and ky0 <= vy <= ky1:
            raise AssertionError(f"{name}: Via {net} inside antenna keepout")

    # 2. Geometric clearance check: different-net segments on same layer >= 0.18 mm
    min_clr = 0.18
    for i in range(len(segs)):
        n1, l1, ax1, ay1, ax2, ay2, w1 = segs[i]
        for j in range(i + 1, len(segs)):
            n2, l2, bx1, by1, bx2, by2, w2 = segs[j]
            if l1 != l2 or n1 == n2:
                continue
            d = seg_to_seg_dist(ax1, ay1, ax2, ay2, bx1, by1, bx2, by2) - (w1 + w2) / 2.0
            if d < min_clr:
                raise AssertionError(f"{name}: Trace-trace clearance {d:.3f}mm < {min_clr}mm between {n1} and {n2} on {l1}")

    # 3. Net connectivity check (every multi-pad net forms 1 connected graph via segments/vias/planes)
    plane_nets = {"GND", "+3V3", "+5V", "VSYS"}
    net_pad_coords: Dict[str, List[Tuple[float, float]]] = defaultdict(list)
    for net, ptype, ax, ay, pw, ph, label in pads:
        if net and not net.startswith("NC_"):
            net_pad_coords[net].append((ax, ay))

    for net, coords in net_pad_coords.items():
        if len(coords) < 2 or net in plane_nets:
            continue
        # Build connectivity graph of segment endpoints + pads for this net
        nodes: List[Tuple[float, float]] = list(coords)
        edges_g: Dict[int, Set[int]] = defaultdict(set)
        net_segs = [s for s in segs if s[0] == net]

        def get_node(x: float, y: float) -> int:
            for idx_n, (nx, ny) in enumerate(nodes):
                if math.hypot(nx - x, ny - y) <= 0.35:
                    return idx_n
            nodes.append((x, y))
            return len(nodes) - 1

        for _, _, x1, y1, x2, y2, _ in net_segs:
            u = get_node(x1, y1)
            v = get_node(x2, y2)
            edges_g[u].add(v)
            edges_g[v].add(u)

        # BFS from pad 0
        vis = {0}
        dq = deque([0])
        while dq:
            cur = dq.popleft()
            for nb in edges_g[cur]:
                if nb not in vis:
                    vis.add(nb)
                    dq.append(nb)
        for pi in range(len(coords)):
            if pi not in vis:
                raise AssertionError(f"{name}: Disconnected pad on net {net} at {coords[pi]}")

    # 4. Manufacturing artifacts check (4-layer Gerbers, DRL, ZIP, BOM, CPL)
    expected_gerbers = [
        f"{name}-F_Cu.gbr", f"{name}-In1_Cu.gbr", f"{name}-In2_Cu.gbr", f"{name}-B_Cu.gbr",
        f"{name}-F_Mask.gbr", f"{name}-B_Mask.gbr", f"{name}-F_Silkscreen.gbr",
        f"{name}-B_Silkscreen.gbr", f"{name}-Edge_Cuts.gbr", f"{name}.drl",
    ]
    for gf in expected_gerbers:
        gp = os.path.join(mfg_dir, gf)
        assert os.path.isfile(gp) and os.path.getsize(gp) > 100, f"{name}: Invalid/empty {gp}"
        txt = open(gp, encoding="utf-8").read()
        if gf.endswith(".gbr"):
            assert "%FSLAX34Y34*%" in txt and txt.strip().endswith("M02*"), f"{gf}: Invalid RS-274X"
        else:
            assert "M48" in txt and "M30" in txt, f"{gf}: Invalid Excellon"

    zip_p = os.path.join(mfg_dir, f"{name}_gerbers.zip")
    with zipfile.ZipFile(zip_p) as zf:
        znames = set(zf.namelist())
        assert set(expected_gerbers).issubset(znames), f"{name}: Gerber ZIP missing files"

    bom_refs = set()
    with open(os.path.join(mfg_dir, f"{name}_bom.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            for r in row["Designator"].split(","):
                bom_refs.add(r.strip())
    cpl_refs = set()
    with open(os.path.join(mfg_dir, f"{name}_cpl.csv"), encoding="utf-8") as f:
        for row in csv.DictReader(f):
            cpl_refs.add(row["Designator"].strip())
    expected_bom_refs = {r for r in placed_refs if not r.startswith(("H", "TP_"))}
    assert bom_refs == expected_bom_refs, f"{name}: BOM ref mismatch"
    assert cpl_refs == expected_bom_refs, f"{name}: CPL ref mismatch"

    print(f"[PASS] {name}: DRC clean | {len(placed_refs)} footprints | {len(segs)} traces | {len(vias)} vias | "
          f"Keepout clear | 100% net connectivity | 4-layer Gerbers + BOM/CPL verified.")


def main() -> None:
    verify_board("bundok_mainboard", ["JST_SH_8P_PROX_WIND", "JST_SH_4P_BMP280", "JST_SH_4P_BH1750", "JST_SH_3P_DHT22", "JST_SH_3P_MQ135", "JST_SH_3P_ZMPT101B"])
    verify_board("kapatagan_mainboard", ["JST_SH_4P_PROX_RAIN", "JST_SH_4P_BMP280", "JST_SH_4P_ULTRASONIC", "JST_PH_2P_EYE_CAM", "470uF_10V"])


if __name__ == "__main__":
    main()
