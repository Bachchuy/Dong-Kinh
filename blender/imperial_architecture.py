"""Scene-scale procedural architecture; reusable batched meshes and collection instances."""
import math, random
import bpy
from mathutils import Vector

class Geometry:
    def __init__(self, mats): self.mats=mats; self.buckets={}
    def poly(self,k,v,f):
        vs,fs=self.buckets.setdefault(k,([],[])); n=len(vs);vs.extend(v);fs.extend(tuple(n+i for i in q) for q in f)
    def box(self,k,x,y,z,w,d,h,top=1):
        v=[(x+u*w*s/2,y+t*d*s/2,zz) for zz,s in ((z,1),(z+h,top)) for u,t in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.poly(k,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    def cylinder(self,k,x,y,z,r,h,r2=None,n=12):
        r2=r if r2 is None else r2
        v=[(x+rr*math.cos(i*math.tau/n),y+rr*math.sin(i*math.tau/n),zz) for rr,zz in ((r,z),(r2,z+h)) for i in range(n)]
        self.poly(k,v,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)])
    def tube(self,k,pts,r,n=6):
        verts=[]
        previous=None
        for i,p in enumerate(pts):
            tangent=(Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)])).normalized()
            # Parallel transport the cross section to avoid flipped/degenerate quads.
            u=previous-tangent*previous.dot(tangent) if previous is not None else Vector((0,0,0))
            if u.length<.001:
                axis=min((Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))),key=lambda a:abs(a.dot(tangent)))
                u=tangent.cross(axis)
            u.normalize(); v=tangent.cross(u);previous=u.copy()
            verts.extend(tuple(Vector(p)+r*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n))) for j in range(n))
        self.poly(k,verts,[tuple(reversed(range(n))),tuple(range((len(pts)-1)*n,len(pts)*n))]+[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(len(pts)-1) for j in range(n)])
    def ellipsoid(self,k,x,y,z,rx,ry,rz,n=12,m=8):
        v=[(x,y,z-rz)]+[(x+rx*math.sin(math.pi*j/m)*math.cos(i*math.tau/n),y+ry*math.sin(math.pi*j/m)*math.sin(i*math.tau/n),z-rz*math.cos(math.pi*j/m)) for j in range(1,m) for i in range(n)]+[(x,y,z+rz)]
        f=[(0,1+(i+1)%n,1+i) for i in range(n)]+[(1+j*n+i,1+j*n+(i+1)%n,1+(j+1)*n+(i+1)%n,1+(j+1)*n+i) for j in range(m-2) for i in range(n)]+[(1+(m-2)*n+i,1+(m-2)*n+(i+1)%n,len(v)-1) for i in range(n)]
        self.poly(k,v,f)
    def finish(self,name,collection):
        for k,(v,f) in self.buckets.items():
            me=bpy.data.meshes.new(name+"_"+k);me.from_pydata(v,[],f);me.update()
            me.validate(verbose=False)
            if k in {"leaf","leaf2","skin","cloth_red","cloth_blue","cloth_green","cloth_dark"}:
                for face in me.polygons:face.use_smooth=True
            ob=bpy.data.objects.new(name+"_"+k,me);collection.objects.link(ob);me.materials.append(self.mats[k])

