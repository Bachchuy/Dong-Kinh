"""Independent IsoForge scene pipeline, driven by JSON master plan."""
import bpy, sys, json, math, random, os
from pathlib import Path
from mathutils import Vector
pj=Path(sys.argv[sys.argv.index("--")+1])
payload=json.loads(pj.read_text(encoding="utf8"))
sys.path.insert(0,str(Path(__file__).parent))
from imperial_architecture import Geometry, PalaceBuilder, GateBuilder, WallBuilder, DoanMonBuilder
import dragon_sculpt as ds
rp=ds.load_profile();V=ds.val
stair={"steps":V(rp["stair"]["steps"]),"run":V(rp["stair"]["run_total"]),"center":V(rp["stair"]["center_lane_clear"]),"side":V(rp["stair"]["side_lane_clear"]),"dragon_t":V(rp["dragon_rail"]["thickness"]),"longvan_t":V(rp["long_van_rail"]["thickness"])}
plan=json.loads(Path(payload["plan"]).read_text(encoding="utf8"))
out=Path(payload["out_dir"]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system="METRIC"
s.render.engine="BLENDER_EEVEE"
s.render.resolution_x=payload.get("width",1280)
s.render.resolution_y=payload.get("height",720)
s.render.resolution_percentage=100
s.render.image_settings.file_format="PNG"
s.render.film_transparent=False
s.eevee.taa_render_samples=64
s.eevee.taa_samples=64  # viewport (Material Preview/Rendered) accumulation; render unaffected
s.view_settings.view_transform="AgX"
s.view_settings.exposure=-.12
try:s.view_settings.look='AgX - Medium High Contrast'
except (ValueError,TypeError):pass
rng=random.Random(plan["seed"])
def mat(name,c,rough=.8,scale=4,bump=.1):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);m.use_nodes=True
    nt=m.node_tree;bs=nt.nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Specular IOR Level"].default_value=.23
    tex=nt.nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=scale;tex.inputs["Detail"].default_value=3
    coord=nt.nodes.new("ShaderNodeTexCoord");nt.links.new(coord.outputs["Object"],tex.inputs["Vector"])
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*(x*.80 for x in c),1)
    ramp.color_ramp.elements[1].position=.83;ramp.color_ramp.elements[1].color=(*(min(1,x*1.12) for x in c),1)
    nt.links.new(tex.outputs["Fac"],ramp.inputs[0]);nt.links.new(ramp.outputs[0],bs.inputs["Base Color"])
    bn=nt.nodes.new("ShaderNodeBump");bn.inputs["Strength"].default_value=bump;bn.inputs["Distance"].default_value=.08
    nt.links.new(tex.outputs["Fac"],bn.inputs["Height"]);nt.links.new(bn.outputs[0],bs.inputs["Normal"])
    return m
mats={}
for k,c in {"stone":(.51,.49,.44),"stone_trim":(.73,.70,.64),"timber":(.20,.105,.057),"darkwood":(.14,.060,.035),"lacquer":(.54,.085,.048),"gold":(.82,.53,.105),"green":(.070,.34,.23),"terra":(.53,.20,.10),"gray":(.29,.32,.35),"grass":(.29,.37,.18),"soil":(.37,.30,.20),"road":(.55,.49,.38),"paving":(.71,.68,.61),"axis":(.54,.45,.32),"water":(.072,.29,.34),"leaf":(.15,.30,.075),"leaf2":(.26,.40,.13),"bronze":(.24,.14,.065),"skin":(.48,.27,.15),"cloth_red":(.48,.052,.035),"cloth_blue":(.075,.19,.31),"cloth_green":(.13,.28,.18),"cloth_dark":(.075,.070,.065),"flag_gold":(.78,.49,.07)}.items():
    mats[k]=mat(k,c,.35 if k=="water" else .83,2.5 if k in ("grass","soil") else 4,.10 if k in ("stone","paving","soil") else .045)
    if k=="bronze":mats[k].node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value=.68
    if k in ("gold","green","terra","gray"):mats[k+"_rib"]=mat(k+"_rib",tuple(min(1,x*1.20) for x in c),.68,6,.07)
# World-space stone paving texture: visible joints, not painted flat concrete.
for k in ("paving","axis","road"):
    nt=mats[k].node_tree;bs=nt.nodes.get("Principled BSDF");brick=nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value=1.2;brick.inputs["Brick Width"].default_value=.8;brick.inputs["Row Height"].default_value=.42
    brick.inputs["Mortar Size"].default_value=.012
    c=mats[k].diffuse_color;brick.inputs["Color1"].default_value=c;brick.inputs["Color2"].default_value=tuple(x*.85 for x in c[:3])+(1,)
    brick.inputs["Mortar"].default_value=(.36,.34,.30,1)
    coord=nt.nodes.new("ShaderNodeTexCoord");nt.links.new(coord.outputs["Object"],brick.inputs["Vector"]);nt.links.new(brick.outputs["Color"],bs.inputs["Base Color"])
