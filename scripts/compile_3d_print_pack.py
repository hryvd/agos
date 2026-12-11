"""Compile Batangan Grid v3.0 3D-printable STLs into 3D_PRINT_READY/.

Collects every watertight STL needed to print both complete nodes
(Bundok + Kapatagan), physically duplicates multi-quantity parts
(2x electronics trays, 2x corner plug plates, 2x TPU lid gaskets,
3x anemometer cups), extracts the reusable tipping bucket legs STL
from its 3MF archive, includes 1:1 optical encoder sticker templates,
runs automated geometry and hash checks, and generates PRINT_CHECKLIST.md.
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import trimesh

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "3D_PRINT_READY"
TEMPLATES_SUBDIR = "05_OPTICAL_DISC_2COLOR_SWAP/printable_1to1_templates"
FORBIDDEN_TOKENS = ("ref", "halo", "diffuser", "reed", "as5600", "magnet")


@dataclass(frozen=True)
class PrintItemSpec:
    """Single STL build artifact mapped into 3D_PRINT_READY/."""

    folder: str
    dest_name: str
    source_rel: str
    node: str
    material: str
    layer_height: str
    infill: str
    supports: str
    notes: str
    source_geom: str | None = None
    dup_group: str | None = None


@dataclass(frozen=True)
class MeasuredPart:
    """Verified STL output with measured bounding box and SHA-256."""

    spec: PrintItemSpec
    rel_path: str
    extents_mm: tuple[float, float, float]
    volume_cm3: float
    sha256: str


PRINT_ITEMS: tuple[PrintItemSpec, ...] = (
    # 01_WHITE_PETG_OR_ASA_STRUCTURAL (23 STLs)
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="internal_electronics_tray_1of2_Bundok.stl",
        source_rel="cad/shared_3d/internal_electronics_tray.stl",
        node="Bundok (1 of 2)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="None",
        notes="Flat down; M3 brass heat-set inserts after print",
        dup_group="internal_electronics_tray",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="internal_electronics_tray_2of2_Kapatagan.stl",
        source_rel="cad/shared_3d/internal_electronics_tray.stl",
        node="Kapatagan (2 of 2)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="None",
        notes="Flat down; M3 brass heat-set inserts after print",
        dup_group="internal_electronics_tray",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="corner_screw_plugs_x4_plate_1of2_Bundok.stl",
        source_rel="cad/shared_3d/corner_screw_plugs_x4.stl",
        node="Bundok (1 of 2, 4 caps)",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="40%",
        supports="None",
        notes="Prints 4 corner screw plugs on one plate",
        dup_group="corner_screw_plugs_x4",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="corner_screw_plugs_x4_plate_2of2_Kapatagan.stl",
        source_rel="cad/shared_3d/corner_screw_plugs_x4.stl",
        node="Kapatagan (2 of 2, 4 caps)",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="40%",
        supports="None",
        notes="Prints 4 corner screw plugs on one plate",
        dup_group="corner_screw_plugs_x4",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_junction_climate_collar.stl",
        source_rel="cad/bundok_3d/bundok_junction_climate_collar.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="Minimal (buildplate only)",
        notes="Louvered BMP280 + DHT22 tower, BH1750 shoulder pod & isolated MQ135 wing on 158x90x60 box",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_wind_bar_bottom.stl",
        source_rel="cad/bundok_3d/bundok_wind_bar_bottom.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="30%",
        supports="Buildplate only (sensor bay overhang)",
        notes="Houses 4x TCRT5000 vane + 1x TCRT5000 anemometer bays",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_wind_bar_top.stl",
        source_rel="cad/bundok_3d/bundok_wind_bar_top.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="30%",
        supports="None",
        notes="Upper shroud & bearing clamp for wind crossbar",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_pod_service_caps.stl",
        source_rel="cad/bundok_3d/bundok_pod_service_caps.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="30%",
        supports="None",
        notes="Snap/screw service covers for wind optical sensor pods",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_vane_gray_disc_hub.stl",
        source_rel="cad/bundok_3d/bundok_vane_gray_disc_hub.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="35%",
        supports="None",
        notes="Matches M3 vane axle (3x8x4 mm bearings) to Gray-code optical disc",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_anemo_speed_disc_hub.stl",
        source_rel="cad/bundok_3d/bundok_anemo_speed_disc_hub.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="35%",
        supports="None",
        notes="Carries 8-sector reflective sticker under anemometer",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_rotor_axle_couplers.stl",
        source_rel="cad/bundok_3d/bundok_rotor_axle_couplers.stl",
        node="Bundok",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="50%",
        supports="None",
        notes="M3 axle couplers (above 3x8x4 mm bearings) for vane & anemometer rotors",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_orig_Vane.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/Vane.stl",
        node="Bundok (CC BY 4.0 orig)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="15%",
        supports="None",
        notes="Wind vane body (Weather Station One Part 5)",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_orig_AnemoFlyersMount.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/AnemoFlyersMount.stl",
        node="Bundok (CC BY 4.0 orig)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="None",
        notes="3-arm anemometer hub (Weather Station One Part 5)",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_orig_AnemoFlyer_cup_1of3.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/AnemoFlyer.stl",
        node="Bundok (Cup 1 of 3)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="15%",
        supports="Minimal / brim recommended",
        notes="Print all 3 cups identically for rotor balance",
        dup_group="AnemoFlyer_cup",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_orig_AnemoFlyer_cup_2of3.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/AnemoFlyer.stl",
        node="Bundok (Cup 2 of 3)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="15%",
        supports="Minimal / brim recommended",
        notes="Print all 3 cups identically for rotor balance",
        dup_group="AnemoFlyer_cup",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="bundok_orig_AnemoFlyer_cup_3of3.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/AnemoFlyer.stl",
        node="Bundok (Cup 3 of 3)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="15%",
        supports="Minimal / brim recommended",
        notes="Print all 3 cups identically for rotor balance",
        dup_group="AnemoFlyer_cup",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_junction_drain_collar.stl",
        source_rel="cad/kapatagan_3d/kapatagan_junction_drain_collar.stl",
        node="Kapatagan",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="Buildplate only (drain apron)",
        notes="Seamless base collar, left louvered BMP280 bay, dry wire conduit & twin drain spouts",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_enclosure_sleeve_window.stl",
        source_rel="cad/kapatagan_3d/kapatagan_enclosure_sleeve_window.stl",
        node="Kapatagan",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="Buildplate only",
        notes="Rain-gauge sleeve with 76x44 mm front viewing window (glue 78x46x2 mm clear acrylic)",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_river_eye_dock.stl",
        source_rel="cad/kapatagan_3d/kapatagan_river_eye_dock.stl",
        node="Kapatagan",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="30%",
        supports="Buildplate only",
        notes="Side bayonet/bolted dock on 158x90x60 box for River Eye",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_ilog_ultrasonic_cap.stl",
        source_rel="cad/kapatagan_3d/kapatagan_ilog_ultrasonic_cap.stl",
        node="Kapatagan",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="None",
        notes="Ø75 mm river tube top cap with Ø22.4 mm AJ-SR04M / JSN-SR04T transducer bore & cable slot",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_tipping_bucket_prox_MATTE_WHITE.stl",
        source_rel="cad/kapatagan_3d/kapatagan_tipping_bucket_prox.stl",
        node="Kapatagan",
        material="Matte White PETG / ASA",
        layer_height="0.16 mm",
        infill="20%",
        supports="None",
        notes="MUST BE MATTE WHITE (high 940 nm IR reflectivity on rear wings)",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_orig_funnel.stl",
        source_rel="TIPPING BUCKET/tipping bucket_funnel.stl",
        node="Kapatagan (orig)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="20%",
        supports="Buildplate only",
        notes="100 mm catchment funnel; keep inner funnel smooth",
    ),
    PrintItemSpec(
        folder="01_WHITE_PETG_OR_ASA_STRUCTURAL",
        dest_name="kapatagan_orig_tipping_bucket_legs.stl",
        source_rel="TIPPING BUCKET/Tipping bucket rain meter 100mm v2.3mf",
        source_geom="tipping_bucket_legs",
        node="Kapatagan (extracted 3MF)",
        material="White PETG / ASA",
        layer_height="0.20 mm",
        infill="25%",
        supports="None",
        notes="Pivot yoke legs holding M3 stainless axle above scupper",
    ),
    # 02_WHITE_100PCT_INFILL_BALANCE (1 STL)
    PrintItemSpec(
        folder="02_WHITE_100PCT_INFILL_BALANCE",
        dest_name="bundok_orig_VaneTip_100pct_INFILL.stl",
        source_rel="weather-station-one-part-5-the-wind-vane-and-anemometer-model_files/VaneTip.stl",
        node="Bundok (CC BY 4.0 orig)",
        material="White PETG / ASA",
        layer_height="0.16 mm",
        infill="100% (MANDATORY)",
        supports="None",
        notes="Nose counterweight — slice separately at 100% infill so vane balances",
    ),
    # 03_BLACK_TPU_95A_GASKETS (2 STLs)
    PrintItemSpec(
        folder="03_BLACK_TPU_95A_GASKETS",
        dest_name="junction_box_lid_gasket_tpu_1of2_Bundok.stl",
        source_rel="cad/shared_3d/junction_box_lid_gasket_tpu.stl",
        node="Bundok (1 of 2)",
        material="Black TPU 95A",
        layer_height="0.20 mm",
        infill="100% / 3 perimeters",
        supports="None",
        notes="IP65 perimeter seal inside 158x90x60 lid groove (slow 25 mm/s)",
        dup_group="junction_box_lid_gasket_tpu",
    ),
    PrintItemSpec(
        folder="03_BLACK_TPU_95A_GASKETS",
        dest_name="junction_box_lid_gasket_tpu_2of2_Kapatagan.stl",
        source_rel="cad/shared_3d/junction_box_lid_gasket_tpu.stl",
        node="Kapatagan (2 of 2)",
        material="Black TPU 95A",
        layer_height="0.20 mm",
        infill="100% / 3 perimeters",
        supports="None",
        notes="IP65 perimeter seal inside 158x90x60 lid groove (slow 25 mm/s)",
        dup_group="junction_box_lid_gasket_tpu",
    ),
    # 04_DARK_OR_ACCENT_PETG_PARTS (6 STLs)
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="kapatagan_prox_sensor_cartridge.stl",
        source_rel="cad/kapatagan_3d/kapatagan_prox_sensor_cartridge.stl",
        node="Kapatagan",
        material="Black / Dark PETG",
        layer_height="0.16 mm",
        infill="35%",
        supports="None",
        notes="Dark baffle prevents stray 940 nm crosstalk on 2x TCRT5000",
    ),
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="kapatagan_eye_cam_pod.stl",
        source_rel="cad/kapatagan_3d/kapatagan_eye_cam_pod.stl",
        node="Kapatagan",
        material="Dark Slate / Black PETG",
        layer_height="0.20 mm",
        infill="25%",
        supports="Buildplate only (sun visor)",
        notes="ESP32-CAM AI-Thinker weatherproof hood with anti-glare brow",
    ),
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="kapatagan_funnel_debris_screen.stl",
        source_rel="cad/kapatagan_3d/kapatagan_funnel_debris_screen.stl",
        node="Kapatagan",
        material="Accent / Dark PETG",
        layer_height="0.20 mm",
        infill="30%",
        supports="None",
        notes="Removable insect/leaf mesh insert inside 100 mm rain funnel",
    ),
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="kapatagan_nameplate.stl",
        source_rel="cad/kapatagan_3d/kapatagan_nameplate.stl",
        node="Kapatagan",
        material="Accent PETG (color-change top optional)",
        layer_height="0.16 mm",
        infill="100%",
        supports="None",
        notes="Raised badge bonded onto enclosure sleeve",
    ),
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="bundok_kuryente_side_panel.stl",
        source_rel="cad/bundok_3d/bundok_kuryente_side_panel.stl",
        node="Bundok",
        material="Dark Slate / Black PETG",
        layer_height="0.20 mm",
        infill="30%",
        supports="None",
        notes="Kuryente 12V AC isolated side plate (Ø12.2 barrel jack, Ø7.2 10k pot, Ø6.2 outage toggle)",
    ),
    PrintItemSpec(
        folder="04_DARK_OR_ACCENT_PETG_PARTS",
        dest_name="bundok_nameplate.stl",
        source_rel="cad/bundok_3d/bundok_nameplate.stl",
        node="Bundok",
        material="Accent PETG (color-change top optional)",
        layer_height="0.16 mm",
        infill="100%",
        supports="None",
        notes="Raised badge bonded onto climate collar",
    ),
    # 05_OPTICAL_DISC_2COLOR_SWAP (1 STL)
    PrintItemSpec(
        folder="05_OPTICAL_DISC_2COLOR_SWAP",
        dest_name="bundok_gray_code_disc_2color_SWAP_AT_0p8mm.stl",
        source_rel="cad/bundok_3d/bundok_gray_code_disc_2color.stl",
        node="Bundok",
        material="Matte Black + Matte White PETG",
        layer_height="0.16 mm (0.20 mm base)",
        infill="100%",
        supports="None",
        notes="Start BLACK Z=0..0.8 mm -> M600 filament swap -> WHITE embossed Gray sectors",
    ),
)

OPTICAL_TEMPLATES: tuple[str, ...] = (
    "cad/optical_templates/gray_code_disc_1to1.svg",
    "cad/optical_templates/gray_code_disc_1to1.png",
    "cad/optical_templates/anemo_8stripe_disc_1to1.svg",
    "cad/optical_templates/anemo_8stripe_disc_1to1.png",
)


def sha256_file(path: Path) -> str:
    """Return lowercase hex SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_mesh_strict(path: Path) -> trimesh.Trimesh:
    """Load an STL as a single Trimesh and verify watertightness and volume."""
    loaded = trimesh.load(path, force="mesh")
    if not isinstance(loaded, trimesh.Trimesh):
        raise TypeError(f"{path} did not load as Trimesh ({type(loaded).__name__})")
    if not loaded.is_watertight:
        raise ValueError(f"Non-watertight mesh: {path}")
    if float(loaded.volume) <= 0.0:
        raise ValueError(f"Zero/negative volume ({loaded.volume}): {path}")
    return loaded