class RoofBuilder:
    def __init__(self,g):self.g=g
    def build(self,w,d,z,h,mat,upper=True,detail=1):
        g=self.g; hx=w/2;hy=d/2;tx=hx*.63;ty=hy*.04 if upper else hy*.55
        def p(side,u,t,dz=0):
            x=hx+(tx-hx)*t;y=hy+(ty-hy)*t
            zz=z+h*(.28*t+.72*t*t)+h*.12*abs(u)**6*(1-t)**3+dz
            return ((u*x,-y,zz),(x,u*y,zz),(-u*x,y,zz),(-x,-u*y,zz))[side]
        for side in range(4):
            N=max(12,min(160,round((w if side%2==0 else d)/(.38 if detail==2 else .55 if detail else 1.1))));M=12 if detail==2 else 8
            vv=[p(side,-1+2*i/N,j/M) for j in range(M+1) for i in range(N+1)]
            g.poly(mat,vv,[(q,q+1,q+N+2,q+N+1) for j in range(M) for i in range(N) for q in [j*(N+1)+i]])
            # Fascia follows the curved eave, with a thick edge and soffit.
            low=[p(side,-1+2*i/N,0,-.24) for i in range(N+1)]
            high=[p(side,-1+2*i/N,0,-.015) for i in range(N+1)]
            g.poly("lacquer",low+high,[(i,i+1,N+2+i,N+1+i) for i in range(N)])
            # Sample the curved underside instead of bridging it with a flat plane.
            soffit=[p(side,-1+2*i/N,j*.11,-.25) for j in range(7) for i in range(N+1)]
            g.poly("timber",soffit,[(q,q+N+1,q+N+2,q+1) for j in range(6) for i in range(N) for q in [j*(N+1)+i]])
            if detail==2:
                for i in range(1,N,2):
                    u=-1+2*i/N
                    g.tube("lacquer",[p(side,u,t,-.30) for t in (0,.12,.26,.40)],.085,n=6)
            # Curved ceramic ribs, with actual profile and repeated seams.
            for i in range(1,N):
                u=-1+2*i/N
                vs=[p(side,u+math.cos(k*math.pi/3)*.72/N,j/M,.025+math.sin(k*math.pi/3)*.09) for j in range(M+1) for k in range(4)]
                g.poly(mat+"_rib",vs,[(q,q+1,q+5,q+4) for j in range(M) for k in range(3) for q in [j*4+k]])
            # Real under-eave fascia and tile ends; hero roof adds cross-course lips.
            if detail==2:
                for j in range(1,9):
                    t=j/9
                    for i in range(1,N):
                        u=-1+2*i/N
                        a=p(side,u-.62/N,t,.045);b=p(side,u+.62/N,t,.045)
                        g.tube(mat+"_rib",[a,b],.036,n=5)
                for i in range(1,N,2):
                    x,y,zz=p(side,-1+2*i/N,0)
                    g.box("timber",x,y,zz-.22,.18,.18,.18)
            g.tube("timber",[p(side,-1+2*i/N,0,-.07) for i in range(N+1)],.12)
            g.tube(mat+"_rib",[p(side,-1+2*i/N,0,.06) for i in range(N+1)],.085)
            if side in (0,2):
                for u in (-1,1):
                    g.tube(mat+"_rib",[p(side,u,j/M,.13) for j in range(M+1)],.14)
                    x,y,zz=p(side,u,0,.1)
                    g.tube(mat+"_rib",[(x*.97,y*.97,zz),(x,y,zz+.05),(x*1.012,y*1.012,zz+.26)],.095)
        g.poly(mat,[p(i,-1,1) for i in range(4)],[(0,1,2,3)])
        if upper:
            g.tube(mat+"_rib",[(-tx,0,z+h+.1),(tx,0,z+h+.1)],.19)
            for sign in (-1,1):
                g.tube(mat+"_rib",[(sign*(tx-1.1),0,z+h+.10),(sign*(tx-.40),0,z+h+.23),(sign*tx,0,z+h+.48),(sign*(tx+.13),0,z+h+.73)],.16)
                if detail==2:
                    g.tube(mat+"_rib",[(sign*(tx-1.4),0,z+h+.15),(sign*(tx-.8),0,z+h+.45),(sign*(tx-.25),0,z+h+.28),(sign*(tx+.10),0,z+h+.62)],.22,n=10)
                    g.ellipsoid(mat+"_rib",sign*(tx+.13),0,z+h+.69,.23,.17,.21)
                    g.tube(mat+"_rib",[(sign*(tx+.05),0,z+h+.79),(sign*(tx-.18),0,z+h+1.02)],.07)

