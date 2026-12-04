#!/usr/bin/env python3
"""
Batangan Grid Version 3 — Blender 4.5.3 LTS Cycles Studio Renderer
==================================================================
Invoked headless by scripts/render_3d_studio.py:
  blender.exe --background --factory-startup --python scripts/render_blender_studio.py -- <scratch_dir>

Renders photorealistic Cycles (CPU + OpenImageDenoise + AgX) PNG panels for:
  1. duo_hero_raw.png       (1600x920 Bundok + Kapatagan side-by-side)
  2. bundok_panel_0..3.png  (960x560 x 4: Front 3/4, Rear 3/4, Wind Bar Open Optical, Exploded Stack)
  3. kap_panel_0..3.png     (960x560 x 4: Front 3/4, Rear 3/4, Dry Prox Bucket Cutaway, Exploded Stack)
"""

from __future__ import annotations

import math
import os
import sys
import bpy
from mathutils import Euler, Vector

# Scratch dir passed after "--"
argv = sys.argv
scratch_dir = argv[argv.index("--") + 1] if "--" in argv else os.path.abspath("scratch_render")
os.makedirs(scratch_dir, exist_ok=True)
ROOT = os.path.abspath(".")


# ---------------------------------------------------------------------------
# Material Library (PBR Principled BSDF)
# ---------------------------------------------------------------------------
def make_mat(name: str, rgba, roughness: float = 0.38, metallic: float = 0.0,
             transmission: float = 0.0, ior: float = 1.49, coat: float = 0.0, alpha: float = 1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (rgba[0], rgba[1], rgba[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    bsdf.inputs["IOR"].default_value = ior
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    return mat


def build_materials():
    return {
        "jbox_abs":     make_mat("IP65_ABS_Grey",    (0.32, 0.36, 0.41), roughness=0.34, coat=0.10),
        "white_petg":   make_mat("White_PETG_ASA",   (0.84, 0.86, 0.89), roughness=0.38, coat=0.08),
        "pure_white":   make_mat("Matte_White_Opt",  (0.92, 0.93, 0.95), roughness=0.52),
        "tpu_black":    make_mat("Black_TPU_Seal",   (0.015, 0.018, 0.022), roughness=0.82),
        "opt_black":    make_mat("Matte_Optical_Blk",(0.015, 0.017, 0.020), roughness=0.90),
        "cobalt_blue":  make_mat("Anodized_Blue",    (0.10, 0.34, 0.68), roughness=0.36, coat=0.15),
        "graphite":     make_mat("Dark_Graphite",    (0.11, 0.13, 0.16), roughness=0.42),
        "amber_legs":   make_mat("Bucket_Amber",     (0.84, 0.40, 0.06), roughness=0.40),
        "tray_grey":    make_mat("Sled_Grey",        (0.45, 0.49, 0.54), roughness=0.45),
        "pcb_green":    make_mat("PCB_Emerald",      (0.03, 0.28, 0.11), roughness=0.28, coat=0.25),
        "gold_metal":   make_mat("PCB_Gold_Metal",   (0.86, 0.68, 0.24), roughness=0.22, metallic=0.92),
        "cell_blue":    make_mat("LiIon_18650",      (0.10, 0.36, 0.82), roughness=0.28, coat=0.18),
        "clear_acrylic":make_mat("Clear_Acrylic",    (0.88, 0.95, 1.00), roughness=0.04, transmission=0.92, ior=1.49),
        "water_cyan":   make_mat("River_Water",      (0.10, 0.56, 0.84), roughness=0.06, transmission=0.80, ior=1.333),
        "floor_matte":  make_mat("Studio_Floor",     (0.10, 0.12, 0.15), roughness=0.62),
    }


# ---------------------------------------------------------------------------
# Scene Reset & Studio Lighting Setup
# ---------------------------------------------------------------------------
def reset_scene(samples: int = 44, res_x: int = 960, res_y: int = 560):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = build_materials()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 3
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 4

    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    # Tone mapping
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
        scene.view_settings.look = "Medium High Contrast"
    scene.view_settings.exposure = -0.25

    # World background (seamless studio dark backdrop matching floor shadow gradient)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.045, 0.055, 0.075, 1.0)
    bg.inputs["Strength"].default_value = 0.25

    # Curved studio cyclorama floor (size 28 m eliminates horizon cut line!)
    bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, -0.0005))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.data.materials.append(mats["floor_matte"])

    # 3-Point Studio Area Lighting explicitly aimed at (0, 0, 0.14) via to_track_quat
    def add_area(name, loc, target, energy, size_x, size_y, color=(1.0, 1.0, 1.0)):
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.shape = "RECTANGLE"
        ldata.size = size_x
        ldata.size_y = size_y
        ldata.color = color
        lobj = bpy.data.objects.new(name=name, object_data=ldata)
        scene.collection.objects.link(lobj)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    # Key (high front-left warm neutral)
    add_area("KeyLight", (-0.9, -1.1, 1.4), (0.0, 0.0, 0.15), 55.0, 1.2, 1.2, (1.0, 0.98, 0.95))
    # Fill (soft cool front-right)
    add_area("FillLight", (1.2, -0.9, 0.8), (0.0, 0.0, 0.15), 24.0, 1.6, 1.2, (0.88, 0.94, 1.0))
    # Rim (crisp rear silhouette highlight)
    add_area("RimLight", (0.0, 1.2, 1.15), (0.0, 0.0, 0.16), 70.0, 1.8, 0.8, (1.0, 1.0, 1.0))
    return scene, mats


# ---------------------------------------------------------------------------
# Import & Primitive Builders
# ---------------------------------------------------------------------------
def import_stl(rel_path: str, mat, loc=(0, 0, 0), rot_deg=(0, 0, 0),
               name: str | None = None, parent=None, scale=(1, 1, 1), smooth_deg: float = 38.0):
    abs_p = rel_path if os.path.isabs(rel_path) else os.path.join(ROOT, rel_path)
    bpy.ops.wm.stl_import(filepath=abs_p, global_scale=0.001)
    obj = bpy.context.active_object
    if name:
        obj.name = name
    # Preserve the 0.001 mm->m scale applied by stl_import!
    obj.scale = (obj.scale[0] * scale[0], obj.scale[1] * scale[1], obj.scale[2] * scale[2])
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.location = loc
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    # Smooth curved faces + crisp hard edges via EdgeSplit
    if len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(smooth_deg)
    mod.use_edge_angle = True
    if parent is not None:
        obj.parent = parent
    return obj


def add_box(name: str, dims_m, loc, mat, rot_deg=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dims_m
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cylinder(name: str, radius_m: float, depth_m: float, loc, mat, rot_deg=(0, 0, 0), parent=None, segs: int = 48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius_m, depth=depth_m, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.data.materials.append(mat)
    if len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    mod = obj.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(40)
    if parent is not None:
        obj.parent = parent
    return obj


def add_hollow_tube(name: str, od_m: float, wall_m: float, height_m: float, loc, mat, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=od_m / 2.0, depth=height_m,
                                        location=(loc[0], loc[1], loc[2] + height_m / 2.0))
    outer = bpy.context.active_object
    outer.name = name
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=od_m / 2.0 - wall_m, depth=height_m + 0.01,
                                        location=(loc[0], loc[1], loc[2] + height_m / 2.0))
    inner = bpy.context.active_object
    bool_mod = outer.modifiers.new(name="Hollow", type="BOOLEAN")
    bool_mod.operation = "DIFFERENCE"
    bool_mod.object = inner
    bpy.context.view_layer.objects.active = outer
    bpy.ops.object.modifier_apply(modifier="Hollow")
    bpy.data.objects.remove(inner, do_unlink=True)
    outer.data.materials.append(mat)
    if len(outer.data.polygons) > 0:
        outer.data.polygons.foreach_set("use_smooth", [True] * len(outer.data.polygons))
    mod = outer.modifiers.new(name="EdgeSplit", type="EDGE_SPLIT")
    mod.split_angle = math.radians(40)
    if parent is not None:
        outer.parent = parent
    return outer


def add_camera(cam_loc, target_loc, lens_mm: float = 42.0):
    cam_data = bpy.data.cameras.new("RenderCam")
    cam_data.lens = lens_mm
    cam_data.clip_start = 0.01
    cam_data.clip_end = 50.0
    cam_obj = bpy.data.objects.new("RenderCam", cam_data)
    bpy.context.scene.collection.objects.link(cam_obj)
    cam_obj.location = cam_loc

    # Direct analytic quaternion aiming (never fails in headless background mode)
    direction = Vector(target_loc) - Vector(cam_loc)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam_obj
    bpy.context.view_layer.update()
    return cam_obj


def add_internal_electronics_visuals(root_empty, mats, is_kapatagan: bool, explode: bool = False):
    """Adds clean 98x68 mm PCB + ESP32-S3 shield + USB-C + 18650 cell inside/above the tray."""
    dz_pcb = 0.095 if explode else 0.015
    dz_bat = 0.102 if explode else 0.021
    pcb = add_box("CorePCB_98x68", (0.098, 0.068, 0.0016), (-0.018, 0.0, dz_pcb), mats["pcb_green"], parent=root_empty)
    esp = add_box("ESP32_S3_Shield", (0.0154, 0.0205, 0.0028), (-0.018, 0.023, dz_pcb + 0.0022), mats["gold_metal"], parent=root_empty)
    usb = add_box("USB_C_Port", (0.009, 0.009, 0.0032), (-0.064, 0.0, dz_pcb + 0.0024), mats["gold_metal"], parent=root_empty)
    bat = add_cylinder("Cell_18650", 0.0092, 0.065, (0.052, 0.0, dz_bat), mats["cell_blue"], rot_deg=(0, 90, 90), parent=root_empty)
    if is_kapatagan:
        add_box("BulkCap_470uF", (0.008, 0.008, 0.012), (0.012, -0.018, dz_pcb + 0.0068), mats["cobalt_blue"], parent=root_empty)
    return [pcb, esp, usb, bat]


def add_corner_plugs(root_empty, mats, z_top_m: float):
    objs = []
    for i, sx in enumerate((-0.073, 0.073)):
        for j, sy in enumerate((-0.039, 0.039)):
            objs.append(add_cylinder(f"Plug_{i}_{j}", 0.0047, 0.0022, (sx, sy, z_top_m), mats["white_petg"], parent=root_empty, segs=24))
    return objs


# ---------------------------------------------------------------------------
# Node Builders (Exact CAD Assembly Coordinates)
# ---------------------------------------------------------------------------
def build_bundok_node(mats, offset_xyz=(0.0, 0.0, 0.0), explode: bool = False, cutaway_wind: bool = False):
    root = bpy.data.objects.new("BundokRoot", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = offset_xyz

    # Stack offsets in meters (lifted above JBox in exploded mode so PCB & 18650 are fully visible)
    z_tray  = 0.075 if explode else 0.0
    z_gask  = 0.122 if explode else 0.0
    z_col   = 0.155 if explode else 0.0
    z_wbot  = 0.235 if explode else 0.0
    z_discs = 0.285 if explode else (0.028 if cutaway_wind else 0.0)
    z_wtop  = 0.335 if explode else (0.110 if cutaway_wind else 0.0)
    z_rotors= 0.385 if explode else (0.075 if cutaway_wind else 0.0)

    import_stl("cad/shared_3d/junction_box_158x90x60_ref.stl", mats["jbox_abs"], (0, 0, 0), name="B_JBox", parent=root)
    import_stl("cad/shared_3d/internal_electronics_tray.stl", mats["tray_grey"], (0, 0, z_tray), name="B_Tray", parent=root)
    if explode:
        add_internal_electronics_visuals(root, mats, is_kapatagan=False, explode=True)
    import_stl("cad/shared_3d/junction_box_lid_gasket_tpu.stl", mats["tpu_black"], (0, 0, z_gask), name="B_Gasket", parent=root)
    import_stl("cad/bundok_3d/bundok_junction_climate_collar.stl", mats["white_petg"], (0, 0, z_col), name="B_Collar", parent=root)
    add_corner_plugs(root, mats, 0.072 + z_col)
    import_stl("cad/bundok_3d/bundok_nameplate.stl", mats["cobalt_blue"], (0.0, -0.049, 0.068 + z_col), rot_deg=(90, 0, 0), name="B_Nameplate", parent=root)
    import_stl("cad/bundok_3d/bundok_kuryente_side_panel.stl", mats["graphite"], (0.015 if explode else 0.0, 0, 0), name="B_KuryentePanel", parent=root)

    # Wind bar base (mast stem centered at X=110, Z=-44 -> shifted by (-0.110, 0, +0.168))
    wb = (-0.110, 0.0, 0.168)
    import_stl("cad/bundok_3d/bundok_wind_bar_bottom.stl", mats["white_petg"], (wb[0], wb[1], wb[2] + z_wbot), name="B_WindBot", parent=root)

    # Visual 5x TCRT5000 blue/graphite sensor modules standing upright inside pods when cutaway_wind or exploded
    if cutaway_wind or explode:
        for t_ang, rc in ((0, 0.013), (90, 0.019), (180, 0.025), (270, 0.031)):
            sx = wb[0] + rc * math.sin(math.radians(t_ang))
            sy = wb[1] + rc * math.cos(math.radians(t_ang))
            add_box(f"TCRT_{t_ang}", (0.014, 0.008, 0.030), (sx, sy, wb[2] + z_wbot - 0.006), mats["cobalt_blue"], rot_deg=(0, 0, -t_ang), parent=root)
        add_box("TCRT_SPD", (0.014, 0.008, 0.030), (0.090, 0.016, wb[2] + z_wbot - 0.006), mats["cobalt_blue"], parent=root)

    if not cutaway_wind:
        import_stl("cad/bundok_3d/bundok_wind_bar_top.stl", mats["white_petg"], (wb[0], wb[1], wb[2] + z_wtop), name="B_WindTop", parent=root)

    # Optical hubs & 2-color disc (place GrayDisc on TOP of hub plate Z=13.0 mm & color raised relief sectors white!)
    import_stl("cad/bundok_3d/bundok_vane_gray_disc_hub.stl", mats["cobalt_blue"], (wb[0], wb[1], wb[2] + z_discs), name="B_VaneHub", parent=root)
    gdisc = import_stl("cad/bundok_3d/bundok_gray_code_disc_2color.stl", mats["opt_black"], (wb[0], wb[1], wb[2] + 0.0130 + z_discs), name="B_GrayDisc", parent=root)
    gdisc.data.materials.append(mats["pure_white"])
    for poly in gdisc.data.polygons:
        if poly.center.z > 0.00082:
            poly.material_index = 1
    import_stl("cad/bundok_3d/bundok_anemo_speed_disc_hub.stl", mats["cobalt_blue"], (0.090, 0.0, wb[2] + z_discs), name="B_AnemoHub", parent=root)
    # 8-stripe black/white speed disc visual on anemometer disc
    if cutaway_wind or explode:
        add_cylinder("AnemoStripeBase", 0.0225, 0.001, (0.090, 0.0, wb[2] + 0.0132 + z_discs), mats["opt_black"], parent=root, segs=48)
        for sk in range(8):
            ang = sk * 45.0
            rx = 0.090 + 0.016 * math.cos(math.radians(ang))
            ry = 0.016 * math.sin(math.radians(ang))
            add_box(f"AnemoW_{sk}", (0.010, 0.0055, 0.0012), (rx, ry, wb[2] + 0.0136 + z_discs), mats["pure_white"], rot_deg=(0, 0, ang), parent=root)

    # Upper rotor mating + Existing Vane & Anemometer Cups
    if not cutaway_wind:
        ws = "weather-station-one-part-5-the-wind-vane-and-anemometer-model_files"
        import_stl(f"{ws}/Vane.stl", mats["white_petg"], (wb[0], wb[1], wb[2] + z_rotors), name="B_Vane", parent=root)
        import_stl(f"{ws}/VaneTip.stl", mats["cobalt_blue"], (wb[0], wb[1], wb[2] + z_rotors), name="B_VaneTip", parent=root)
        import_stl(f"{ws}/AnemoFlyersMount.stl", mats["white_petg"], (0.090, 0.0, wb[2] + z_rotors), name="B_AnemoMount", parent=root)
        for k in range(3):
            import_stl(f"{ws}/AnemoFlyer.stl", mats["white_petg"], (0.090, 0.0, wb[2] + z_rotors),
                       rot_deg=(0, 0, k * 120.0), name=f"B_Cup_{k}", parent=root)
    return root


def build_kapatagan_node(mats, offset_xyz=(0.0, 0.0, 0.0), explode: bool = False, cutaway_bucket: bool = False):
    root = bpy.data.objects.new("KapataganRoot", None)
    bpy.context.scene.collection.objects.link(root)
    root.location = offset_xyz

    z_tray  = 0.075 if explode else 0.0
    z_gask  = 0.122 if explode else 0.0
    z_col   = 0.155 if explode else 0.0
    z_mech  = 0.215 if explode else 0.0
    z_bkt   = 0.255 if explode else 0.0
    z_slv   = 0.305 if explode else 0.0
    z_fnl   = 0.365 if explode else 0.0

    import_stl("cad/shared_3d/junction_box_158x90x60_ref.stl", mats["jbox_abs"], (0, 0, 0), name="K_JBox", parent=root)
    import_stl("cad/shared_3d/internal_electronics_tray.stl", mats["tray_grey"], (0, 0, z_tray), name="K_Tray", parent=root)
    if explode:
        add_internal_electronics_visuals(root, mats, is_kapatagan=True, explode=True)
    import_stl("cad/shared_3d/junction_box_lid_gasket_tpu.stl", mats["tpu_black"], (0, 0, z_gask), name="K_Gasket", parent=root)
    import_stl("cad/kapatagan_3d/kapatagan_junction_drain_collar.stl", mats["white_petg"], (0, 0, z_col), name="K_Collar", parent=root)
    add_corner_plugs(root, mats, 0.084 + z_col)
    import_stl("cad/kapatagan_3d/kapatagan_nameplate.stl", mats["cobalt_blue"], (0.0, +0.0362, 0.101 + z_slv), rot_deg=(90, 0, 180), name="K_Nameplate", parent=root)

    # Tipping bucket mechanism (shifted (0, -12.5, +112.0))
    legs_stl = os.path.join(scratch_dir, "tipping_bucket_legs.stl")
    import_stl(legs_stl, mats["amber_legs"], (0.0, -0.0125, 0.112 + z_mech), name="K_Legs", parent=root)
    import_stl("cad/kapatagan_3d/kapatagan_tipping_bucket_prox.stl", mats["pure_white"], (0.0, 0.0, 0.112 + z_bkt), name="K_BucketProx", parent=root)
    import_stl("cad/kapatagan_3d/kapatagan_prox_sensor_cartridge.stl", mats["cobalt_blue"], (0.0, 0.0, z_mech), name="K_ProxCartridge", parent=root)

    # Show dual TCRT5000 sensors inside cartridge for cutaway/exploded clarity
    if cutaway_bucket or explode:
        add_box("TCRT_RAIN_L", (0.014, 0.008, 0.031), (-0.008, -0.021, 0.163 + z_mech), mats["graphite"], parent=root)
        add_box("TCRT_RAIN_R", (0.014, 0.008, 0.031), (+0.008, -0.021, 0.163 + z_mech), mats["graphite"], parent=root)

    if not cutaway_bucket:
        import_stl("cad/kapatagan_3d/kapatagan_enclosure_sleeve_window.stl", mats["white_petg"], (0, 0, z_slv), name="K_Sleeve", parent=root)
        # Clear acrylic front viewing window pane (at Y=+0.0354, Z=0.144)
        add_box("K_AcrylicWindow", (0.078, 0.002, 0.046), (0.0, 0.0352, 0.144 + z_slv), mats["clear_acrylic"], parent=root)
        import_stl("TIPPING BUCKET/tipping bucket_funnel.stl", mats["white_petg"], (0.0, -0.0125, 0.112 + z_fnl), name="K_Funnel", parent=root)
        import_stl("cad/kapatagan_3d/kapatagan_funnel_debris_screen.stl", mats["graphite"], (0.0, 0.0, 0.198 + z_fnl), name="K_DebrisScreen", parent=root)

    # River & Eye Dock + Acrylic Column + Water + Ultrasonic Cap + Eye Pod (skip river dock in bucket close-up)
    if not cutaway_bucket:
        z_cap = 0.045 if explode else 0.0
        import_stl("cad/kapatagan_3d/kapatagan_river_eye_dock.stl", mats["white_petg"], (0, 0, 0), name="K_RiverDock", parent=root)
        add_hollow_tube("K_RiverTube", 0.075, 0.003, 0.340, (0.136, 0.0, 0.010), mats["clear_acrylic"], parent=root)
        add_cylinder("K_WaterColumn", 0.034, 0.110, (0.136, 0.0, 0.068), mats["water_cyan"], parent=root, segs=48)
        import_stl("cad/kapatagan_3d/kapatagan_ilog_ultrasonic_cap.stl", mats["white_petg"], (0.136, 0.0, 0.345 + z_cap), name="K_IlogCap", parent=root)
        add_cylinder("JSN_SR04T", 0.011, 0.016, (0.136, 0.0, 0.352 + z_cap), mats["graphite"], parent=root, segs=24)
        import_stl("cad/kapatagan_3d/kapatagan_eye_cam_pod.stl", mats["graphite"], (0.136, -0.150, 0.036), rot_deg=(0, 0, 0), name="K_EyePod", parent=root)
        add_cylinder("OV2640_Lens", 0.0042, 0.004, (0.136, -0.141, 0.068), mats["opt_black"], rot_deg=(90, 0, 0), parent=root, segs=20)
    return root


# ---------------------------------------------------------------------------
# Render Dispatcher
# ---------------------------------------------------------------------------
def render_job(filename: str, setup_fn, res_x: int, res_y: int, samples: int, cam_loc, target_loc, lens: float):
    _, mats = reset_scene(samples=samples, res_x=res_x, res_y=res_y)
    setup_fn(mats)
    add_camera(cam_loc, target_loc, lens_mm=lens)
    out_p = os.path.join(scratch_dir, filename)
    bpy.context.scene.render.filepath = out_p
    bpy.ops.render.render(write_still=True)
    print(f"  [BLENDER] Rendered {filename}")


def main():
    # 1. Duo Hero Shot (Kapatagan rotated 180° on left so window/bucket/nameplate/river all show cleanly; Bundok on right!)
    def setup_duo(m):
        k = build_kapatagan_node(m, (-0.12, 0.0, 0.0))
        k.rotation_euler = Euler((0.0, 0.0, math.pi), "XYZ")
        b = build_bundok_node(m, (0.20, 0.0, 0.0))
        return k, b

    render_job(
        "duo_hero_raw.png", setup_duo,
        1600, 920, 48,
        cam_loc=(0.02, -1.06, 0.44), target_loc=(0.0, 0.0, 0.175), lens=42.0
    )

    # 2. Bundok 4 Views (960x560 each, wide framing with zero cropped tips/bases)
    render_job("bundok_0.png", lambda m: build_bundok_node(m), 960, 560, 36,
               cam_loc=(0.44, -0.58, 0.32), target_loc=(-0.01, 0.0, 0.145), lens=38.0)
    render_job("bundok_1.png", lambda m: build_bundok_node(m), 960, 560, 36,
               cam_loc=(-0.48, 0.48, 0.32), target_loc=(-0.02, 0.0, 0.145), lens=38.0)
    render_job("bundok_2.png", lambda m: build_bundok_node(m, cutaway_wind=True), 960, 560, 36,
               cam_loc=(0.14, -0.34, 0.42), target_loc=(-0.01, 0.0, 0.175), lens=40.0)
    render_job("bundok_3.png", lambda m: build_bundok_node(m, explode=True), 960, 560, 36,
               cam_loc=(0.82, -1.04, 0.62), target_loc=(-0.01, 0.0, 0.29), lens=35.0)

    # 3. Kapatagan 4 Views (960x560 each, full river column + oblique cutaway + full exploded stack)
    render_job("kap_0.png", lambda m: build_kapatagan_node(m), 960, 560, 36,
               cam_loc=(0.48, +0.80, 0.42), target_loc=(0.05, 0.0, 0.185), lens=36.0)
    render_job("kap_1.png", lambda m: build_kapatagan_node(m), 960, 560, 36,
               cam_loc=(-0.56, -0.74, 0.40), target_loc=(0.05, -0.02, 0.185), lens=36.0)
    render_job("kap_2.png", lambda m: build_kapatagan_node(m, cutaway_bucket=True), 960, 560, 36,
               cam_loc=(-0.22, +0.16, 0.28), target_loc=(0.0, -0.01, 0.150), lens=44.0)
    render_job("kap_3.png", lambda m: build_kapatagan_node(m, explode=True), 960, 560, 36,
               cam_loc=(0.82, -1.10, 0.66), target_loc=(0.04, -0.02, 0.28), lens=33.0)


if __name__ == "__main__":
    main()