# R5-D: procedural PBR-style profiles (no external textures; Object-space coordinates). Solid-view diffuse colours unchanged.
def _n(nt,t):return nt.nodes.new(t)
def pbr(name,kind):
    m=mats[name];nt=m.node_tree;bs=nt.nodes.get("Principled BSDF");L=nt.links.new;c=tuple(m.diffuse_color[:3])
    def sc(k):return tuple(min(1,x*k) for x in c)
    def ramp(src,stops):
        r=_n(nt,"ShaderNodeValToRGB");el=r.color_ramp.elements
        el[0].position=stops[0][0];el[0].color=(*stops[0][1],1);el[1].position=stops[-1][0];el[1].color=(*stops[-1][1],1)
        for pos,col in stops[1:-1]:
            e=el.new(pos);e.color=(*col,1)
        L(src,r.inputs["Fac"]);return r
    def noise(scale,vec=None):
        z=_n(nt,"ShaderNodeTexNoise");z.inputs["Scale"].default_value=scale;z.inputs["Detail"].default_value=4
        L(vec if vec is not None else coord.outputs["Object"],z.inputs["Vector"]);return z
    def bump(src,strength,dist):
        b=_n(nt,"ShaderNodeBump");b.inputs["Strength"].default_value=strength;b.inputs["Distance"].default_value=dist
        L(src,b.inputs["Height"]);L(b.outputs["Normal"],bs.inputs["Normal"])
    def coat(v):
        if "Coat Weight" in bs.inputs:bs.inputs["Coat Weight"].default_value=v
    coord=_n(nt,"ShaderNodeTexCoord")
    if kind in ("wood","lacquer"):
        mp=_n(nt,"ShaderNodeMapping");mp.inputs["Scale"].default_value=(6,6,.35);L(coord.outputs["Object"],mp.inputs["Vector"])
        wv=_n(nt,"ShaderNodeTexWave");wv.inputs["Scale"].default_value=3;wv.inputs["Distortion"].default_value=7;wv.inputs["Detail"].default_value=3;L(mp.outputs["Vector"],wv.inputs["Vector"])
        nz=noise(1.5)
        if kind=="wood":
            L(ramp(wv.outputs["Fac"],[(.2,sc(.70)),(.8,sc(1.12))]).outputs["Color"],bs.inputs["Base Color"])
            L(ramp(nz.outputs["Fac"],[(.3,(.6,.6,.6)),(.7,(.8,.8,.8))]).outputs["Color"],bs.inputs["Roughness"])
            bump(wv.outputs["Fac"],.08,.01)
        else:
            L(ramp(nz.outputs["Fac"],[(.3,sc(.80)),(.7,sc(1.06))]).outputs["Color"],bs.inputs["Base Color"])
            L(ramp(nz.outputs["Fac"],[(.35,(.32,.32,.32)),(.75,(.5,.5,.5))]).outputs["Color"],bs.inputs["Roughness"])
            bump(wv.outputs["Fac"],.04,.01);coat(.25)
    elif kind=="stone":
        vo=_n(nt,"ShaderNodeTexVoronoi");vo.inputs["Scale"].default_value=1.4;L(coord.outputs["Object"],vo.inputs["Vector"])
        L(ramp(vo.outputs["Distance"],[(.1,sc(.86)),(.9,sc(1.08))]).outputs["Color"],bs.inputs["Base Color"])
        nz=noise(8)
        L(ramp(nz.outputs["Fac"],[(.3,(.72,.72,.72)),(.7,(.92,.92,.92))]).outputs["Color"],bs.inputs["Roughness"])
        bump(nz.outputs["Fac"],.12,.02)
    elif kind in ("glaze","tile"):
        nz=noise(2.5)
        L(ramp(nz.outputs["Fac"],[(.3,sc(.88)),(.7,sc(1.08))]).outputs["Color"],bs.inputs["Base Color"])
        if kind=="glaze":bs.inputs["Roughness"].default_value=.28;coat(.3)
        else:L(ramp(nz.outputs["Fac"],[(.3,(.65,.65,.65)),(.7,(.85,.85,.85))]).outputs["Color"],bs.inputs["Roughness"])
        bump(noise(30).outputs["Fac"],.02,.005)
    elif kind=="bronze":
        bs.inputs["Metallic"].default_value=.85
        nz=noise(3)
        L(ramp(nz.outputs["Fac"],[(.25,sc(.70)),(.6,c),(.85,(.22,.30,.24))]).outputs["Color"],bs.inputs["Base Color"])
        L(ramp(nz.outputs["Fac"],[(.3,(.35,.35,.35)),(.8,(.6,.6,.6))]).outputs["Color"],bs.inputs["Roughness"])
        bump(nz.outputs["Fac"],.05,.01)
    elif kind=="pave":
        br=next(n for n in nt.nodes if n.type=="TEX_BRICK")
        bump(br.outputs["Fac"],.25,.02)
        L(ramp(noise(3).outputs["Fac"],[(.3,(.7,.7,.7)),(.7,(.9,.9,.9))]).outputs["Color"],bs.inputs["Roughness"])
    elif kind=="water":
        bs.inputs["Roughness"].default_value=.06
        bump(noise(4).outputs["Fac"],.06,.02)
    m["pbr_profile"]=kind
