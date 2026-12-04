#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Blender Cycles Runner & Product Sheet Composer
========================================================================
1. Extracts `tipping_bucket_legs` from the reference 3MF into scratch STL
2. Invokes Blender 4.5.3 LTS headless Cycles + OpenImageDenoise
3. Composes crisp, clean-titled studio product sheets in docs/images/:
   - batangan_grid_duo_hero.png
   - bundok_3d_assembly.png
   - kapatagan_3d_assembly.png
"""

from __future__ import annotations

import os
import subprocess
import trimesh
from PIL import Image, ImageDraw, ImageFont

BLENDER_EXE = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe"
SCRATCH_DIR = os.path.abspath(
    r"C:\Users\Harry\.gemini\antigravity\brain\1a31bea6-9197-4147-954b-463bc47e4d6f\scratch\blender_renders"
)
os.makedirs(SCRATCH_DIR, exist_ok=True)
os.makedirs("docs/images", exist_ok=True)


def get_font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in candidates:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def extract_reference_meshes() -> None:
    tb = trimesh.load(r"TIPPING BUCKET\Tipping bucket rain meter 100mm v2.3mf")
    legs = tb.geometry["tipping_bucket_legs"].copy()
    legs.export(os.path.join(SCRATCH_DIR, "tipping_bucket_legs.stl"))
    print("  [PREP] Extracted tipping_bucket_legs.stl for Blender import.")


def compose_hero(raw_path: str, out_path: str) -> None:
    img = Image.open(raw_path).convert("RGB")
    w, h = img.size
    header_h = 84
    footer_h = 46
    canvas = Image.new("RGB", (w, h + header_h + footer_h), (15, 23, 42))
    canvas.paste(img, (0, header_h))
    draw = ImageDraw.Draw(canvas)

    f_title = get_font(28, bold=True)
    f_sub = get_font(16, bold=False)
    f_tag = get_font(15, bold=True)

    draw.text((34, 15), "BATANGAN GRID v3.0 — TWO-NODE WEATHER & HAZARD PROTOTYPE", font=f_title, fill=(248, 250, 252))
    draw.text((34, 50), "Seamless 158×90×60 mm IP65 Junction Box Fit  ·  Exposed 2 mm Black TPU Seam  ·  Dual Bosch BMP280  ·  7× IR Proximity Sensing",
              font=f_sub, fill=(148, 163, 184))

    # Footer callouts (Left = Kapatagan rotated for front window; Right = Bundok)
    draw.text((140, h + header_h + 12), "KAPATAGAN NODE (Dual-Prox Rain Window / River Column / Eye Cam)", font=f_tag, fill=(110, 231, 183))
    draw.text((880, h + header_h + 12), "BUNDOK NODE (Wind Gray-Code / Anemometer / Climate / AC Rig)", font=f_tag, fill=(147, 197, 253))
    canvas.save(out_path, optimize=True)
    print(f"  [OUT] {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def compose_sheet(prefix: str, out_path: str, title: str, subtitle: str, labels: list[str]) -> None:
    panels = [Image.open(os.path.join(SCRATCH_DIR, f"{prefix}_{i}.png")).convert("RGB") for i in range(4)]
    pw, ph = panels[0].size
    pad = 16
    hdr_h = 86
    lbl_h = 34
    cw = pw * 2 + pad * 3
    ch = hdr_h + (ph + lbl_h) * 2 + pad * 3

    canvas = Image.new("RGB", (cw, ch), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_title = get_font(26, bold=True)
    f_sub = get_font(15, bold=False)
    f_lbl = get_font(16, bold=True)

    draw.text((pad + 8, 14), title, font=f_title, fill=(248, 250, 252))
    draw.text((pad + 8, 50), subtitle, font=f_sub, fill=(148, 163, 184))

    coords = [
        (pad, hdr_h + pad),
        (pad * 2 + pw, hdr_h + pad),
        (pad, hdr_h + pad * 2 + ph + lbl_h),
        (pad * 2 + pw, hdr_h + pad * 2 + ph + lbl_h),
    ]
    for idx, (x0, y0) in enumerate(coords):
        draw.rectangle([x0, y0, x0 + pw, y0 + lbl_h], fill=(30, 41, 59))
        draw.text((x0 + 14, y0 + 7), labels[idx], font=f_lbl, fill=(226, 232, 240))
        canvas.paste(panels[idx], (x0, y0 + lbl_h))

    canvas.save(out_path, optimize=True)
    print(f"  [OUT] {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def main() -> None:
    print("=== Running Blender 4.5.3 LTS Cycles Studio Render Pipeline ===")
    extract_reference_meshes()
    cmd = [
        BLENDER_EXE,
        "--background",
        "--factory-startup",
        "--python", os.path.abspath("scripts/render_blender_studio.py"),
        "--", SCRATCH_DIR,
    ]
    res = subprocess.run(cmd, check=True)
    assert res.returncode == 0

    compose_hero(os.path.join(SCRATCH_DIR, "duo_hero_raw.png"), "docs/images/batangan_grid_duo_hero.png")
    compose_sheet(
        "bundok", "docs/images/bundok_3d_assembly.png",
        "BUNDOK NODE — 3D STUDIO RENDER (PROXIMITY WIND STATION + CLIMATE COLLAR)",
        "Seamless 158×90×60 mm IP65 Box  ·  4× Staggered Gray-Code Vane + 8-Stripe Anemo  ·  Louvered BMP280/DHT22 + Isolated MQ135 + Kuryente Panel",
        [
            "1. Front-Right 3/4 Hero (Assembled)",
            "2. Rear-Left 3/4 View (Isolated MQ135 Wing & Louvers)",
            "3. Open Optical Wind Bar (Gray-Code & Speed Discs + 5× TCRT5000)",
            "4. Exploded Vertical Integration Stack (Tray, 98×68 PCB, TPU Seam)",
        ],
    )
    compose_sheet(
        "kap", "docs/images/kapatagan_3d_assembly.png",
        "KAPATAGAN NODE — 3D STUDIO RENDER (PROXIMITY TIPPING BUCKET + RIVER & EYE DOCK)",
        "Seamless 158×90×60 mm IP65 Box  ·  Dry Rear Dual-TCRT5000 Bucket + Real 82.17 cm² Funnel  ·  Louvered BMP280 + Ø75 mm River Column + Eye Cam",
        [
            "1. Front-Right 3/4 Hero (Clear Window, River Column & Eye Pod)",
            "2. Rear-Left 3/4 View (Louvered BMP280 Bay & Drain Spouts)",
            "3. Cutaway Proximity Mechanism (White Flag & Dry Dual-TCRT5000 Cartridge)",
            "4. Exploded Vertical Integration Stack (Tray, 98×68 PCB, 470 µF Cap, TPU Seam)",
        ],
    )
    print("\n[SUCCESS] All photorealistic Cycles studio renders saved to docs/images/.")


if __name__ == "__main__":
    main()