class PalaceBuilder:
    def __init__(self,g):self.g=g
    def build(self,w,d,bays,roof,base,h,tiers=1,open_gallery=False,royal=False,depth_bays=None):
        g=self.g; b=base; span=w*.83; dep=d*.75; r=max(.13,min(.52,h*.055))
        g.box("stone",0,0,0,w,d,b,top=.97);g.box("stone_trim",0,0,b-.14,w*1.015,d*1.015,.145)
        if not open_gallery:
            if royal:
                # Three distinct stair flights, twelve treads, stone dragon balustrades.
                for cx,ww in ((-w*.166,w*.145),(0,w*.16),(w*.166,w*.145)):
                    for i in range(12):
                        hh=b*(i+1)/12; yy=-d/2-(12-i)*.48
                        g.box("stone",cx,yy,0,ww,.51,hh)
                        g.box("stone_trim",cx,yy-.025,hh-.065,ww+.05,.50,.075)
                for xx in (-w*.25,-w*.083,w*.083,w*.25):
                    # Sculptural rail approximates the dragon silhouette, not a scan.
                    pts=[(xx,-d/2-6.0,.52),(xx,-d/2-5.1,.70),(xx,-d/2-4.1,1.20),(xx,-d/2-3.1,1.82),(xx,-d/2-1.7,2.62),(xx,-d/2,b+.55)]
                    # Interpretive stone dragon: curved body, relief scales, head and horns.
                    y0=-d/2-6.02
                    path=[(xx+.11*math.sin(t*math.tau*2),y0+6.02*t,.53+(b+.02)*t+.12*math.sin(t*math.pi)) for t in [j/36 for j in range(37)]]
                    g.tube("stone_trim",path,.29,n=12)
                    for j in range(2,35,2):
                        x1,y1,z1=path[j]
                        g.ellipsoid("stone",x1,y1,z1+.23,.12,.14,.13,n=8,m=5)
                        for side in (-1,1):
                            g.tube("stone",[(x1+side*.22,y1-.10,z1+.04),(x1+side*.28,y1,z1+.10),(x1+side*.22,y1+.10,z1+.04)],.026,n=5)
                    g.ellipsoid("stone_trim",xx,y0-.04,.57,.34,.43,.32)
                    g.ellipsoid("stone_trim",xx,y0-.34,.48,.30,.30,.17)
                    g.tube("stone",[(xx-.24,y0-.48,.44),(xx,y0-.59,.42),(xx+.24,y0-.48,.44)],.029,n=6)
                    for sign in (-1,1):
                        g.ellipsoid("stone",xx+sign*.26,y0-.16,.66,.075,.085,.065,n=8,m=6)
                        g.tube("stone_trim",[(xx+sign*.20,y0+.05,.77),(xx+sign*.28,y0+.18,.98),(xx+sign*.22,y0+.34,1.04)],.07,n=8)
                        g.tube("stone_trim",[(xx+sign*.24,y0-.32,.49),(xx+sign*.43,y0-.46,.52),(xx+sign*.52,y0-.31,.62)],.047,n=6)
                        for t in (.27,.68):
                            u,v,q=path[int(t*36)]
                            g.tube("stone_trim",[(u,v,q),(u+sign*.32,v-.20,q-.15),(u+sign*.39,v-.43,q-.18)],.09,n=8)
                    for i in range(5):
                        yy=-d/2-5.7+i*1.12;hh=.34+i*b/5
                        g.box("stone",xx,yy,0,.56,1.15,hh)

                # Tiered plinth courses and panels; terrace rails have actual posts and infill.
                for z in (.28,b*.48,b-.20):
                    g.box("stone_trim",0,0,z,w*1.018,d*1.018,.12)
                def rail(x0,y0,x1,y1):
                    L=math.hypot(x1-x0,y1-y0);n=max(1,round(L/2.4));along=abs(x1-x0)>abs(y1-y0)
                    for j in range(n+1):
                        t=j/n;x=x0+(x1-x0)*t;y=y0+(y1-y0)*t
                        g.box("stone_trim",x,y,b,.39,.39,.98)
                        g.box("stone_trim",x,y,b+.91,.51,.51,.14)
                        if j<n:
                            t=(j+.5)/n;x=x0+(x1-x0)*t;y=y0+(y1-y0)*t
                            g.box("stone",x,y,b+.20,L/n-.36 if along else .23,.23 if along else L/n-.36,.48)
                            g.box("stone_trim",x,y,b+.68,L/n if along else .32,.32 if along else L/n,.14)
                for sx in (-1,1):
                    rail(sx*w*.47,-d*.46,sx*w*.47,d*.46)
                    rail(sx*w*.47,-d*.46,sx*w*.26,-d*.46)
                rail(-w*.47,d*.46,w*.47,d*.46)
            else:
                for i in range(4):
                    hh=b*(i+1)/4
                    g.box("stone_trim",0,-d/2-(4-i)*.42,0,w*.31,.46,hh)
        xs=[span*(-.5+j/bays) for j in range(bays+1)]
        ys=[dep*(-.5+j/(depth_bays or 3)) for j in range((depth_bays or 3)+1)]
        coords={(x,y) for x in xs for y in (ys[0],ys[-1])}|{(x,y) for x in (xs[0],xs[-1]) for y in ys}
        for x,y in coords:
            g.cylinder("stone_trim",x,y,b,r*1.5,.18,n=12)
            g.cylinder("lacquer",x,y,b+.18,r,h-.30,r*.84,n=16)
            g.cylinder("timber",x,y,b+h-.17,r*1.23,.17,n=12)
            # Stacked timber bracket arms, stepped cantilever.
            for j in range(3):
                g.box("lacquer" if j!=1 else "timber",x,y,b+h+j*.15,r*(2.6+j*.8),r*(2.3+j*.8),.16)
        if royal:
            for x,y in coords:
                # Layered bracket sets: transverse arms, bearing blocks, exposed rafter ends.
                for j in range(3):
                    zz=b+h+.08+j*.16
                    g.box("timber",x,y,zz,r*(3.6+j*.9),r*.85,.16)
                    g.box("lacquer",x,y,zz+.04,r*.90,r*(3.5+j*.9),.17)
                    for sign in (-1,1):
                        g.box("gold_rib",x+sign*r*(1.25+j*.35),y,zz+.13,r*.67,r*.95,.12)
                g.cylinder("stone_trim",x,y,b+.17,r*1.22,.07,n=16)
            for y in (ys[0],ys[-1]):
                g.box("timber",0,y,b+h-.56,w*.91,r*1.8,.13)
                for j in range(bays*5+1):
                    x=span*(-.5+j/(bays*5))
                    g.box("lacquer",x,y,b+h+.28,.16,.85,.14)
        for y in (ys[0],ys[-1]):g.box("lacquer",0,y,b+h-.13,w*.91,r*1.5,.38)
        for x in (xs[0],xs[-1]):g.box("lacquer",x,0,b+h-.13,r*1.5,d*.84,.38)
        if not open_gallery:
            g.box("darkwood",0,0,b,w*.72,d*.57,h*.90)
            for y in (-d*.292,d*.292):
                for x0,x1 in zip(xs,xs[1:]):
                    x=(x0+x1)/2; ww=(x1-x0)*.88
                    for sign in (-1,1):
                        px=x+sign*ww*.245
                        g.box("lacquer",px,y,b+.15,ww*.46,.22,h*.75)
                        for j in range(2):g.box("darkwood",px,y+( .13 if y>0 else -.13),b+.35+j*h*.34,ww*.31,.045,h*.27)
                        g.box("timber",px,y+( .16 if y>0 else -.16),b+h*.42,ww*.40,.07,.12)
                    g.box("timber",x,y,b+h*.80,ww,.27,.22)
                    if royal:
                        sy=1 if y>0 else -1
                        for px in (x-ww*.42,x,x+ww*.42):
                            g.box("lacquer",px,y+sy*.18,b+.22,.10,.09,h*.70)
                        for j in range(5):
                            g.box("lacquer",x-ww*.36+j*ww*.18,y+sy*.19,b+h*.56,.07,.06,h*.17)
                        for j in range(3):
                            g.box("gold_rib",x,y+sy*.20,b+h*(.56+j*.065)+.015,ww*.79,.07,.045)
                        g.box("lacquer",x,y+sy*.19,b+h*.41,ww*.86,.09,.13)
            if royal:
                for sx in (-1,1):
                    for y0,y1 in zip(ys,ys[1:]):
                        yy=(y0+y1)/2
                        g.box("lacquer",sx*w*.362,yy,b+.18,.20,(y1-y0)*.86,h*.71)
                        for j in range(4):
                            g.box("timber",sx*w*.365,yy+(j-1.5)*(y1-y0)*.16,b+h*.36,.12,.07,h*.29)
        roofb=RoofBuilder(g);e=b+h+.43
        roofb.build(w*1.07,d*1.10,e,h*(.39 if royal else .51),roof,upper=tiers==1,detail=2 if royal else 1)
        if tiers==2:
            zz=e+h*(.37 if royal else .47)
            g.box("lacquer",0,0,zz,w*.65,d*.48,h*.36)
            for y in (-d*.25,d*.25):
                for x in xs[1:-1]:g.box("timber",x*.75,y,zz+.12,.18,.23,h*.28)
            roofb.build(w*.88 if royal else w*.82,d*.80 if royal else d*.78,zz+h*.38,h*(.59 if royal else .64),roof,detail=2 if royal else 1)