for _name,_kind in {"timber":"wood","darkwood":"wood","lacquer":"lacquer","stone":"stone","stone_trim":"stone","gold":"glaze","gold_rib":"glaze","green":"glaze","green_rib":"glaze","terra":"tile","terra_rib":"tile","gray":"tile","gray_rib":"tile","bronze":"bronze","paving":"pave","axis":"pave","road":"pave","water":"water"}.items():pbr(_name,_kind)
def collection(name):
    c=bpy.data.collections.new(name);s.collection.children.link(c);return c
zones={k:collection(k) for k in ("Terrain","Walls","Ceremonial","Inner","Administration","Service","Garden","Urban","Corridors","Gates","Lighting and cameras")}
cache={}
def instance(name,key,build,xy,rotation,zone):
    if key not in cache:
        col=bpy.data.collections.new("Prototype_"+name);g=Geometry(mats);build(g);g.finish(name,col);cache[key]=col
    ob=bpy.data.objects.new(name,None);zones[zone].objects.link(ob)
    ob.instance_type="COLLECTION";ob.instance_collection=cache[key];ob.location=(*xy,0);ob.rotation_euler.z=math.radians(rotation)
    return ob
g=Geometry(mats);g.box("grass",0,0,-.42,760,800,.40)
def rect(g,k,r,z,h):
    x0,y0,x1,y1=r;g.box(k,(x0+x1)/2,(y0+y1)/2,z,x1-x0,y1-y0,h)
for p in plan["courts"]:rect(g,p["surface"],p["rect"],0,.07)
for p in plan["roads"]:
    # Separate height levels on intersecting roads to eliminate coplanar flicker.
    z=.078 if p["surface"]=="axis" else .055
    rect(g,p["surface"],p["rect"],z,.038)
# Outer moat, four bridges, separate precincts.
for r in ([-165,-235,165,-224],[-165,224,165,235],[-165,-224,-154,224],[154,-224,165,224]):
    rect(g,"stone_trim",r,0,.09);x0,y0,x1,y1=r;rect(g,"water",[x0+.7,y0+.7,x1-.7,y1-.7],.10,.025)
for r in ([-6,-249,6,-216],[-5,216,5,249],[-177,-5,-146,5],[146,-5,177,5]):rect(g,"axis",r,.15,.17)
# R6: outer village lanes connecting moat bridges to staggered market and residential clusters (C).
for r in ([-169.5,-266,-165.8,130],[165.8,-266,169.5,130]):rect(g,"road",r,.035,.03)
rect(g,"road",[-168,-266.5,168,-261.5],.055,.03)
rect(g,"road",[-4.5,-266,4.5,-248],.068,.03)
# Ritual approach: inset stone strips, raised threshold and low processional borders.
for sign in (-1,1):
    g.box("stone_trim",sign*3.52,-79.75,.119,.23,127.5,.08)
    # Ngu dao lane dividers (B, Le Trung hung survey): 3.8 m centre lane + two 1.5 m side lanes, Doan Mon north face to the dragon stair foot.
    g.box("stone_trim",sign*1.9,-75.1,.112,.12,136.6,.03)
    g.box("stone_trim",sign*50,-83,.125,.22,125,.08)
    for yy in (-125,-98,-71,-44,-18):
        g.box("stone_trim",sign*23,yy,.095,37,.23,.045)
    # Paired stone lanterns and ceremonial bronze vessels outside the axis.
    for yy in (-126,-101,-76,-51,-26):
        x=sign*44
        g.box("stone",x,yy,.09,.88,.88,.18)
        g.cylinder("stone_trim",x,yy,.27,.18,1.05,.14,n=12)
        g.box("stone",x,yy,1.32,.51,.51,.45)
        g.box("stone_trim",x,yy,1.77,.75,.75,.24,top=.55)
        g.cylinder("stone_trim",x,yy,2.01,.08,.14,n=8)
g.finish("Ground",zones["Terrain"])
g=Geometry(mats)
for k in ("outer_wall","precinct"):
    w=plan[k];WallBuilder(g).build(w["rect"],w["height"],w["width"],w["gates"])