def materialize_item(spec: PrintItemSpec) -> MeasuredPart:
    """Copy STL or extract sub-mesh from 3MF, then inspect geometry & hash."""
    src_path = ROOT / spec.source_rel
    if not src_path.is_file():
        raise FileNotFoundError(f"Missing source mesh: {src_path}")

    dst_dir = OUT_DIR / spec.folder
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst_path = dst_dir / spec.dest_name

    if spec.source_geom is not None:
        loaded = trimesh.load(src_path)
        if not isinstance(loaded, trimesh.Scene):
            raise TypeError(f"Expected Scene in 3MF {src_path}, got {type(loaded)}")
        if spec.source_geom not in loaded.geometry:
            available = ", ".join(sorted(loaded.geometry.keys()))
            raise KeyError(
                f"Geometry '{spec.source_geom}' not found in {src_path} (found: {available})"
            )
        geom = loaded.geometry[spec.source_geom]
        geom.export(str(dst_path), file_type="stl")
    else:
        shutil.copy2(src_path, dst_path)

    mesh = load_mesh_strict(dst_path)
    ex, ey, ez = (float(v) for v in mesh.extents)
    vol_cm3 = float(mesh.volume) / 1000.0
    rel = f"{spec.folder}/{spec.dest_name}"
    return MeasuredPart(
        spec=spec,
        rel_path=rel,
        extents_mm=(ex, ey, ez),
        volume_cm3=vol_cm3,
        sha256=sha256_file(dst_path),
    )