class GateBuilder:
    def __init__(self,g):self.g=g
    def build(self,w,d,arches,roof,pavilion=True):
        g=self.g;h=6.0 if arches>=3 else 5.1
        centers=[(i-(arches-1)/2)*w/arches for i in range(arches)]
        rs=[min(w/arches*.31,2.0 if i==(arches-1)/2 else 1.65) for i in range(arches)]
        spring=2.4;cursor=-w/2
        for c,r in zip(centers,rs):
            left=c-r;right=c+r
            if left>cursor:g.box("stone",(left+cursor)/2,0,0,left-cursor,d,h)
            for j in range(20):
                a=j*math.pi/20;b=(j+1)*math.pi/20
                p=(c+r*math.cos(a),spring+r*math.sin(a));q=(c+r*math.cos(b),spring+r*math.sin(b))
                p2=(c+(r-.015)*math.cos(a),spring+(r-.015)*math.sin(a));q2=(c+(r-.015)*math.cos(b),spring+(r-.015)*math.sin(b))
                for k,shape,depth in [("stone",[p,q,(q[0],h),(p[0],h)],d),("stone_trim",[p2,q2,(c+(r+.23)*math.cos(b),spring+(r+.23)*math.sin(b)),(c+(r+.23)*math.cos(a),spring+(r+.23)*math.sin(a))],d+.18)]:
                    v=[(x,y,z) for y in (-depth/2,depth/2) for x,z in shape]
                    g.poly(k,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            cursor=right
        if cursor<w/2:g.box("stone",(cursor+w/2)/2,0,0,w/2-cursor,d,h)
        g.box("stone_trim",0,0,h,w+.5,d+.5,.3)
        if not pavilion:return h+.3
        # One elevated pavilion, not a copy of the imperial throne hall.
        p=Geometry(g.mats);PalaceBuilder(p).build(w*.77,d*.84,5 if arches>=3 else 3,roof,.35,3.7,2 if arches>=3 else 1,True)
        for k,(v,f) in p.buckets.items():g.poly(k,[(x,y,z+h+.3) for x,y,z in v],f)

class WallBuilder:
    def __init__(self,g):self.g=g
    def build(self,rect,height,width,gates):
        g=self.g;x0,y0,x1,y1=rect
        sides=[("south",x0,y0,x1,y0),("east",x1,y0,x1,y1),("north",x1,y1,x0,y1),("west",x0,y1,x0,y0)]
        for side,ax,ay,bx,by in sides:
            L=math.hypot(bx-ax,by-ay);ux=(bx-ax)/L;uy=(by-ay)/L;nx=-uy;ny=ux
            gap=next((q["width"] for q in gates if q["side"]==side),0)
            spans=[(0,(L-gap)/2),((L+gap)/2,L)] if gap else [(0,L)]
            def point(t,v,z):
                # Miter corners at every masonry layer; shared endpoints.
                if abs(t)<1e-8:t+=v
                elif abs(t-L)<1e-8:t-=v
                return (ax+ux*t+nx*v,ay+uy*t+ny*v,z)
            def course(k,l,r,z0,z1,a,b,c,d):
                v=[point(t,u,z) for z,lo,hi in ((z0,a,b),(z1,c,d)) for t,u in ((l,lo),(r,lo),(r,hi),(l,hi))]
                g.poly(k,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
            for l,r in spans:
                course("stone",l,r,0,height,-width/2,width/2,-width*.36,width*.36)
                for row in range(7):
                    z0=height*.08+row*height*.115;z1=z0+height*.112
                    step=max(.75,width*.6);cuts=[l];t=l+step*(.5 if row%2 else 1)
                    while t<r-.15:cuts.append(t);t+=step
                    cuts.append(r)
                    for u,v in zip(cuts,cuts[1:]):
                        for sign in (-1,1):
                            q=width*(.50-.14*z0/height);q1=width*(.50-.14*z1/height)
                            lo,hi=sorted((sign*(q+.025),sign*(q-.14)));lo1,hi1=sorted((sign*(q1+.025),sign*(q1-.14)))
                            course("stone_trim" if (row+int(u/step))%7==0 else "stone",u+(0 if u==0 else .018),v-(0 if v==L else .018),z0,z1,lo,hi,lo1,hi1)
                course("stone_trim",l,r,height,height+.18,-width*.40,width*.40,-width*.40,width*.40)
                for sign in (-1,1):
                    lo,hi=sorted((sign*width*.23,sign*width*.40));course("stone",l,r,height+.18,height+.85,lo,hi,lo,hi)
                    course("stone_trim",l,r,height+.85,height+.97,lo-.04,hi+.04,lo-.04,hi+.04)


class DoanMonBuilder:
    """Interpretive Lê sơ ceremonial gate, based on axial five-door composition."""
    def __init__(self,g):self.g=g
    def build(self,w,d):
        g=self.g;z=GateBuilder(g).build(w,d,5,"gold",pavilion=False)
        def pavilion(x,width,depth,roof,tiers):
            p=Geometry(g.mats)
            PalaceBuilder(p).build(width,depth,5 if tiers==2 else 3,roof,.30,3.7 if tiers==2 else 2.8,tiers,True)
            for k,(v,f) in p.buckets.items():g.poly(k,[(u+x,y,zz+z) for u,y,zz in v],f)
        pavilion(0,w*.38,d*.86,"gold",2)
        for sign in (-1,1):
            pavilion(sign*w*.345,w*.24,d*.80,"green",1)
            # Continuous low parapets along the gate platform.
            for y in (-d*.46,d*.46):
                g.box("stone_trim",sign*w*.34,y,z,w*.29,.28,.52)
                for j in range(5):
                    g.box("stone_trim",sign*w*.34+(j-2)*w*.061,y,z,.34,.34,.78)
        # Stone facing course bands on the solid end piers (do not obstruct vaults).
        for sign in (-1,1):
            for j in range(7):
                g.box("stone_trim",sign*w*.473,-d/2-.035,.35+j*.72,w*.046,.12,.06)



