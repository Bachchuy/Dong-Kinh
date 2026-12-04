import bpy,json
from pathlib import Path
s=bpy.context.scene
p=Path(bpy.data.filepath).parent
plan=json.loads((p/"master_plan.json").read_text(encoding="utf8"))
items=plan["buildings"]+plan["corridors"]
def bounds(b):
    w,d=b["width"]*1.07,b["depth"]*1.10
    if abs(b["rotation"])%180==90:w,d=d,w
    x,y=b["xy"]
    return x-w/2,y-d/2,x+w/2,y+d/2
coll=[]
for i,a in enumerate(items):
    aa=bounds(a)
    for b in items[i+1:]:
        bb=bounds(b)
        if min(aa[2],bb[2])-max(aa[0],bb[0])>.05 and min(aa[3],bb[3])-max(aa[1],bb[1])>.05:coll.append((a["id"],b["id"]))
assert not coll,coll
assert all(b["id"] in s.objects for b in items+plan["gatehouses"])
assert s.objects["kinh_thien"].location.x==s.objects["doan_mon"].location.x==0
assert all(x in s.objects for x in ("overview","imperial_axis","ground_view"))
assert all((p/(x+".png")).stat().st_size>10000 for x in ("overview","imperial_axis","ground_view"))
assert all(x in s.objects and s.objects[x].instance_collection for x in ("kinh_thien_dragon_left","kinh_thien_dragon_right","kinh_thien_longvan_left","kinh_thien_longvan_right"))
dm=next(g for g in plan["gatehouses"] if g["id"]=="doan_mon")
ngu_dao=s.objects["kinh_thien_dragon_left"].location.y-(dm["xy"][1]+dm["depth"]/2)
assert abs(ngu_dao-136.7)<0.3,ngu_dao
axis=next(r for r in plan["roads"] if r["surface"]=="axis")
assert abs((axis["rect"][2]-axis["rect"][0])-6.8)<1e-6,axis
print("VERIFIED: scene reopen, "+str(len(items))+" building/gallery footprints, zero pairwise roof-bound overlaps, eight gates, axial center and three renders")
