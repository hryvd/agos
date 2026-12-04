#!/usr/bin/env python3
"""Export Batangan Grid v3.0 Blender studio assemblies to WebGL-ready .glb files.

Reads cad/batangan_grid_v3_studio.blend read-only (never saves over the .blend),
attaches named animation pivot nodes (Bundok_VanePivot, Bundok_AnemoPivot,
Kapatagan_BucketPivot), anchors K_WaterColumn to its bottom face for Y-scaling,
preps translucent acrylic/water PBR materials, decimates overly dense STL meshes,
and exports:
  - dashboard/public/models/bundok_node_v3.glb
  - dashboard/public/models/kapatagan_node_v3.glb

Usage:
  & "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe" --background --python scripts/export_web_glb_models.py
"""

from __future__ import annotations

import math
import os
import sys
import bpy
from mathutils import Matrix, Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
BLEND_PATH = os.path.join(ROOT, "cad", "batangan_grid_v3_studio.blend")
OUT_DIR = os.path.join(ROOT, "dashboard", "public", "models")

MAX_FACES_BEFORE_DECIMATE = 25000
TARGET_FACES = 12000


def ensure_transparent_principled(mat_name: str, rgba: tuple[float, float, float, float], roughness: float) -> None:
    """Tune Principled BSDF alpha/roughness so glTF exports clean BLEND transparency."""
    mat = bpy.data.materials.get(mat_name)
    if mat is None or not mat.use_nodes or mat.node_tree is None:
        return
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = False
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            if "Base Color" in node.inputs:
                node.inputs["Base Color"].default_value = rgba
            if "Alpha" in node.inputs:
                node.inputs["Alpha"].default_value = rgba[3]
            if "Roughness" in node.inputs:
                node.inputs["Roughness"].default_value = roughness


def reparent_keep_world(obj: bpy.types.Object, new_parent: bpy.types.Object) -> None:
    """Reparent obj under new_parent while preserving exact world transform."""
    mw = obj.matrix_world.copy()
    obj.parent = new_parent
    bpy.context.view_layer.update()
    obj.matrix_parent_inverse = new_parent.matrix_world.inverted()
    obj.matrix_world = mw


def create_pivot(name: str, parent: bpy.types.Object, local_loc: tuple[float, float, float]) -> bpy.types.Object:
    """Create a named Empty pivot object inside all collections shared by parent."""
    pivot = bpy.data.objects.new(name, None)
    pivot.empty_display_type = "PLAIN_AXES"
    pivot.empty_display_size = 0.02
    for col in parent.users_collection:
        col.objects.link(pivot)
    if not pivot.users_collection:
        bpy.context.scene.collection.objects.link(pivot)
    pivot.parent = parent
    pivot.location = local_loc
    pivot.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    return pivot


def apply_modifiers_and_decimate_tree(root_obj: bpy.types.Object) -> int:
    """Apply existing modifiers (e.g. EdgeSplit) and decimate overly dense STL meshes."""
    mesh_count = 0
    objs = [root_obj] + list(root_obj.children_recursive)
    for obj in objs:
        if obj.type != "MESH" or obj.data is None:
            continue
        mesh_count += 1
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj

        for mod in list(obj.modifiers):
            try:
                bpy.ops.object.modifier_apply(modifier=mod.name)
            except Exception as exc:
                print(f"  [WARN] Could not apply modifier {mod.name} on {obj.name}: {exc}")

        face_count = len(obj.data.polygons)
        if face_count > MAX_FACES_BEFORE_DECIMATE:
            ratio = TARGET_FACES / float(face_count)
            dec = obj.modifiers.new(name="WebDecimate", type="DECIMATE")
            dec.decimate_type = "COLLAPSE"
            dec.ratio = max(0.08, min(0.95, ratio))
            try:
                bpy.ops.object.modifier_apply(modifier=dec.name)
                print(f"  [DECIMATE] {obj.name}: {face_count} -> {len(obj.data.polygons)} faces")
            except Exception as exc:
                print(f"  [WARN] Decimate failed on {obj.name}: {exc}")
    return mesh_count


def anchor_mesh_bottom_origin(obj: bpy.types.Object) -> None:
    """Shift mesh vertices so Z=0 lies at the mesh bottom while keeping world placement."""
    if obj.type != "MESH" or obj.data is None or len(obj.data.vertices) == 0:
        return
    min_z = min(v.co.z for v in obj.data.vertices)
    if abs(min_z) < 1e-6:
        return
    mw_before = obj.matrix_world.copy()
    obj.data.transform(Matrix.Translation((0.0, 0.0, -min_z)))
    obj.data.update()
    offset_world = mw_before.to_3x3() @ Vector((0.0, 0.0, min_z))
    new_mw = mw_before.copy()
    new_mw.translation = mw_before.translation + offset_world
    obj.matrix_world = new_mw
    bpy.context.view_layer.update()


