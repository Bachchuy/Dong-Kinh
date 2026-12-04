"""Verify the R2 dragon stair sandbox inside Blender.

Run: D:\\blender.exe -b work\\dragon_preview\\dragon_preview.blend --python-exit-code 1 --python tests\\verify_dragon.py
"""
import json
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
PROFILE = ROOT / "data" / "dragon_profile.json"
rp = json.loads(PROFILE.read_text(encoding="utf8"))
blend_dir = Path(bpy.data.filepath).parent
result_file = blend_dir / "payload.result.json"

required = ("DragonRail_relief", "DragonRail_slab", "LongVanRail_relief", "LongVanRail_slab")
for name in required:
    assert name in bpy.data.objects, f"Missing object: {name}"

# 1. Tris budget for DragonRail
dragon_tris = sum(
    len(p.vertices) - 2
    for name in ("DragonRail_relief", "DragonRail_slab")
    for p in bpy.data.objects[name].data.polygons
)
bmin = rp["budget"]["tris_per_dragon_min"]
bmax = rp["budget"]["tris_per_dragon_max"]
assert bmin <= dragon_tris <= bmax, f"Dragon tris {dragon_tris} out of [{bmin}, {bmax}]"

# 2. Zero degenerate faces across all meshes
deg = sum(f.area < 1e-10 for m in bpy.data.meshes for f in m.polygons)
assert deg == 0, f"Degenerate faces found: {deg}"

# 3. UV layers present and coordinates in [0, 1] for all rail objects
uv_eps = 1e-4
for name in required:
    me = bpy.data.objects[name].data
    assert len(me.uv_layers) >= 1, f"Missing UV layer on {name}"
    uv_data = me.uv_layers.active.data
    assert len(uv_data) > 0, f"Empty UV layer on {name}"
    for item in uv_data:
        u, v = item.uv.x, item.uv.y
        assert -uv_eps <= u <= 1.0 + uv_eps and -uv_eps <= v <= 1.0 + uv_eps, (
            f"UV out of [0,1] on {name}: ({u}, {v})"
        )

# 4. 11 steps per lane (3 lanes)
expected_steps = rp["stair"]["steps"]["v"]
for lane in range(3):
    cnt = sum(1 for o in bpy.data.objects if o.name.startswith(f"step_{lane}_"))
    assert cnt == expected_steps, f"Lane {lane} has {cnt} steps, expected {expected_steps}"

# 5. Bounding box checks: DragonRail_relief is round sculpture centered at X~0 on top of the rail
thickness = rp["dragon_rail"]["thickness"]["v"]
dr_rel = bpy.data.objects["DragonRail_relief"]
pts = [Vector(c) for c in dr_rel.bound_box]
min_x = min(p.x for p in pts)
max_x = max(p.x for p in pts)
min_y = min(p.y for p in pts)
max_y = max(p.y for p in pts)
max_z = max(p.z for p in pts)
assert max(abs(min_x), abs(max_x)) <= 0.45, f"DragonRail_relief |x| exceeds 0.45: [{min_x:.4f}, {max_x:.4f}]"
assert abs(min_x + max_x) <= 0.06, f"DragonRail_relief X asymmetric: min_x={min_x:.4f}, max_x={max_x:.4f}"
assert min_y >= -1.2 and max_y <= 5.3, f"DragonRail_relief Y bounds ({min_y:.3f}, {max_y:.3f}) out of [-1.2, 5.3]"
assert max_z <= 3.5, f"DragonRail_relief max_z={max_z:.3f} > 3.5"

lv_thickness = rp["long_van_rail"]["thickness"]["v"]
lv_rel = bpy.data.objects["LongVanRail_relief"]
lv_pts = [Vector(c) for c in lv_rel.bound_box]
assert min(p.x for p in lv_pts) >= 0.0 and max(p.x for p in lv_pts) > lv_thickness / 2, "LongVanRail_relief X bound invalid"
assert 0.0 <= min(p.y for p in lv_pts) and max(p.y for p in lv_pts) <= 4.7, "LongVanRail_relief Y bound invalid"

# 6. Bends and dragon length from build result JSON (if present)
if result_file.is_file():
    res = json.loads(result_file.read_text(encoding="utf8"))
    assert res.get("bends") == rp["dragon_rail"]["bends"]["v"], f"bends={res.get('bends')}"
    dlen = res.get("dragon_length")
    target = rp["dragon_rail"]["dragon_length"]["v"]
    assert dlen is not None and abs(dlen - target) <= 0.1, f"dragon_length={dlen} vs {target}"

# 7. Slab manifold check (edges in DragonRail_slab should all have 2 linked faces)
import bmesh
bm = bmesh.new()
bm.from_mesh(bpy.data.objects["DragonRail_slab"].data)
non_manifold = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
assert non_manifold == 0, f"DragonRail_slab has {non_manifold} non-manifold edges"

print(
    f"VERIFIED dragon: tris={dragon_tris} deg={deg} steps={expected_steps}x3 "
    f"X=[{min_x:.3f}, {max_x:.3f}] Y=[{min_y:.3f}, {max_y:.3f}] max_z={max_z:.3f} slab_non_manifold={non_manifold}"
)
