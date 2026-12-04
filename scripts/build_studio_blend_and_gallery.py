#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Organized .blend Studio Builder & Multi-Angle Renderer
================================================================================
Invoked headless by scripts/run_whole_setup_renders.py:
  blender.exe --background --factory-startup --python scripts/build_studio_blend_and_gallery.py -- <scratch_dir>

Outputs:
  1. cad/batangan_grid_v3_studio.blend   (Self-contained Blender 4.5 scene w/ named collections & 6 cameras)
  2. docs/images/batangan_grid_duo_hero.png  (via raw -> composed header/footer)
  3. docs/images/whole_setup_rear_34.png
  4. docs/images/whole_setup_top_overview.png
  5. docs/images/whole_setup_low_hero.png
  6. docs/images/whole_setup_side_profile.png
  7. docs/images/whole_setup_collar_closeup.png
"""

from __future__ import annotations

import math
import os
import sys
import bpy
from mathutils import Euler, Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import render_blender_studio as rbs

argv = sys.argv
scratch_dir = argv[argv.index("--") + 1] if "--" in argv else os.path.abspath("scratch_render")
os.makedirs(scratch_dir, exist_ok=True)
ROOT = os.path.abspath(".")
rbs.scratch_dir = scratch_dir


def make_collection(name: str, parent_col=None):
    col = bpy.data.collections.new(name)
    if parent_col is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent_col.children.link(col)
    return col


def move_to_collection(obj, target_col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target_col.objects.link(obj)


def move_tree_to_collection(root_obj, target_col):
    move_to_collection(root_obj, target_col)
    for ch in root_obj.children_recursive:
        move_to_collection(ch, target_col)


def create_named_camera(name: str, cam_loc, target_loc, lens_mm: float, col):
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    col.objects.link(cam_obj)
    cam_obj.location = cam_loc
    direction = Vector(target_loc) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam_obj


def add_area_light(name: str, loc, target, energy: float, sx: float, sy: float, color, col):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.shape = "RECTANGLE"
    ldata.size = sx
    ldata.size_y = sy
    ldata.color = color
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    col.objects.link(lobj)
    lobj.location = loc
    direction = Vector(target) - Vector(loc)
    lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return lobj


def build_complete_studio_scene():
    scene, mats = rbs.reset_scene(samples=42, res_x=1440, res_y=840)

    # Create organized Outliner collections
    col_stage = make_collection("01_Studio_Stage")
    col_kap   = make_collection("02_Kapatagan_Node")
    col_bun   = make_collection("03_Bundok_Node")
    col_cams  = make_collection("04_Cameras")

    # Move floor & 3 base lights into 01_Studio_Stage, and add Top + Rear fill softboxes
    for obj in list(scene.collection.objects):
        move_to_collection(obj, col_stage)
    add_area_light("TopSoftLight",  (0.0, 0.0, 1.65),   (0.0, 0.0, 0.15), 55.0, 2.2, 1.5, (0.98, 0.99, 1.0), col_stage)
    add_area_light("RearFillLight", (-0.85, 1.25, 1.0), (0.0, 0.0, 0.15), 48.0, 1.6, 1.1, (0.94, 0.97, 1.0), col_stage)

    # Build Kapatagan at (-0.13, 0, 0) rotated 180 deg around Z (includes internal PCB + 470 uF cap + 18650 + 2x TCRT5000)
    kap_root = rbs.build_kapatagan_node(mats, (-0.13, 0.0, 0.0), explode=False, cutaway_bucket=False)
    kap_root.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
    rbs.add_internal_electronics_visuals(kap_root, mats, is_kapatagan=True, explode=False)
    rbs.add_box("K_TCRT_RAIN_L", (0.014, 0.008, 0.031), (-0.008, -0.021, 0.163), mats["graphite"], parent=kap_root)
    rbs.add_box("K_TCRT_RAIN_R", (0.014, 0.008, 0.031), (+0.008, -0.021, 0.163), mats["graphite"], parent=kap_root)
    move_tree_to_collection(kap_root, col_kap)

    # Build Bundok at (+0.20, 0, 0) facing -Y (includes internal PCB + 18650 + 5x TCRT5000 inside pods)
    bun_root = rbs.build_bundok_node(mats, (0.20, 0.0, 0.0), explode=False, cutaway_wind=False)
    rbs.add_internal_electronics_visuals(bun_root, mats, is_kapatagan=False, explode=False)
    wb = (-0.110, 0.0, 0.168)
    for t_ang, rc in ((0, 0.013), (90, 0.019), (180, 0.025), (270, 0.031)):
        sx = wb[0] + rc * math.sin(math.radians(t_ang))
        sy = wb[1] + rc * math.cos(math.radians(t_ang))
        rbs.add_box(f"B_TCRT_{t_ang}", (0.014, 0.008, 0.030), (sx, sy, wb[2] - 0.006), mats["cobalt_blue"], rot_deg=(0, 0, -t_ang), parent=bun_root)
    rbs.add_box("B_TCRT_SPD", (0.014, 0.008, 0.030), (0.090, 0.016, wb[2] - 0.006), mats["cobalt_blue"], parent=bun_root)
    move_tree_to_collection(bun_root, col_bun)

    # Create 6 named multi-angle cameras for whole-setup viewing & rendering
    cam_specs = [
        ("Cam_01_Hero_Front",     (0.02, -1.06, 0.44),  (0.01, 0.00, 0.175), 42.0, None),
        ("Cam_02_Rear_34",        (-0.50, 1.02, 0.46),  (0.02, 0.00, 0.170), 39.0, os.path.join(ROOT, "docs/images/whole_setup_rear_34.png")),
        ("Cam_03_Top_Overview",   (0.03, -0.56, 0.98),  (0.01, 0.02, 0.145), 37.0, os.path.join(ROOT, "docs/images/whole_setup_top_overview.png")),
        ("Cam_04_Low_Hero",       (-0.34, -0.98, 0.19), (0.02, 0.00, 0.165), 42.0, os.path.join(ROOT, "docs/images/whole_setup_low_hero.png")),
        ("Cam_05_Right_Profile",  (0.94, -0.54, 0.36),  (0.04, 0.00, 0.165), 39.0, os.path.join(ROOT, "docs/images/whole_setup_side_profile.png")),
        ("Cam_06_Closeup_Details",(0.03, -0.62, 0.22),  (0.03, 0.00, 0.115), 50.0, os.path.join(ROOT, "docs/images/whole_setup_collar_closeup.png")),
    ]
    cams = {}
    for cname, cloc, tloc, lens, _ in cam_specs:
        cams[cname] = create_named_camera(cname, cloc, tloc, lens, col_cams)

    scene.camera = cams["Cam_01_Hero_Front"]
    bpy.context.view_layer.update()

    # Save self-contained Blender 4.5 .blend file
    os.makedirs(os.path.join(ROOT, "cad"), exist_ok=True)
    blend_path = os.path.join(ROOT, "cad", "batangan_grid_v3_studio.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path, compress=True)
    print(f"  [BLEND] Saved complete studio scene: {blend_path}")

    # Render all 6 camera views cleanly
    # 1. Duo Hero raw (1600x920, 48 samples)
    scene.camera = cams["Cam_01_Hero_Front"]
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 920
    scene.cycles.samples = 48
    scene.render.filepath = os.path.join(scratch_dir, "duo_hero_raw.png")
    bpy.ops.render.render(write_still=True)
    print("  [BLENDER] Rendered Cam_01_Hero_Front -> duo_hero_raw.png")

    # 2. Whole-Setup Gallery & Closeup standalone views (1440x840, 40 samples)
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 840
    scene.cycles.samples = 40
    for cname, _, _, _, out_path in cam_specs[1:]:
        scene.camera = cams[cname]
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"  [BLENDER] Rendered {cname} -> {os.path.basename(out_path)}")


if __name__ == "__main__":
    build_complete_studio_scene()
