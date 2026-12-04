"""Sandbox scene for the Kinh Thien dragon stair (ROADMAP R2). Writes only to the given out_dir.

Usage (via build.py --dragon-preview): blender -b --python blender/dragon_preview.py -- payload.json
The hall and platform are PLACEHOLDERS for framing only; not a design of the palace.
"""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector

pj = Path(sys.argv[sys.argv.index("--") + 1])
payload = json.loads(pj.read_text(encoding="utf8"))
sys.path.insert(0, str(Path(__file__).parent))
import dragon_sculpt as ds

rp = ds.load_profile(payload.get("profile", ds.PROFILE))
out = Path(payload["out_dir"]); out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.unit_settings.system = "METRIC"
s.render.engine = "BLENDER_EEVEE"
s.render.resolution_x = payload.get("width", 1280)
s.render.resolution_y = payload.get("height", 720)
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.eevee.taa_render_samples = payload.get("samples", 24)
s.view_settings.view_transform = "AgX"
s.view_settings.exposure = -0.12
V = ds.val


def mat(name, c, rough=0.8, scale=6.0, bump=0.12):
    m = bpy.data.materials.new(name); m.diffuse_color = (*c, 1); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value = rough
    tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = scale; tex.inputs["Detail"].default_value = 4
    coord = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = .2; ramp.color_ramp.elements[0].color = (*(x * .82 for x in c), 1)
    ramp.color_ramp.elements[1].position = .8; ramp.color_ramp.elements[1].color = (*(min(1, x * 1.10) for x in c), 1)
    nt.links.new(tex.outputs["Fac"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bs.inputs["Base Color"])
    bn = nt.nodes.new("ShaderNodeBump"); bn.inputs["Strength"].default_value = bump; bn.inputs["Distance"].default_value = .03
    nt.links.new(tex.outputs["Fac"], bn.inputs["Height"]); nt.links.new(bn.outputs[0], bs.inputs["Normal"])
    return m


mats = {"stone": mat("stone", (.50, .48, .43)), "stone_trim": mat("stone_trim", (.62, .60, .54), 0.78, 9.0, 0.18),
        "ground": mat("ground", (.30, .36, .20), .9, 2.0, .05), "placeholder": mat("placeholder", (.45, .40, .36), .9, 3, .02)}

proto = bpy.data.collections.new("Prototypes")  # not linked: used only as instance source
dragon_col = bpy.data.collections.new("Prototype_DragonRail")
lv_col = bpy.data.collections.new("Prototype_LongVanRail")
stats = ds.build_all(dragon_col, mats, rp)
# split: build_all links both prototypes in one collection; move long-van objects to their own
for ob in list(dragon_col.objects):
    if ob.name.startswith("LongVan"):
        dragon_col.objects.unlink(ob); lv_col.objects.link(ob)

root = bpy.data.collections.new("Preview"); s.collection.children.link(root)


def box(name, x0, x1, y0, y1, z0, z1, material):
    verts = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.materials.append(material)
    ob = bpy.data.objects.new(name, me); root.objects.link(ob); return ob


run = V(rp["stair"]["run_total"]); H = V(rp["stair"]["platform_height"]); n = V(rp["stair"]["steps"])
dt = V(rp["dragon_rail"]["thickness"]); lt = V(rp["long_van_rail"]["thickness"]); lv_len = V(rp["long_van_rail"]["base_length"])
center = V(rp["stair"]["center_lane_clear"]); side = V(rp["stair"]["side_lane_clear"])
# lane x ranges (clear widths, measured between rail faces)
xc0, xc1 = -center / 2, center / 2
lanes = [(xc0, xc1), (xc1 + dt, xc1 + dt + side), (-(xc1 + dt + side), -(xc1 + dt))]
rise, tread = H / n, run / n
ov = 0.02  # steps run slightly into the rails: no gaps, no coplanar faces
for li, (a, b) in enumerate(lanes):
    for k in range(1, n + 1):
        box("step_%d_%d" % (li, k), a - (ov if li else ov), b + ov, (k - 1) * tread, k * tread, 0, k * rise, mats["stone"])
# rails: instances of the shared prototypes; right side mirrored
def inst(name, col, x, y, mirror):
    ob = bpy.data.objects.new(name, None); root.objects.link(ob)
    ob.instance_type = "COLLECTION"; ob.instance_collection = col
    ob.location = (x, y, 0); ob.scale = (-1 if mirror else 1, 1, 1)
    return ob


dx = center / 2 + dt / 2
inst("dragon_left", dragon_col, -dx, 0, False)      # relief faces +X (towards centre lane)
inst("dragon_right", dragon_col, dx, 0, True)       # mirrored: relief faces -X
lx = center / 2 + dt + side + lt / 2
inst("longvan_left", lv_col, -lx, run - lv_len, False)
inst("longvan_right", lv_col, lx, run - lv_len, True)
# framing placeholders
half = 27.0
box("platform_placeholder", -half, half, run, run + 22, 0, H, mats["stone"])
box("hall_placeholder", -27, 27, run + 4, run + 31, H, H + 8.5, mats["placeholder"])
box("ground", -200, 200, -200, 200, -0.3, 0, mats["ground"])

world = bpy.data.worlds.new("Daylight"); s.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.40, .51, .66, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .55


def sun(name, vec, energy, color, angle):
    d = bpy.data.lights.new(name, "SUN"); d.energy = energy; d.color = color; d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); root.objects.link(o); o.rotation_euler = Vector(vec).to_track_quat("-Z", "Y").to_euler()


# Light travels towards -X/+Y/-Z so the lane-facing (+X) face of the left rail is lit; fill from the opposite side.
sun("Sun", (-0.55, 0.35, -0.75), 3.4, (1, .93, .80), 4)
sun("Sky_fill", (0.45, 0.25, -1.0), .75, (.8, .89, 1), 25)

head = V(rp["dragon_rail"]["head"]["length"])
cams = {}
for name, loc, tgt, lens, clip in (
        ("cam_head", (0.30, 0.95, 1.05), (-dx + dt / 2, 0.95, 1.05), 35, (0.05, 200)),
        ("cam_stair", (7.0, -4.0, 4.4), (-dx + dt / 2, 2.4, 1.3), 40, (0.2, 500)),
        ("cam_facade", (0.0, -72.0, 7.0), (0.0, run + 8, 4.0), 40, (1.0, 800))):
    d = bpy.data.cameras.new(name); d.lens = lens; d.clip_start, d.clip_end = clip
    o = bpy.data.objects.new(name, d); root.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - o.location).to_track_quat("-Z", "Y").to_euler(); cams[name] = o
s.camera = cams["cam_stair"]
s.render.filepath = "//cam_stair.png"
bpy.context.preferences.filepaths.save_version = 0
blend = out / "dragon_preview.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
res = dict(stats)
res["cameras"] = list(cams)
res["renders"] = []
if payload.get("render", True):
    for name, cam in cams.items():
        s.camera = cam; s.render.filepath = str(out / (name + ".png"))
        bpy.ops.render.render(write_still=True); res["renders"].append(name)
pj.with_suffix(".result.json").write_text(json.dumps(res, indent=2, default=str), encoding="utf8")