def verify_output_pack(parts: Sequence[MeasuredPart]) -> None:
    """Validate STL count, duplicate hashes, template presence, and forbidden tokens."""
    all_stls = sorted(OUT_DIR.rglob("*.stl"))
    if len(all_stls) != 33:
        raise AssertionError(f"Expected 33 STLs in {OUT_DIR}, found {len(all_stls)}")

    for path in OUT_DIR.rglob("*"):
        if path.is_dir():
            continue
        low = path.name.lower()
        for token in FORBIDDEN_TOKENS:
            if token in low:
                raise AssertionError(f"Forbidden token '{token}' in filename: {path}")

    dup_buckets: dict[str, list[MeasuredPart]] = {}
    for part in parts:
        if part.spec.dup_group:
            dup_buckets.setdefault(part.spec.dup_group, []).append(part)

    expected_dups = {
        "internal_electronics_tray": 2,
        "corner_screw_plugs_x4": 2,
        "junction_box_lid_gasket_tpu": 2,
        "AnemoFlyer_cup": 3,
    }
    for group, count in expected_dups.items():
        members = dup_buckets.get(group, [])
        if len(members) != count:
            raise AssertionError(f"Duplicate group '{group}': expected {count}, got {len(members)}")
        hashes = {m.sha256 for m in members}
        if len(hashes) != 1:
            raise AssertionError(f"Duplicate group '{group}' has mismatched SHA-256 hashes: {hashes}")

    tmpl_dir = OUT_DIR / TEMPLATES_SUBDIR
    expected_tmpl = {Path(p).name for p in OPTICAL_TEMPLATES}
    found_tmpl = {p.name for p in tmpl_dir.iterdir() if p.is_file()}
    if found_tmpl != expected_tmpl:
        raise AssertionError(f"Template mismatch: expected {expected_tmpl}, got {found_tmpl}")