g.finish("Continuous_miter_walls",zones["Walls"])
for b in plan["buildings"]:
    k=tuple(b[n] for n in ("width","depth","bays","roof","base","height","tiers"))
    royal=b["id"]=="kinh_thien"
    key=("hall",k,royal)
    instance(b["id"],key,lambda g,b=b,royal=royal:PalaceBuilder(g).build(b["width"],b["depth"],b["bays"],b["roof"],b["base"],b["height"],b["tiers"],royal=royal,depth_bays=5 if royal else 3,stair=stair if royal else None,bay_x=b.get("bay_widths"),bay_y=b.get("bay_depths")),b["xy"],b["rotation"],b["zone"].capitalize())
# Kinh Thien hero stair rails (R2 prototypes): dragon rails between lanes, long-van rails outside.
kt=next(b for b in plan["buildings"] if b["id"]=="kinh_thien")
assert kt["rotation"]==0 and abs(kt["base"]-V(rp["stair"]["platform_height"]))<1e-6,(kt["rotation"],kt["base"])
dcol=bpy.data.collections.new("Prototype_DragonRail");lcol=bpy.data.collections.new("Prototype_LongVanRail")
dragon_stats=ds.build_all(dcol,mats,rp)
for ob in list(dcol.objects):
    if ob.name.startswith("LongVan"):dcol.objects.unlink(ob);lcol.objects.link(ob)
run=stair["run"];cl=stair["center"];dt=stair["dragon_t"];sl=stair["side"];lt=stair["longvan_t"];lv=V(rp["long_van_rail"]["base_length"])
kx=kt["xy"][0];fy=kt["xy"][1]-kt["depth"]/2-run;dx=cl/2+dt/2;lx=cl/2+dt+sl+lt/2
for name,col,x,y,mirror in (("kinh_thien_dragon_left",dcol,kx-dx,fy,False),("kinh_thien_dragon_right",dcol,kx+dx,fy,True),("kinh_thien_longvan_left",lcol,kx-lx,fy+run-lv,False),("kinh_thien_longvan_right",lcol,kx+lx,fy+run-lv,True)):
    ob=bpy.data.objects.new(name,None);zones["Ceremonial"].objects.link(ob)
    ob.instance_type="COLLECTION";ob.instance_collection=col;ob.location=(x,y,0);ob.scale=(-1 if mirror else 1,1,1)
for b in plan["corridors"]:
    key=("corridor",b["width"],b["depth"],b["bays"])
    instance(b["id"],key,lambda g,b=b:PalaceBuilder(g).build(b["width"],b["depth"],b["bays"],b["roof"],.26,3.0,open_gallery=True),b["xy"],b["rotation"],"Corridors")
for b in plan["gatehouses"]:
    key=("gate",b["width"],b["depth"],b["arches"],b["roof"])
    instance(b["id"],key,lambda g,b=b:DoanMonBuilder(g).build(b["width"],b["depth"],b.get("wing_width",0),b.get("wing_depth",0)) if b["id"]=="doan_mon" else GateBuilder(g).build(b["width"],b["depth"],b["arches"],b["roof"]),b["xy"],b["rotation"],"Gates")
