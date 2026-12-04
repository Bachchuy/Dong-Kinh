import bpy, json, math
from mathutils import Vector
from pathlib import Path
s=bpy.context.scene
p=Path(bpy.data.filepath).parent
plan=json.loads((p/"master_plan.json").read_text(encoding="utf8"))
dg=bpy.context.evaluated_depsgraph_get()
checks=0
# Check both halves of all corner joints on both enclosure walls.
for key in ("outer_wall","precinct"):
    wall=plan[key];x0,y0,x1,y1=wall["rect"];h=wall["height"];w=wall["width"]
    for x,y in ((x0,y0),(x0,y1),(x1,y0),(x1,y1)):
        sx=-1 if x==x0 else 1;sy=-1 if y==y0 else 1
        for off,expected in ((0,h+.18),(w*.30,h+.97),(-w*.30,h+.97)):
            for dx,dy in ((-.06,.06),(.06,-.06)):
                origin=Vector((x+sx*(off+dx),y+sy*(off+dy),h+3))
                hit,loc,n,idx,obj,m=s.ray_cast(dg,origin,Vector((0,0,-1)),distance=3.3)
                assert hit and abs(loc.z-expected)<.08,(key,x,y,off,loc,obj)
                checks+=1
# Check that the 5 Doan Mon arch passages really remain open through the gate.
gate=next(b for b in plan["gatehouses"] if b["id"]=="doan_mon")
for j in range(5):
    x=(j-2)*(gate["width"]-2*gate.get("wing_width",0))/5;y=gate["xy"][1]
    for z in (1.2,2.8):
        hit,*_=s.ray_cast(dg,Vector((x,y-gate["depth"]/2-1,z)),Vector((0,1,0)),distance=gate["depth"]+2)
        assert not hit,(j,z)
        checks+=1
# Bronze censers: ray from above stops on the ash bed below the rim (hollow bowl); nothing floats at the old detached-lid spot y=-14.
for x in (-11,11):
    for y in (-12,32):
        hit,loc,*_=s.ray_cast(dg,Vector((x,y,3)),Vector((0,0,-1)),distance=3.5)
        assert hit and 1.05<loc.z<1.25,(x,y,loc)
        checks+=1
    hit,loc,*_=s.ray_cast(dg,Vector((x,-14,3)),Vector((0,0,-1)),distance=3.5)
    assert hit and loc.z<.35,(x,loc)
    checks+=1
# Verify intentional scene dimensions and all render files.
assert sum(o.name.startswith("Courtier_") for o in s.objects)==90
import struct
for n in ("overview","imperial_axis","ground_view"):
    with (p/(n+".png")).open("rb") as f:
        header=f.read(24)
    assert header[:8]==b'\x89PNG\r\n\x1a\n'
    assert struct.unpack(">II",header[16:24])==(s.render.resolution_x,s.render.resolution_y)
assert all((p/(n+".png")).stat().st_size>10000 for n in ("overview","imperial_axis","ground_view"))
# Count degenerate faces in the original meshes, not evaluated expanded instances.
deg=sum(f.area<1e-10 for m in bpy.data.meshes for f in m.polygons)
assert deg==0,deg
# R5-D: procedural PBR profiles present on key materials (geometry unaffected).
need=("timber","darkwood","lacquer","stone","stone_trim","gold","gold_rib","green","green_rib","terra","terra_rib","gray","gray_rib","bronze","paving","axis","road","water")
missing=[n for n in need if not bpy.data.materials[n].get("pbr_profile")]
assert not missing,missing
assert bpy.data.materials["bronze"].node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value>=.8
# R6: diverse Northern tree prototypes (>=6) and instanced foliage count.
assert sum(c.name.startswith("Prototype_Tree_") for c in bpy.data.collections)>=6
assert sum(o.name.startswith("Tree_") for o in s.objects)>=100
print("VERIFIED corner and vault rays:",checks,"courtier instances: 90","degenerate faces:",deg)