def write_checklist(parts: Sequence[MeasuredPart], template_names: Sequence[str]) -> Path:
    """Render 3D_PRINT_READY/PRINT_CHECKLIST.md from verified mesh measurements."""
    by_folder: dict[str, list[MeasuredPart]] = {}
    for part in parts:
        by_folder.setdefault(part.spec.folder, []).append(part)

    total_vol = sum(p.volume_cm3 for p in parts)
    folder_meta = [
        (
            "01_WHITE_PETG_OR_ASA_STRUCTURAL",
            "Folder 01 — Structural White PETG / ASA (23 STLs)",
            "Batch these across build plates in UV-stabilized Matte/White PETG or ASA "
            "(240 °C / 80 °C bed for PETG). Zero internal supports inside rain funnel or vane bores.",
        ),
        (
            "02_WHITE_100PCT_INFILL_BALANCE",
            "Folder 02 — 100% Infill Counterweight (1 STL)",
            "Slice separately with **100% rectilinear infill** so the Weather Station One wind "
            "vane reaches neutral aerodynamic balance on its 3x8x4 mm (693ZZ/MR83ZZ) bearings.",
        ),
        (
            "03_BLACK_TPU_95A_GASKETS",
            "Folder 03 — Black TPU 95A Lid Gaskets (2 STLs)",
            "Print flat at **25 mm/s**, 100% infill / 3 perimeters, retraction minimal/off for clean "
            "IP65 compression beads inside both junction box lids.",
        ),
        (
            "04_DARK_OR_ACCENT_PETG_PARTS",
            "Folder 04 — Dark Optical Baffles & Accent PETG (6 STLs)",
            "Dark pigment suppresses stray 940 nm IR scatter inside the tipping-bucket proximity "
            "cartridge (`kapatagan_prox_sensor_cartridge.stl`) and shades the ESP32-CAM lens.",
        ),
        (
            "05_OPTICAL_DISC_2COLOR_SWAP",
            "Folder 05 — Two-Color Gray-Code Optical Disc (1 STL + 4 1:1 Templates)",
            "Slice at **0.16 mm layer height** (0.20 mm first layer), 100% infill, matte filaments. "
            "Insert filament swap (`M600`) at **Z = 0.80 mm** from **Matte Black** base to **Matte White** "
            "embossed tracks. Alternatively, bond the 1:1 laser-printed sticker from `printable_1to1_templates/`.",
        ),
    ]

    lines: list[str] = [
        "# Batangan Grid v3.0 — Complete 3D Print Pack Checklist",
        "",
        f"**Pack Contents:** **{len(parts)} watertight STLs** (including all physical multi-quantity "
        f"duplicates) + **{len(template_names)} optical 1:1 printable template files** covering both "
        f"**Bundok** (upland weather node) and **Kapatagan** (flood/rain node).  ",
        f"**Estimated Solid Polymer Volume (all 33 parts combined):** `{total_vol:.1f} cm^3` (~1.25 g/cm^3 PETG).",
        "",
        "> [!IMPORTANT]",
        "> **Owned Non-Printable Hardware Excluded:** Your 2x owned **`158 × 90 × 60 mm` IP65 ABS/PC "
        "waterproof junction boxes** (along with electronics PCBs, 7x HW-201/TCRT5000 optical modules, "
        "4x 3x8x4 mm (693ZZ/MR83ZZ) miniature bearings, M3 hardware, and solar panels) are intentionally omitted from this print folder. "
        "Zero v2 LED Halo diffusers, reed mounts, or AS5600 brackets are present.",
        "",
        "## Physical Duplicate Parts Summary",
        "",
        "| Part Family | Qty | Included Duplicate Filenames | Where Used |",
        "| :--- | :---: | :--- | :--- |",
        "| Internal Electronics Tray | **2x** | `internal_electronics_tray_1of2_Bundok.stl`, `internal_electronics_tray_2of2_Kapatagan.stl` | Both `158 × 90 × 60 mm` junction boxes |",
        "| Corner Screw Plugs (4 plugs/plate) | **2x plates (8 plugs)** | `corner_screw_plugs_x4_plate_1of2_Bundok.stl`, `corner_screw_plugs_x4_plate_2of2_Kapatagan.stl` | Conceals 4 lid corner screws per box |",
        "| IP65 Lid Perimeter Gasket (TPU) | **2x** | `junction_box_lid_gasket_tpu_1of2_Bundok.stl`, `junction_box_lid_gasket_tpu_2of2_Kapatagan.stl` | Lid groove seal on both boxes |",
        "| Anemometer Rotor Cup | **3x** | `bundok_orig_AnemoFlyer_cup_1of3.stl`, `..._2of3.stl`, `..._3of3.stl` | 3-cup rotor assembly on Bundok |",
        "",
    ]

    for folder_key, heading, intro in folder_meta:
        group_parts = by_folder.get(folder_key, [])
        lines.extend(
            [
                f"## {heading}",
                "",
                intro,
                "",
                "| Print | File | Node | Dimensions (L x W x H mm) | Vol (cm^3) | Material / Settings | Notes |",
                "| :---: | :--- | :--- | :---: | :---: | :--- | :--- |",
            ]
        )
        for p in group_parts:
            lx, ly, lz = p.extents_mm
            link = f"[`{p.spec.dest_name}`](./{p.rel_path.replace(' ', '%20')})"
            settings = f"{p.spec.material} · {p.spec.layer_height} · {p.spec.infill} · Sup: {p.spec.supports}"
            lines.append(
                f"| [ ] | {link} | {p.spec.node} | `{lx:.2f} × {ly:.2f} × {lz:.2f}` | "
                f"`{p.volume_cm3:.1f}` | {settings} | {p.spec.notes} |"
            )
        lines.append("")

    lines.extend(
        [
            "### 1:1 Optical Encoder Templates (`printable_1to1_templates/`)",
            "",
            "Print SVGs/PNGs at **100% scale (no fit-to-page)** on matte adhesive vinyl or matte cardstock:",
            "",
        ]
    )
    for name in template_names:
        rel_t = f"{TEMPLATES_SUBDIR}/{name}"
        lines.append(f"- [ ] [`{name}`](./{rel_t})")
    lines.extend(
        [
            "",
            "---",
            "*Auto-generated and watertight-verified by [`scripts/compile_3d_print_pack.py`](../scripts/compile_3d_print_pack.py).*",
            "",
        ]
    )

    checklist_path = OUT_DIR / "PRINT_CHECKLIST.md"
    checklist_path.write_text("\n".join(lines), encoding="utf-8")
    return checklist_path


def main() -> int:
    """Clean/build 3D_PRINT_READY/, copy optical templates, verify, and emit checklist."""
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    measured = [materialize_item(spec) for spec in PRINT_ITEMS]

    tmpl_dst_dir = OUT_DIR / TEMPLATES_SUBDIR
    tmpl_dst_dir.mkdir(parents=True, exist_ok=True)
    tmpl_names: list[str] = []
    for rel in OPTICAL_TEMPLATES:
        src = ROOT / rel
        if not src.is_file():
            raise FileNotFoundError(f"Missing optical template: {src}")
        shutil.copy2(src, tmpl_dst_dir / src.name)
        tmpl_names.append(src.name)

    verify_output_pack(measured)
    checklist_path = write_checklist(measured, tmpl_names)

    print(f"Compiled {len(measured)} watertight STLs + {len(tmpl_names)} templates -> {OUT_DIR}")
    print(f"Checklist written: {checklist_path}")
    for p in measured:
        lx, ly, lz = p.extents_mm
        print(f"  [OK] {p.rel_path}  ({lx:.2f} x {ly:.2f} x {lz:.2f} mm, {p.volume_cm3:.2f} cm^3)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