# R6: garden ponds with stepped stone banks, sunken basin, water-edge boulders, reeds, and elevated lotus pads (C).
g=Geometry(mats)
for p in plan["ponds"]:
    x0,y0,x1,y1=p["rect"];cx=(x0+x1)/2;cy=(y0+y1)/2
    rect(g,"soil",[x0+1.1,y0+1.1,x1-1.1,y1-1.1],.00,.03)
    rect(g,"water",[x0+1.0,y0+1.0,x1-1.0,y1-1.0],.14,.02)
    for r_seg in ([x0,y0,x0+1.1,y1],[x1-1.1,y0,x1,y1],
                  [x0+1.1,y0,cx-1.75,y0+1.1],[cx+1.75,y0,x1-1.1,y0+1.1],
                  [x0+1.1,y1-1.1,cx-1.75,y1],[cx+1.75,y1-1.1,x1-1.1,y1]):
        rect(g,"stone",r_seg,.00,.28)
        rx0,ry0,rx1,ry1=r_seg
        rect(g,"stone_trim",[rx0-.05,ry0-.05,rx1+.05,ry1+.05],.28,.07)
    sx=x1-1.5 if cx<0 else x0+1.5
    for k in range(3):
        g.box("stone_trim",sx+(0.35 if cx<0 else -0.35)*k,cy-10,.02,.48,2.2,.11*(3-k))
    for k in range(8):
        ang=k*math.tau/8+rng.uniform(-.25,.25)
        bx=cx+((x1-x0)/2-rng.uniform(.5,1.6))*math.cos(ang);by=cy+((y1-y0)/2-rng.uniform(.5,1.6))*math.sin(ang)
        if abs(bx-cx)>2.2:g.ellipsoid("stone",bx,by,.22,rng.uniform(.45,.95),rng.uniform(.40,.85),rng.uniform(.18,.32),n=10,m=6)
    for k in range(6):
        rx=rng.choice([x0+1.4,x1-1.4])+rng.uniform(-.25,.25);ry=rng.uniform(y0+4,y1-4)
        for st in range(5):
            a=rng.uniform(0,math.tau);ox=rng.uniform(.08,.28)*math.cos(a);oy=rng.uniform(.08,.28)*math.sin(a)
            g.tube("leaf",[(rx+ox,ry+oy,.12),(rx+ox*1.3,ry+oy*1.3,.65),(rx+ox*1.7,ry+oy*1.7,rng.uniform(.95,1.35))],.022,n=5)
    for j in range(55):
        xx=rng.uniform(x0+2.2,x1-2.2);yy=rng.uniform(y0+2.2,y1-2.2)
        if abs(xx-cx)<2.0:continue
        g.cylinder("leaf2",xx,yy,.205,rng.uniform(.14,.36),.016,n=8)
        g.cylinder("leaf",xx,yy,.06,.022,.140,n=6)
        if j%5==0:g.ellipsoid("lacquer",xx+.08,yy,.245,.045,.045,.065,n=8,m=5)
    # Cross the entire pond, with both abutments on dry ground. Deck spans water.
    span=y1-y0+2.2
    def deck(t):return .35+1.25*math.sin(math.pi*t)
    for j in range(57):
        t=j/56;yy=cy-span/2+t*span;zz=deck(t)
        g.box("stone_trim",cx,yy,zz-.18,3.2,span/56+.04,.18)
        if j%7==0:
            for sign in (-1,1):g.box("stone_trim",cx+sign*1.43,yy,zz,.20,.20,.76)
        if j in (0,14,28,42,56):
            g.box("stone",cx,yy,.02,2.6,.65,zz-.20)
    for sign in (-1,1):
        g.tube("stone_trim",[(cx+sign*1.43,cy-span/2+j*span/56,deck(j/56)+.76) for j in range(57)],.12)
# Walled garden beds and path junctions, outside the ceremonial court.
for sign in (-1,1):
    for yy in (-122,-86,-50):
        x=sign*129
        g.box("stone_trim",x,yy,.015,8,13,.16)
        g.box("grass",x,yy,.18,7.5,12.5,.035)
    for yy in (97,147):
        g.box("road",sign*105,yy,.060,46,2.2,.06)
    for yy in (-157,-121,-85,-49):
        g.box("road",sign*101,yy,.04,40,4,.05)