def select_tree_only(root_obj: bpy.types.Object) -> list[bpy.types.Object]:
    """Select root_obj and all descendants cleanly for use_selection glTF export."""
    bpy.ops.object.select_all(action="DESELECT")
    nodes = [root_obj] + list(root_obj.children_recursive)
    for obj in nodes:
        obj.hide_set(False)
        obj.hide_viewport = False
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root_obj
    return nodes


def export_bundok() -> str:
    """Prepare BundokRoot pivots and export bundok_node_v3.glb."""
    bun_root = bpy.data.objects.get("BundokRoot")
    if bun_root is None:
        raise RuntimeError("BundokRoot not found in studio .blend")

    bun_root.location = (0.0, 0.0, 0.0)
    bun_root.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    vane_pivot = create_pivot("Bundok_VanePivot", bun_root, (-0.110, 0.0, 0.168))
    anemo_pivot = create_pivot("Bundok_AnemoPivot", bun_root, (0.090, 0.0, 0.168))

    for name in ("B_Vane", "B_VaneTip", "B_VaneHub", "B_GrayDisc"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise RuntimeError(f"Missing expected Bundok object: {name}")
        reparent_keep_world(obj, vane_pivot)

    for name in ("B_AnemoMount", "B_Cup_0", "B_Cup_1", "B_Cup_2", "B_AnemoHub"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            raise RuntimeError(f"Missing expected Bundok object: {name}")
        reparent_keep_world(obj, anemo_pivot)

    mesh_cnt = apply_modifiers_and_decimate_tree(bun_root)
    select_tree_only(bun_root)

    out_path = os.path.join(OUT_DIR, "bundok_node_v3.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"[EXPORT] {out_path} ({size_kb:.1f} KB, {mesh_cnt} meshes, pivots: Bundok_VanePivot, Bundok_AnemoPivot)")
    return out_path


def export_kapatagan() -> str:
    """Prepare KapataganRoot pivot + bottom-anchored water column and export kapatagan_node_v3.glb."""
    kap_root = bpy.data.objects.get("KapataganRoot")
    if kap_root is None:
        raise RuntimeError("KapataganRoot not found in studio .blend")

    kap_root.location = (0.0, 0.0, 0.0)
    kap_root.rotation_euler = (0.0, 0.0, math.pi)
    bpy.context.view_layer.update()

    bucket = bpy.data.objects.get("K_BucketProx")
    if bucket is None:
        raise RuntimeError("Missing expected Kapatagan object: K_BucketProx")

    root_inv = kap_root.matrix_world.inverted()
    corners_local = [root_inv @ (bucket.matrix_world @ Vector(c)) for c in bucket.bound_box]
    cx = 0.5 * (min(v.x for v in corners_local) + max(v.x for v in corners_local))
    cy = 0.5 * (min(v.y for v in corners_local) + max(v.y for v in corners_local))
    min_z = min(v.z for v in corners_local)
    pivot_z = min_z + 0.012  # axle cradle sits near lower-center of bucket body
    bucket_pivot = create_pivot("Kapatagan_BucketPivot", kap_root, (cx, cy, pivot_z))
    reparent_keep_world(bucket, bucket_pivot)

    water_col = bpy.data.objects.get("K_WaterColumn")
    if water_col is None:
        raise RuntimeError("Missing expected Kapatagan object: K_WaterColumn")
    anchor_mesh_bottom_origin(water_col)

    mesh_cnt = apply_modifiers_and_decimate_tree(kap_root)
    select_tree_only(kap_root)

    out_path = os.path.join(OUT_DIR, "kapatagan_node_v3.glb")
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_materials="EXPORT",
    )
    size_kb = os.path.getsize(out_path) / 1024.0
    print(f"[EXPORT] {out_path} ({size_kb:.1f} KB, {mesh_cnt} meshes, pivot: Kapatagan_BucketPivot, water: K_WaterColumn)")
    return out_path


def main() -> int:
    if not os.path.isfile(BLEND_PATH):
        print(f"ERROR: Missing Blender scene at {BLEND_PATH}", file=sys.stderr)
        return 1
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    ensure_transparent_principled("Clear_Acrylic", (0.86, 0.94, 0.98, 0.24), 0.08)
    ensure_transparent_principled("River_Water", (0.08, 0.68, 0.88, 0.62), 0.12)

    export_bundok()
    export_kapatagan()
    return 0


if __name__ == "__main__":
    sys.exit(main())
