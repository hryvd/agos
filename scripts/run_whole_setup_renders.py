#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Whole-Setup .blend & Multi-Angle Gallery Runner
=========================================================================
1. Ensures reference tipping_bucket_legs.stl is extracted to scratch
2. Invokes Blender 4.5.3 LTS to build cad/batangan_grid_v3_studio.blend and render 6 camera views
3. Composes docs/images/batangan_grid_duo_hero.png and docs/images/whole_setup_gallery.png (2x2)
4. Verifies cad/batangan_grid_v3_studio.blend reloads cleanly in Blender 4.5.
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
    for p in (
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ):
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def extract_legs() -> None:
    dst = os.path.join(SCRATCH_DIR, "tipping_bucket_legs.stl")
    if not os.path.isfile(dst):
        tb = trimesh.load(r"TIPPING BUCKET\Tipping bucket rain meter 100mm v2.3mf")
        tb.geometry["tipping_bucket_legs"].copy().export(dst)


def compose_hero(raw_path: str, out_path: str) -> None:
    img = Image.open(raw_path).convert("RGB")
    w, h = img.size
    header_h, footer_h = 84, 46
    canvas = Image.new("RGB", (w, h + header_h + footer_h), (15, 23, 42))
    canvas.paste(img, (0, header_h))
    draw = ImageDraw.Draw(canvas)
    f_t, f_s, f_tag = get_font(28, True), get_font(16, False), get_font(15, True)
    draw.text((34, 15), "BATANGAN GRID v3.0 — TWO-NODE WEATHER & HAZARD PROTOTYPE", font=f_t, fill=(248, 250, 252))
    draw.text((34, 50), "Seamless 158×90×60 mm IP65 Junction Box Fit  ·  Exposed 2 mm Black TPU Seam  ·  Dual Bosch BMP280  ·  7× IR Proximity Sensing",
              font=f_s, fill=(148, 163, 184))
    draw.text((140, h + header_h + 12), "KAPATAGAN NODE (Dual-Prox Rain Window / River Column / Eye Cam)", font=f_tag, fill=(110, 231, 183))
    draw.text((880, h + header_h + 12), "BUNDOK NODE (Wind Gray-Code / Anemometer / Climate / AC Rig)", font=f_tag, fill=(147, 197, 253))
    canvas.save(out_path, optimize=True)
    print(f"  [OUT] {out_path} ({canvas.size[0]}x{canvas.size[1]})")


def compose_gallery() -> None:
    paths = [
        ("1. Rear-Left 3/4 View (Eye Cam Pod, Louvered BMP280, Drain Spouts & MQ135 Wing)", "docs/images/whole_setup_rear_34.png"),
        ("2. Elevated Top-Down Overview (Bench Footprint, 82.17 cm² Funnel, River Cap & Wind Bar)", "docs/images/whole_setup_top_overview.png"),
        ("3. Low-Angle Tabletop Hero (158×90×60 IP65 Boxes, 2 mm TPU Seams & Acrylic Window)", "docs/images/whole_setup_low_hero.png"),
        ("4. Right-Side Profile (Kuryente 12 V AC Low-Voltage Bezel, Cups & River Column)", "docs/images/whole_setup_side_profile.png"),
    ]
    pw, ph = 960, 560
    pad, hdr_h, lbl_h = 16, 86, 34
    cw = pw * 2 + pad * 3
    ch = hdr_h + (ph + lbl_h) * 2 + pad * 3
    canvas = Image.new("RGB", (cw, ch), (15, 23, 42))
    draw = ImageDraw.Draw(canvas)
    f_t, f_s, f_l = get_font(26, True), get_font(15, False), get_font(15, True)

    draw.text((pad + 8, 14), "BATANGAN GRID v3.0 — WHOLE TWO-NODE SETUP MULTI-ANGLE STUDIO GALLERY", font=f_t, fill=(248, 250, 252))
    draw.text((pad + 8, 50), "Rendered directly from cad/batangan_grid_v3_studio.blend in Blender 4.5.3 LTS Cycles (OpenImageDenoise)",
              font=f_s, fill=(148, 163, 184))

    coords = [
        (pad, hdr_h + pad),
        (pad * 2 + pw, hdr_h + pad),
        (pad, hdr_h + pad * 2 + ph + lbl_h),
        (pad * 2 + pw, hdr_h + pad * 2 + ph + lbl_h),
    ]
    for idx, (label, img_p) in enumerate(paths):
        x0, y0 = coords[idx]
        im = Image.open(img_p).convert("RGB").resize((pw, ph), Image.Resampling.LANCZOS)
        draw.rectangle([x0, y0, x0 + pw, y0 + lbl_h], fill=(30, 41, 59))
        draw.text((x0 + 12, y0 + 7), label, font=f_l, fill=(226, 232, 240))
        canvas.paste(im, (x0, y0 + lbl_h))

    out_g = "docs/images/whole_setup_gallery.png"
    canvas.save(out_g, optimize=True)
    print(f"  [OUT] {out_g} ({canvas.size[0]}x{canvas.size[1]})")


def main() -> None:
    extract_legs()
    cmd = [
        BLENDER_EXE, "--background", "--factory-startup",
        "--python", os.path.abspath("scripts/build_studio_blend_and_gallery.py"),
        "--", SCRATCH_DIR,
    ]
    subprocess.run(cmd, check=True)
    compose_hero(os.path.join(SCRATCH_DIR, "duo_hero_raw.png"), "docs/images/batangan_grid_duo_hero.png")
    compose_gallery()

    # Verify .blend reloads cleanly
    chk = [
        BLENDER_EXE, "--background", "--factory-startup",
        os.path.abspath("cad/batangan_grid_v3_studio.blend"),
        "--python-expr",
        "import bpy; print('BLEND VERIFY -> objects:', len(bpy.data.objects), 'cameras:', len(bpy.data.cameras), 'collections:', [c.name for c in bpy.data.collections])",
    ]
    subprocess.run(chk, check=True)


if __name__ == "__main__":
    main()