g.finish("Ponds_bridges",zones["Garden"])
# R6: 6 Northern Vietnam tree silhouettes (banyan, tall muom/nhan, bamboo cluster, low garden shrub) placed via instancing (C).
def tree(g,variant):
    r=random.Random(142+variant)
    def crown(cx,cy,cz,R,vscale=1.0,lobes=4,kmat="leaf"):
        n=9;v=[(cx,cy,cz-R*.68*vscale)]
        for lat in (-.48,0,.48):
            for j in range(n):
                a=j*math.tau/n;rr=R*math.sqrt(1-lat*lat)*r.uniform(.86,1.14)
                v.append((cx+rr*math.cos(a),cy+rr*math.sin(a),cz+lat*R*vscale))
        v.append((cx,cy,cz+R*.78*vscale))
        f=[(0,1+(j+1)%n,1+j) for j in range(n)]
        f+=[(1+k*n+j,1+k*n+(j+1)%n,1+(k+1)*n+(j+1)%n,1+(k+1)*n+j) for k in range(2) for j in range(n)]
        f+=[(1+2*n+j,1+2*n+(j+1)%n,len(v)-1) for j in range(n)]
        g.poly(kmat,v,f)
        for j in range(lobes):
            aa=r.uniform(0,math.tau);rr=r.uniform(.32,1.15)
            g.ellipsoid("leaf2" if j%2 else "leaf",cx+rr*math.cos(aa),cy+rr*math.sin(aa),cz+r.uniform(-.55,.65)*vscale,r.uniform(.46,.82),r.uniform(.45,.80),r.uniform(.40,.72)*vscale,n=8,m=4)
    if variant in (0,1):
        # Banyan / spreading great tree with buttress roots and layered flat canopy.
        g.cylinder("timber",0,0,0,.34,3.8,.16,n=10)
        for k in range(3):
            a=k*math.tau/3+r.uniform(-.2,.2)
            g.tube("timber",[(0,0,1.4),(.45*math.cos(a),.45*math.sin(a),.35),(.72*math.cos(a),.72*math.sin(a),0)],.11,n=6)
        for i in range(7):
            a=i*math.tau/7+r.uniform(-.15,.15);rad=r.uniform(2.2,3.6);x=rad*math.cos(a);y=rad*math.sin(a);z=r.uniform(3.9,5.4)
            g.tube("timber",[(0,0,2.2),(x*.48,y*.48,3.6),(x,y,z)],.11,n=6)
            crown(x,y,z,r.uniform(1.8,2.4),vscale=.72,lobes=4,kmat="leaf" if i%2 else "leaf2")
    elif variant in (2,3):
        # Tall rounded muom / nhan tree.
        g.cylinder("timber",0,0,0,.22,5.0,.10,n=9)
        for i in range(6):
            a=i*math.tau/6+r.uniform(-.18,.18);rad=r.uniform(1.2,2.1);x=rad*math.cos(a);y=rad*math.sin(a);z=r.uniform(5.0,7.2)
            g.tube("timber",[(0,0,2.8),(x*.45,y*.45,4.6),(x,y,z)],.09,n=6)
            crown(x,y,z,r.uniform(1.6,2.1),vscale=1.0,lobes=4,kmat="leaf2" if i%2 else "leaf")
    elif variant==4:
        # Bamboo clump: 8 slender arching culms with drooping leaf tufts.
        for k in range(8):
            a=k*math.tau/8+r.uniform(-.25,.25);r0=r.uniform(.25,.55);r1=r.uniform(1.1,1.8);h=r.uniform(5.4,7.4)
            bx,by=r0*math.cos(a),r0*math.sin(a);tx,ty=r1*math.cos(a),r1*math.sin(a)
            mx,my=(bx+tx)*.48,(by+ty)*.48
            g.tube("timber",[(bx,by,0),(mx,my,h*.52)],.042,n=6)
            g.tube("leaf2",[(mx,my,h*.50),(tx*.85,ty*.85,h*.82),(tx,ty,h)],.028,n=5)
            for t in (.65,.82,.98):
                px=bx+(tx-bx)*t;py=by+(ty-by)*t;pz=h*t
                g.ellipsoid("leaf" if k%2 else "leaf2",px+.22*math.cos(a),py+.22*math.sin(a),pz,.58,.30,.14,n=8,m=4)
    else:
        # Low garden shrub / small courtyard tree.
        for k in range(3):
            a=k*math.tau/3+r.uniform(-.3,.3);rad=r.uniform(.55,1.05);h=r.uniform(1.6,2.5)
            x,y=rad*math.cos(a),rad*math.sin(a)
            g.tube("timber",[(0,0,0),(x*.5,y*.5,h*.55),(x,y,h)],.07,n=6)
            crown(x,y,h+.4,r.uniform(1.1,1.6),vscale=.85,lobes=3,kmat="leaf2" if k%2 else "leaf")

_tree_pts=[]
for i in range(52):
    sign=-1 if i%2 else 1;_tree_pts.append((sign*(70+rng.uniform(-2.5,2.5)),-148+(i//2)*12.5,2+(i//2)%2))
for i in range(34):
    sign=-1 if i%2 else 1;_tree_pts.append((sign*rng.uniform(74,142),rng.choice([86,158])+rng.uniform(-4,4),(0,1,4,5)[i%4]))
for i in range(28):
    _tree_pts.append((rng.uniform(-50,50),rng.uniform(172,204),(0,1,4,5,2,3)[i%6]))
for i in range(56):
    if i<32:x=rng.choice([-1,1])*rng.uniform(174,226);y=rng.uniform(-240,150)
    else:sign=-1 if i%2 else 1;x=sign*rng.uniform(18,144);y=rng.choice([-244,-260,-292])+rng.uniform(-4,4)
    _tree_pts.append((x,y,(0,4,5,1,2,3)[i%6]))
for i in range(20):
    sign=-1 if i%2 else 1;_tree_pts.append((sign*rng.uniform(72,140),rng.choice([-202,-166,174,208])+rng.uniform(-3,3),(0,2,4,5)[i%4]))

def clear_tree(xx,yy,scale):
    for b in plan["buildings"]+plan["corridors"]:
        w=b["width"]*1.07;d=b["depth"]*1.10
        if abs(b["rotation"])%180==90:w,d=d,w
        if abs(xx-b["xy"][0])<w/2+3.4*scale and abs(yy-b["xy"][1])<d/2+3.4*scale:return False
    for g_item in plan["gatehouses"]:
        gw=g_item["width"];gd=max(g_item["depth"],g_item.get("wing_depth",g_item["depth"]))
        if abs(g_item["rotation"])%180==90:gw,gd=gd,gw
        if abs(xx-g_item["xy"][0])<gw/2+3.5*scale and abs(yy-g_item["xy"][1])<gd/2+3.5*scale:return False
    for p_item in plan["ponds"]:
        x0,y0,x1,y1=p_item["rect"]
        if x0-2.8*scale<xx<x1+2.8*scale and y0-2.8*scale<yy<y1+2.8*scale:return False
    for r_item in plan["roads"]+plan["courts"]:
        x0,y0,x1,y1=r_item["rect"]
        if x0-1.5*scale<xx<x1+1.5*scale and y0-1.5*scale<yy<y1+1.5*scale:return False
    if (165-1.5*scale<abs(xx)<170+1.5*scale and -267<yy<132) or (-267.5-1.5*scale<yy<-260.5+1.5*scale and abs(xx)<170):return False
    if 150-3.5*scale<abs(xx)<166+3.5*scale or 220-3.5*scale<abs(yy)<236+3.5*scale:return False
    if abs(xx)<7 or (abs(abs(xx)-60)<3.5*scale and -152<yy<50):return False
    if abs(xx)<62 and (abs(yy+150)<3.5*scale or abs(yy-48)<3.5*scale):return False
    return True

for i,(x,y,v) in enumerate(_tree_pts):
    scale=rng.uniform(.78,1.25)
    if not clear_tree(x,y,scale):continue
    ob=instance("Tree_%03d"%i,("tree",v),lambda g,v=v:tree(g,v),(x,y),rng.uniform(0,360),"Garden");ob.scale=(scale,)*3
# Ceremonial life: interpretive court costumes, grouped off the sacred axis.
def person(g,cloth):
    g.ellipsoid("skin",0,0,1.56,.112,.095,.13)
    g.cylinder("cloth_dark",0,0,1.65,.12,.12,.11,n=12)
    g.box("cloth_dark",0,0,1.74,.27,.16,.055)
    g.cylinder(cloth,0,0,.23,.24,.92,.17,n=12)
    g.ellipsoid(cloth,0,0,1.17,.21,.13,.27)
    g.tube(cloth,[(-.18,0,1.30),(-.23,-.09,1.06),(-.09,-.17,1.02)],.075,n=8)
    g.tube(cloth,[(.18,0,1.30),(.23,-.09,1.06),(.09,-.17,1.02)],.075,n=8)
    g.box("cloth_dark",-.10,0,.09,.13,.23,.14)
    g.box("cloth_dark",.10,0,.09,.13,.23,.14)
    g.cylinder("cloth_dark",0,0,1.01,.18,.075,.18,n=12)
zones["Ritual"]=collection("Ritual")
for sign in (-1,1):
    for group,cloth in enumerate(("cloth_red","cloth_blue","cloth_green")):
        for row in range(3):
            for col in range(5):
                x=sign*(12+col*2.3);y=-42-group*23-row*2.5
                ob=instance("Courtier_%s_%d_%d_%d"%(sign,group,row,col),("courtier",cloth),lambda g,cloth=cloth:person(g,cloth),(x,y),rng.uniform(-2,2),"Ritual")
                ob.location.z=.09
def lathe(g,k,x,y,prof,n=24):
    # Closed surface of revolution; prof runs bottom-centre -> outside -> rim -> inside -> inner-floor centre, r==0 only at the ends.
    verts=[];rings=[]
    for r,z in prof:
        if r<1e-9:rings.append([len(verts)]);verts.append((x,y,z))
        else:
            rings.append(list(range(len(verts),len(verts)+n)))
            verts.extend((x+r*math.cos(i*math.tau/n),y+r*math.sin(i*math.tau/n),z) for i in range(n))
    faces=[]
    for a,b in zip(rings,rings[1:]):
        if len(a)==1:faces+=[(a[0],b[(i+1)%n],b[i]) for i in range(n)]
        elif len(b)==1:faces+=[(a[i],a[(i+1)%n],b[0]) for i in range(n)]
        else:faces+=[(a[i],a[(i+1)%n],b[(i+1)%n],b[i]) for i in range(n)]
    g.poly(k,verts,faces)
def censer(g,x,y):
    # Interpretive bronze tripod censer (evidence C): one connected piece on an embedded plinth, hollow bowl with an ash bed.
    g.box("stone_trim",x,y,.05,1.7,1.7,.25)
    lathe(g,"bronze",x,y,[(0,.50),(.38,.50),(.60,.60),(.74,.80),(.78,1.00),(.74,1.18),(.68,1.28),(.70,1.34),(.82,1.38),(.82,1.44),(.72,1.44),(.64,1.34),(.66,1.22),(.62,1.12),(0,1.12)])
    g.ellipsoid("soil",x,y,1.13,.60,.60,.045,n=24,m=6)
    for a in (90,210,330):
        lx=x+.46*math.cos(math.radians(a));ly=y+.46*math.sin(math.radians(a))
        g.cylinder("bronze",lx,ly,.28,.10,.32,.075,n=10)
        g.ellipsoid("bronze",lx,ly,.33,.13,.13,.06,n=10,m=5)
    for sx in (-1,1):
        g.tube("bronze",[(x+sx*.77,y-.20,1.40),(x+sx*.79,y-.20,1.66),(x+sx*.79,y+.20,1.66),(x+sx*.77,y+.20,1.40)],.04,n=8)
g=Geometry(mats)
for sign in (-1,1):
    for y in (-134,-111,-88,-65,-42,-19):
        x=sign*37
        g.cylinder("stone_trim",x,y,.085,.36,.22,n=12)
        g.cylinder("timber",x,y,.30,.065,5.4,.045,n=10)
        g.ellipsoid("bronze",x,y,5.78,.09,.09,.16)
        # Draped silk with modeled folds, no invented inscription.
        verts=[(x+sign*u,y+.12*math.sin(u*3+v*2),5.55-v) for v in (0,.35,.70,1.05,1.4,1.75,2.10) for u in (0,.25,.50,.75,1.0,1.25,1.5)]
        g.poly("cloth_red",verts,[(i,i+1,i+8,i+7) for j in range(6) for k in range(6) for i in [j*7+k]])
        g.tube("flag_gold",[verts[j*7+6] for j in range(7)],.028)
    for y in (-12,32):
        censer(g,sign*11,y)
g.finish("Ceremonial_flags_and_bronzes",zones["Ritual"])
# Lights and three named cameras.
# R6: daylight gradient sky (warm bright horizon to deeper zenith, no fog obscuring geometry).
world=bpy.data.worlds.new("Daylight");s.world=world;world.use_nodes=True
wnt=world.node_tree;wbg=wnt.nodes["Background"];wL=wnt.links.new
wco=wnt.nodes.new("ShaderNodeTexCoord");wsep=wnt.nodes.new("ShaderNodeSeparateXYZ");wrmp=wnt.nodes.new("ShaderNodeValToRGB")
wel=wrmp.color_ramp.elements;wel[0].position=0.0;wel[0].color=(.74,.79,.84,1);wel[1].position=.65;wel[1].color=(.24,.40,.64,1)
wmid=wel.new(.18);wmid.color=(.44,.58,.76,1)
wL(wco.outputs["Generated"],wsep.inputs["Vector"]);wL(wsep.outputs["Z"],wrmp.inputs["Fac"])
wL(wrmp.outputs["Color"],wbg.inputs["Color"]);wbg.inputs["Strength"].default_value=.55
def sun(name,vec,energy,color,angle):
    d=bpy.data.lights.new(name,"SUN");d.energy=energy;d.color=color;d.angle=math.radians(angle)
    o=bpy.data.objects.new(name,d);zones["Lighting and cameras"].objects.link(o);o.rotation_euler=Vector(vec).to_track_quat("-Z","Y").to_euler()
sun("Sun",(.65,.40,-.92),3.0,(1,.93,.79),6)
sun("Sky_fill",(-.4,-.4,-1),.48,(.80,.89,1),28)
cams={}
for c in plan["cameras"]:
    d=bpy.data.cameras.new(c["id"]);d.lens=c["lens"];d.clip_start=c.get("clip_start",.35);d.clip_end=1500
    o=bpy.data.objects.new(c["id"],d);zones["Lighting and cameras"].objects.link(o);o.location=c["location"];o.rotation_euler=(Vector(c["target"])-o.location).to_track_quat("-Z","Y").to_euler();cams[c["id"]]=o
s.camera=cams["overview"]
s.render.filepath="//overview.png"
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.clip_start=1.0
            space.clip_end=1800
            space.shading.type="SOLID"
            space.shading.light="STUDIO"
            space.shading.color_type="MATERIAL"
            space.shading.show_shadows=True
            space.shading.show_cavity=True
            space.shading.cavity_type="BOTH"
            space.shading.cavity_ridge_factor=.65
            space.shading.cavity_valley_factor=.65
            space.overlay.show_floor=False
            space.overlay.show_axis_x=False
            space.overlay.show_axis_y=False
            space.region_3d.view_perspective="CAMERA"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"thang_long_imperial_citadel.blend"))
stats={"buildings":len(plan["buildings"]),"corridors":len(plan["corridors"]),"gates":len(plan["gatehouses"]),"unique_prototypes":len(cache),"instances":sum(o.instance_type=="COLLECTION" for o in s.objects),"mesh_faces":sum(len(m.polygons) for m in bpy.data.meshes),"cameras":list(cams),"renders":[],"dragon":{k:dragon_stats[k] for k in ("dragon_tris","bends","dragon_length","long_van_tris")}}
if payload.get("render",True):
    for name,camera in cams.items():
        s.camera=camera;s.render.filepath=str(out/(name+".png"));bpy.ops.render.render(write_still=True);stats["renders"].append(name)
pj.with_suffix(".result.json").write_text(json.dumps(stats,indent=2),encoding="utf8")








