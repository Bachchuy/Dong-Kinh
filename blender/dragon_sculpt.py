"""Hero stair rails of Kinh Thien palace: dragon rail and long-van rail.

Independent of PalaceBuilder. Local axes: X across rail thickness (+X = lane-facing relief
face), Y along the stair (up-stair), Z up. Origin at the foot of the rail, thickness centre.
Evidence tags (A/B/C) live in data/dragon_profile.json. Run inside Blender (bpy, bmesh).
"""
import json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
HEAD_BACK_OVERLAP = 0.20   # skull overlaps this much of the body start
PROFILE = ROOT / "data" / "dragon_profile.json"


def load_profile(path=PROFILE):
    return json.loads(Path(path).read_text(encoding="utf8"))


def val(node):
    return node["v"] if isinstance(node, dict) and "v" in node else node


# ---------------------------------------------------------------- geometry helpers
class Soup:
    """Plain polygon soup; separate closed shells keep their own vertex ranges."""
    def __init__(self):
        self.v, self.f = [], []

    def add(self, verts, faces):
        n = len(self.v)
        self.v.extend(tuple(p) for p in verts)
        self.f.extend(tuple(n + i for i in q) for q in faces)

    def tris(self):
        return sum(len(q) - 2 for q in self.f)


def _interp(table, t):
    """Cubic Hermite (Catmull-Rom style) through table rows [x, v1, v2, ...]; clamped at both ends."""
    n = len(table)
    if t <= table[0][0]:
        return tuple(table[0][1:])
    if t >= table[-1][0]:
        return tuple(table[-1][1:])
    i = 0
    while t > table[i + 1][0]:
        i += 1
    r0, r1, r2, r3 = table[max(i - 1, 0)], table[i], table[i + 1], table[min(i + 2, n - 1)]
    h = r2[0] - r1[0]
    k = (t - r1[0]) / h
    k2, k3 = k * k, k * k * k
    h00, h10, h01, h11 = 2 * k3 - 3 * k2 + 1, k3 - 2 * k2 + k, -2 * k3 + 3 * k2, k3 - k2
    out = []
    for a, b, c, d in zip(r0[1:], r1[1:], r2[1:], r3[1:]):
        m1 = (c - a) * h / max(1e-9, r2[0] - r0[0])
        m2 = (d - b) * h / max(1e-9, r3[0] - r1[0])
        out.append(h00 * b + h10 * m1 + h01 * c + h11 * m2)
    return tuple(out)


def loft(soup, rings, cap_start=True, cap_end=True):
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
             for i in range(len(rings) - 1) for j in range(n)]
    if cap_start:
        c = sum((Vector(p) for p in rings[0]), Vector()) / n
        verts.append(c)
        ci = len(verts) - 1
        faces += [((j + 1) % n, j, ci) for j in range(n)]
    if cap_end:
        c = sum((Vector(p) for p in rings[-1]), Vector()) / n
        verts.append(c)
        ci = len(verts) - 1
        base = (len(rings) - 1) * n
        faces += [(base + j, base + (j + 1) % n, ci) for j in range(n)]
    soup.add(verts, faces)


def tube(soup, pts, radius, n=14, ref=None, caps=(True, True)):
    """Elliptical tube. radius(i, t, angle) -> (rx, ry) or float. ref fixes ring orientation."""
    pts = [Vector(p) for p in pts]
    m = len(pts)
    rings, prev = [], None
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)])
        if tg.length < 1e-9:
            tg = Vector((0, 1, 0))
        tg.normalize()
        if ref is not None:
            e1 = Vector(ref) - tg * Vector(ref).dot(tg)
            if e1.length < 1e-6:
                e1 = tg.orthogonal()
        elif prev is None:
            e1 = tg.orthogonal()
        else:
            e1 = prev - tg * prev.dot(tg)
            if e1.length < 1e-6:
                e1 = tg.orthogonal()
        e1.normalize()
        e2 = tg.cross(e1)
        prev = e1.copy()
        t = i / max(1, m - 1)
        ring = []
        for j in range(n):
            a = j * math.tau / n
            r = radius(i, t, a) if callable(radius) else radius
            rx, ry = (r, r) if isinstance(r, (int, float)) else r
            ring.append(p + e1 * (math.cos(a) * rx) + e2 * (math.sin(a) * ry))
        rings.append(ring)
    loft(soup, rings, caps[0], caps[1])


def ellipsoid(soup, c, rx, ry, rz, n=12, m=8, axes=None):
    c = Vector(c)
    ex, ey, ez = axes if axes else (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1)))
    v = [c - ez * rz]
    for j in range(1, m):
        th = math.pi * j / m
        for i in range(n):
            ph = i * math.tau / n
            v.append(c + ex * (rx * math.sin(th) * math.cos(ph)) + ey * (ry * math.sin(th) * math.sin(ph)) - ez * (rz * math.cos(th)))
    v.append(c + ez * rz)
    f = [(0, 1 + (i + 1) % n, 1 + i) for i in range(n)]
    f += [(1 + j * n + i, 1 + j * n + (i + 1) % n, 1 + (j + 1) * n + (i + 1) % n, 1 + (j + 1) * n + i) for j in range(m - 2) for i in range(n)]
    f += [(1 + (m - 2) * n + i, 1 + (m - 2) * n + (i + 1) % n, len(v) - 1) for i in range(n)]
    soup.add(v, f)


def spiral(center, r0, turns, y_dir, z_dir, x, start_angle=0.0, n=40, r1=None):
    """Planar spiral in the (y,z) plane at x. Returns points."""
    r1 = r0 * 0.18 if r1 is None else r1
    out = []
    for i in range(n):
        t = i / (n - 1)
        a = start_angle + turns * math.tau * t
        r = r0 + (r1 - r0) * t
        out.append(Vector((x, center[0] + (y_dir[0] * math.cos(a) + z_dir[0] * math.sin(a)) * r,
                           center[1] + (y_dir[1] * math.cos(a) + z_dir[1] * math.sin(a)) * r)))
    return out


# ---------------------------------------------------------------- rail frame
class RailFrame:
    """Rail top edge runs parallel to the stair, `band` metres above the upper envelope of the treads.
    The band height is an assumption (C): VASS gives 2.7 m as the rail height, which is not
    reconcilable with a dragon carved over the full 5.2 m run unless the band is above the steps."""
    def __init__(self, length, thickness, band, slope, rise, steps, y_offset=0.0):
        self.L, self.t, self.band_h = length, thickness, band
        self.slope = slope          # stair rise per metre of run
        self.rise = rise            # one riser
        self.y_off = y_offset       # rail foot position along the stair run
        self.steps = steps
        self.h0, self.h1 = self.top(0.0), self.top(length)

    def nosing(self, y):
        """Upper envelope of the tread noses (a safe line above every tread)."""
        return self.slope * (y + self.y_off) + self.rise

    def top(self, y):
        return self.nosing(y) + self.band_h

    def band(self, y):
        return self.band_h

    def mid(self, y):
        return self.nosing(y) + 0.5 * self.band_h


def spine_points(rp, count=360):
    """Dragon spine in the lane-facing plane. Returns (points, frame, t_list, lateral)."""
    L = val(rp["dragon_rail"]["base_length"])
    t_ = val(rp["dragon_rail"]["thickness"])
    st = rp["stair"]
    fr = RailFrame(L, t_, val(rp["dragon_rail"]["band_above_steps"]),
                   val(st["platform_height"]) / val(st["run_total"]), val(st["platform_height"]) / val(st["steps"]), val(st["steps"]))
    dl = val(rp["dragon_rail"]["dragon_length"])
    bends = val(rp["dragon_rail"]["bends"])
    a0, a1 = val(rp["dragon_rail"]["bend_amplitude_start"]), val(rp["dragon_rail"]["bend_amplitude_end"])
    head_len = val(rp["dragon_rail"]["head"]["length"])
    pitch = math.radians(val(rp["dragon_rail"]["head"]["pitch_up_deg"]))
    # Positions are measured along the slope direction (sigma). Head tip sits at sigma_tip and the
    # tail tip at sigma_tip + dragon_length, so dragon length = tip-to-tip along the rail.
    cos_t = 1.0 / math.sqrt(1.0 + fr.slope ** 2)
    sigma_tip = 0.10
    sigma_neck = sigma_tip + head_len * math.cos(pitch) - HEAD_BACK_OVERLAP
    sigma_end = sigma_tip + dl
    pts, ts, lat = [], [], []
    for i in range(count + 1):
        s = i / count
        y = (sigma_neck + (sigma_end - sigma_neck) * s) * cos_t
        slope = (fr.mid(y + 0.01) - fr.mid(y - 0.01)) / 0.02
        d = Vector((0, 1, slope)).normalized()
        n = Vector((0, -d.z, d.y))
        amp = a0 + (a1 - a0) * s
        amp = min(amp, 0.38 * fr.band(y))
        l = amp * math.sin(bends * math.pi * s)
        base = Vector((t_ / 2, y, fr.mid(y)))
        pts.append(base + n * l)
        ts.append(s)
        lat.append(l)
    return pts, fr, ts, lat


def count_bends(lat):
    """Number of half-waves (khuc) of the lateral displacement = zero crossings + 1."""
    eps = 1e-4
    s = [x for x in lat if abs(x) > eps]
    return sum(1 for a, b in zip(s, s[1:]) if (a > 0) != (b > 0)) + 1


# ---------------------------------------------------------------- parts
def slab(fr, thickness, bevel=0.018):
    bm = bmesh.new()
    prof = [(0, 0), (fr.L, 0), (fr.L, fr.h1), (0, fr.h0)]
    front = [bm.verts.new((-thickness / 2, y, z)) for y, z in prof]
    back = [bm.verts.new((thickness / 2, y, z)) for y, z in prof]
    bm.faces.new(list(reversed(front)))
    bm.faces.new(back)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect='EDGES')
    return bm


def dragon_relief(rp):
    """All relief parts of the stone dragon. Returns Soup and info dict."""
    dr = rp["dragon_rail"]
    pts, fr, ts, lat = spine_points(rp)
    t_ = fr.t
    face_x = t_ / 2
    S = Soup()
    table = val(dr["body_radius_table"])
    flat = val(dr["body_flatten_out"])
    rib_pitch = val(dr["belly_ribs"]["pitch"])
    rib_depth = val(dr["belly_ribs"]["depth"])
    # cumulative arc length for belly ribs
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + (b - a).length)

    def body_r(i, t, a):
        r = _interp(table, t)[0]
        # belly = side facing the bottom edge (-n); local e2 direction handled via angle
        belly = max(0.0, -math.sin(a))
        r *= 1.0 + belly * rib_depth / max(r, 0.05) * math.cos(math.tau * arc[i] / rib_pitch)
        return (r * flat, r)  # rx along ref(out X), ry in-plane
    tube(S, pts, body_r, n=22, ref=Vector((1, 0, 0)))
    # --- head
    hd = dr["head"]
    hl = val(hd["length"])
    pitch = math.radians(val(hd["pitch_up_deg"]))
    neck = pts[0]
    d0 = (pts[1] - pts[0]).normalized()
    fwd_plane = -d0
    up_plane = Vector((0, -fwd_plane.z, fwd_plane.y))
    if up_plane.z < 0:
        up_plane = -up_plane
    F = (fwd_plane * math.cos(pitch) + up_plane * math.sin(pitch)).normalized()
    U = F.cross(Vector((1, 0, 0)))
    if U.z < 0:
        U = -U
    Xo = Vector((1, 0, 0))
    stations = val(hd["stations"])
    head_x = face_x + 0.03
    # skull overlaps the first part of the body so neck and head merge (no flat cut)
    origin = Vector((head_x, neck.y, neck.z)) + d0 * HEAD_BACK_OVERLAP
    sx = 1.85

    def head_ring(a, scale=1.0, drop=0.0, n=20):
        w, h, off = _interp(stations, a)
        c = origin + F * (a * hl) + U * (off + drop)
        ring = []
        for j in range(n):
            ang = j * math.tau / n
            cx, sy = math.cos(ang), math.sin(ang)
            px = math.copysign(abs(cx) ** (2 / sx), cx)
            py = math.copysign(abs(sy) ** (2 / sx), sy)
            ring.append(c + Xo * (px * w * scale * flat) + U * (py * h * scale))
        return ring
    rings = [head_ring(-0.32 + 1.32 * i / 24) for i in range(25)]
    loft(S, rings, True, True)
    # lower jaw, tapered back into the cheek so no flat cut is visible
    jaw = []
    for i in range(12):
        u = i / 11
        a = 0.20 + 0.78 * u
        w, h, off = _interp(stations, a)
        taper = math.sin(math.pi * min(1.0, u * 1.12)) ** 0.75
        taper = max(0.06, taper) if u < 0.85 else max(0.15, 1.0 - (u - 0.85) / 0.15 * 0.80)
        c = origin + F * (a * hl) + U * (off - h * 0.88 - 0.01 - 0.045 * (a - 0.20))
        ring = []
        for j in range(16):
            ang = j * math.tau / 16
            ring.append(c + Xo * (math.cos(ang) * w * 0.74 * flat * taper) + U * (math.sin(ang) * h * 0.36 * taper))
        jaw.append(ring)
    loft(S, jaw, True, True)
    # pearl held in the mouth
    pr = val(hd["pearl_radius"])
    ellipsoid(S, origin + F * (hl * 0.80) + U * (-0.03), pr, pr, pr, n=14, m=10)
    # eyes in socket: brow ridge + eye ball
    er = val(hd["eye_radius"]) * 1.2
    ew, eh, eoff = _interp(stations, 0.45)
    for sgn in (1, -1):
        c = origin + F * (hl * 0.45) + U * (eoff + eh * 0.15) + Xo * (sgn * ew * flat * 0.82)
        ellipsoid(S, c, er, er * 1.1, er, n=10, m=8)
        brow = [c + F * (-0.07 + 0.14 * k / 8) + U * (er * 1.3 + 0.03 * math.sin(math.pi * k / 8)) + Xo * (sgn * 0.01) for k in range(9)]
        tube(S, brow, lambda i, t, a: 0.024 * (0.6 + 0.4 * math.sin(math.pi * t)), n=8)
    # nostrils and lion nose
    nw, nh, noff = _interp(stations, 0.86)
    ellipsoid(S, origin + F * (hl * 0.86) + U * (noff + nh * 0.55), 0.12 * flat, 0.09, 0.075, n=12, m=8, axes=(Xo, F, U))
    # tusks
    for sgn in (1, -1):
        base = origin + F * (hl * 0.74) + U * (-0.05) + Xo * (sgn * 0.075 * flat)
        tube(S, [base + F * 0.0, base + F * 0.03 + U * -0.06, base + F * 0.06 + U * -0.11], lambda i, t, a: 0.028 * (1 - 0.85 * t) + 0.003, n=8)
    # horns with a branch, swept ears
    for sgn in (1, -1):
        hb = origin + F * (hl * 0.22) + U * 0.19 + Xo * (sgn * 0.105 * flat)
        main = [hb + (-F) * (0.36 * k / 11) + U * (0.055 * math.sin(math.pi * k / 11) + 0.11 * k / 11) + Xo * (sgn * 0.025 * k / 11) for k in range(12)]
        tube(S, main, lambda i, t, a: 0.032 * (1 - 0.82 * t) + 0.004, n=10)
        br0 = main[5]
        branch = [br0 + (-F) * (0.12 * k / 6) + U * (0.13 * k / 6) + Xo * (sgn * 0.015 * k / 6) for k in range(7)]
        tube(S, branch, lambda i, t, a: 0.018 * (1 - 0.82 * t) + 0.003, n=8)
        eb = origin + F * (hl * 0.17) + U * 0.11 + Xo * (sgn * 0.145 * flat)
        ear = [eb + (-F) * (0.15 * k / 6) + U * (0.04 * math.sin(math.pi * k / 6)) + Xo * (sgn * 0.025 * k / 6) for k in range(7)]
        tube(S, ear, lambda i, t, a: (0.014, 0.038 * math.sin(math.pi * (0.15 + 0.75 * t)) + 0.006), n=8, ref=Xo)
    # whiskers with curled tips (xoan dau), offset laterally so left/right curls stay distinct
    for sgn, up, rr in ((1, 1.0, 0.068), (-1, 0.55, 0.082)):
        w0 = origin + F * (hl * 0.88) + U * 0.02 + Xo * (sgn * 0.095)
        straight = [w0 + F * (0.26 * k / 10) + U * (0.11 * math.sin(math.pi * k / 10) * up) + Xo * (sgn * 0.02 * k / 10) for k in range(11)]
        endp = straight[-1]
        curl = spiral((endp.y, endp.z), rr, 1.35, (F.y, F.z), (U.y, U.z), endp.x, start_angle=math.pi, n=28)
        tube(S, straight + curl, lambda i, t, a: 0.017 * (1 - 0.55 * t) + 0.004, n=8)
    # mane: thick sculpted crest of overlapping swept-back locks along the nape
    ml = val(dr["mane"]["length"])
    lobes = val(dr["mane"]["lobes"])
    for k in range(lobes):
        s0 = 0.005 + 0.022 * k
        i0 = int(s0 * (len(pts) - 1))
        p0 = pts[i0]
        d = (pts[min(i0 + 6, len(pts) - 1)] - pts[max(i0 - 6, 0)]).normalized()
        nn = Vector((0, -d.z, d.y))
        if nn.z < 0:
            nn = -nn
        path = []
        for q in range(16):
            u = q / 15
            path.append(Vector((face_x + 0.035 + 0.025 * math.sin(u * 5 + k), p0.y, p0.z)) + d * (ml * u * (0.50 + 0.08 * k)) + nn * (0.14 - 0.02 * k + 0.06 * math.sin(u * math.pi * 1.4 + k) + 0.03 * u))
        tube(S, path, lambda i, t, a: (0.024, 0.072 * (1 - t) ** 0.6 + 0.006), n=10, ref=Xo)
    # dorsal fin: flame shaped, evenly spread
    fn = val(dr["dorsal_fin"]["count"])
    fh = val(dr["dorsal_fin"]["height"])
    for k in range(fn):
        s = 0.06 + 0.90 * k / (fn - 1)
        i = min(len(pts) - 1, int(s * (len(pts) - 1)))
        p = pts[i]
        d = (pts[min(i + 5, len(pts) - 1)] - pts[max(i - 5, 0)]).normalized()
        nn = Vector((0, -d.z, d.y))
        if nn.z < 0:
            nn = -nn
        r = _interp(table, s)[0]
        h = fh * (1 - 0.55 * s)
        path = [p + nn * (r * 0.92 + h * u) + d * (h * 0.9 * u * u) + Xo * (r * flat * 0.1) for u in [q / 5 for q in range(6)]]
        tube(S, path, lambda i, t, a: (0.010, 0.03 * (1 - t) ** 0.8 + 0.003), n=6, ref=Xo)
    # legs and claws: smooth Bezier spline embedded in the body flank (no protruding shoulder box/ball)
    legs = val(dr["legs"]["anchors_t"])
    poses = val(dr["legs"]["pose"])
    claws = val(dr["legs"]["claws_per_foot"])
    for idx, (ta, pose) in enumerate(zip(legs, poses)):
        i = min(len(pts) - 1, int(ta * (len(pts) - 1)))
        p = pts[i]
        d = (pts[min(i + 5, len(pts) - 1)] - pts[max(i - 5, 0)]).normalized()
        nn = Vector((0, -d.z, d.y))
        if nn.z < 0:
            nn = -nn
        r = _interp(table, ta)[0]
        shoulder = Vector((face_x + 0.005, p.y, p.z)) - Vector((0, nn.y, nn.z)) * (r * 0.35)
        if pose == "front_reach_whisker":
            elbow = shoulder + (-d) * 0.16 + (-nn) * 0.08 + Xo * 0.025
            foot = shoulder + (-d) * 0.34 + nn * 0.08 + Xo * 0.025
        elif pose == "rear_tucked":
            elbow = shoulder + d * 0.16 + (-nn) * 0.12 + Xo * 0.02
            foot = shoulder + d * 0.32 + (-nn) * 0.04 + Xo * 0.015
        else:
            elbow = shoulder + (-nn) * 0.12 + d * (0.07 if idx == 1 else -0.07) + Xo * 0.02
            foot = shoulder + (-nn) * 0.21 + d * (0.17 if idx == 1 else -0.17) + Xo * 0.015
        leg = [(1 - u) ** 2 * shoulder + 2 * (1 - u) * u * elbow + u ** 2 * foot for u in [q / 8 for q in range(9)]]
        tube(S, leg, lambda i, t, a: (0.052 if t < 0.2 else 0.065 * (1 - 0.42 * t), 0.105 * (1 - 0.55 * t)), n=12, ref=Xo, caps=(True, True))
        ellipsoid(S, foot, 0.036, 0.048, 0.034, n=10, m=7)
        fdir = (foot - elbow).normalized()
        side = Xo.cross(fdir).normalized()
        for c in range(claws):
            off = (c - (claws - 1) / 2) * 0.015
            f0 = foot + side * off + fdir * 0.02
            claw = [f0 + fdir * (0.062 * k / 4) + nn * (0.012 * (k / 4) ** 2) * (1 if pose != 'mid_brace' else -1) for k in range(5)]
            tube(S, claw, lambda i, t, a: 0.011 * (1 - 0.88 * t) + 0.0015, n=5)
    # clouds at high bends (3 lobes) and waves along the lower edge
    pts_arr = pts
    nl = val(dr["clouds"]["lobes_per_cloud"])
    for s in [(2 * k + 1) / (2 * val(dr["bends"])) for k in range(val(dr["bends"]))]:
        i = min(len(pts) - 1, int(s * (len(pts) - 1)))
        if lat[i] > 0.01:  # peak toward the top edge
            p = pts[i]
            d = (pts[min(i + 5, len(pts) - 1)] - pts[max(i - 5, 0)]).normalized()
            nn = Vector((0, -d.z, d.y))
            if nn.z < 0:
                nn = -nn
            room = fr.top(p.y) - p.z
            for k in range(nl):
                ang = math.radians(35 + 40 * k)
                cdir = d * math.cos(ang) + nn * math.sin(ang)
                c = Vector((0, p.y, p.z)) + cdir * (0.11 + 0.05 * k)
                rr = min(0.065 - 0.012 * k, max(0.02, room * 0.45))
                sp = spiral((c.y, c.z), rr, 1.25, (d.y, d.z), (nn.y, nn.z), face_x + 0.01, start_angle=ang, n=24)
                tube(S, sp, lambda i, t, a: (0.012, 0.016 * (1 - 0.6 * t) + 0.003), n=6, ref=Xo)
    nw = val(dr["waves"]["count"])
    # continuous wave band along the lower edge (water the dragon crawls on) with a curl per crest
    wave_pts = []
    y0w, y1w = 0.35, 4.55
    for q in range(160):
        u = q / 159
        y = y0w + (y1w - y0w) * u
        wave_pts.append(Vector((face_x + 0.005, y, fr.nosing(y) + 0.09 + 0.045 * math.sin(u * math.tau * nw))))
    tube(S, wave_pts, lambda i, t, a: (0.012, 0.026), n=8, ref=Xo)
    for k in range(nw):
        y = y0w + (y1w - y0w) * (k + 0.25) / nw
        z = fr.nosing(y) + 0.09 + 0.045 + 0.02
        sp = spiral((y, z + 0.05), 0.075, 1.2, (1, 0), (0, 1), face_x + 0.005, start_angle=-math.pi / 2, n=26)
        tube(S, sp, lambda i, t, a: (0.012, 0.020 * (1 - 0.6 * t) + 0.004), n=6, ref=Xo)
    d_ax = Vector((0, 1, fr.slope)).normalized()
    head_tip = origin + F * hl
    info = {"spine_extent_y": (pts[-1].y - pts[0].y), "bends": count_bends(lat), "frame": fr,
            "head_tip": head_tip, "tail_tip": pts[-1], "axis": d_ax,
            "dragon_length_measured": abs((pts[-1] - head_tip).dot(d_ax))}
    return S, info


def long_van_relief(rp):
    lv = rp["long_van_rail"]
    t_ = val(lv["thickness"])
    L = val(lv["base_length"])
    st = rp["stair"]
    fr = RailFrame(L, t_, val(lv["band_above_steps"]),
                   val(st["platform_height"]) / val(st["run_total"]), val(st["platform_height"]) / val(st["steps"]), val(st["steps"]),
                   y_offset=val(st["run_total"]) - L)
    fx = t_ / 2
    S = Soup()
    # two large carved panels with raised frames, dragon-cloud (long van) and lotus vine (hoa sen day)
    Xo = Vector((1, 0, 0))
    for p in range(val(lv["panels"])):
        y0 = 0.25 + p * (L - 0.5) / 2
        y1 = y0 + (L - 0.5) / 2 - 0.12
        # raised beveled border rails around the panel
        for z_fn in (lambda yy: fr.nosing(yy) + 0.05, lambda yy: fr.top(yy) - 0.05):
            tube(S, [Vector((fx + 0.006, y0 + (y1 - y0) * k / 12, z_fn(y0 + (y1 - y0) * k / 12))) for k in range(13)], (0.014, 0.020), n=6, ref=Xo)
        for yy in (y0, y1):
            tube(S, [Vector((fx + 0.006, yy, fr.nosing(yy) + 0.05)), Vector((fx + 0.006, yy, fr.top(yy) - 0.05))], (0.014, 0.020), n=6, ref=Xo)
        # main dragon-cloud (long van) diagonal S-curve
        path = []
        for q in range(120):
            u = q / 119
            y = y0 + 0.08 + (y1 - y0 - 0.16) * u
            band = fr.band(y) - 0.14
            z = fr.nosing(y) + 0.07 + band * (0.52 + 0.30 * math.sin(u * math.tau * 1.5 + p))
            path.append(Vector((fx + 0.012, y, z)))
        tube(S, path, lambda i, t, a: (0.018, 0.044 * (0.35 + 0.65 * math.sin(math.pi * t)) + 0.005), n=8, ref=Xo)
        # intertwining lotus vine (hoa sen day)
        vine = []
        for q in range(100):
            u = q / 99
            y = y0 + 0.10 + (y1 - y0 - 0.20) * u
            band = fr.band(y) - 0.14
            z = fr.nosing(y) + 0.07 + band * (0.48 - 0.28 * math.sin(u * math.tau * 1.5 + p))
            vine.append(Vector((fx + 0.008, y, z)))
        tube(S, vine, lambda i, t, a: (0.010, 0.016), n=6, ref=Xo)
        # 3-lobe large clouds + 1-lobe small clouds + lotus blossoms
        for c in range(val(lv["cloud_lobes_large"])):
            q = int(120 * (0.18 + 0.28 * c))
            py, pz = path[q].y, path[q].z
            for k in range(3):
                sp = spiral((py + (k - 1) * 0.06, pz + 0.05 + 0.03 * (1 - abs(k - 1))), 0.06 - 0.01 * k, 1.3, (1, 0), (0, 1), fx + 0.015, start_angle=c + k, n=20)
                tube(S, sp, lambda i, t, a: (0.011, 0.016 * (1 - 0.6 * t) + 0.003), n=6, ref=Xo)
        q = int(120 * 0.86)
        sp = spiral((path[q].y, path[q].z + 0.05), 0.042, 1.2, (1, 0), (0, 1), fx + 0.015, n=18)
        tube(S, sp, lambda i, t, a: (0.010, 0.013 * (1 - 0.6 * t) + 0.003), n=6, ref=Xo)
        # lotus flowers along the vine
        for f_u in (0.28, 0.70):
            qy = vine[int(99 * f_u)].y
            qz = vine[int(99 * f_u)].z
            ellipsoid(S, Vector((fx + 0.014, qy, qz)), 0.014, 0.032, 0.032, n=8, m=6)
            for pet in range(5):
                ang = math.radians(-60 + 30 * pet)
                ellipsoid(S, Vector((fx + 0.012, qy + 0.065 * math.sin(ang), qz + 0.065 * math.cos(ang))), 0.012, 0.022, 0.042, n=6, m=5)
    return S, fr


# ---------------------------------------------------------------- blender object creation
def _soup_to_object(S, name, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(S.v, [], S.f)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    return ob


def _bm_to_object(bm, name, mat):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    if mat is not None:
        me.materials.append(mat)
    return ob


def unwrap(ob, angle=66.0, margin=0.004):
    """Smart UV project with automatic packing; temporarily links the object to the scene."""
    sc = bpy.context.scene
    linked = False
    if ob.name not in sc.collection.all_objects:
        sc.collection.objects.link(ob)
        linked = True
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    ob.select_set(False)
    if linked:
        sc.collection.objects.unlink(ob)


def build_all(collection, mats=None, profile=None):
    """Create prototypes DragonRail and LongVanRail in `collection`. Returns stats dict."""
    rp = profile or load_profile()
    mats = mats or {}
    stone = mats.get("stone")
    trim = mats.get("stone_trim", stone)
    stats = {}
    # dragon rail
    fr_d = None
    S, info = dragon_relief(rp)
    fr_d = info["frame"]
    relief = _soup_to_object(S, "DragonRail_relief", trim, smooth=True)
    sl = _bm_to_object(slab(fr_d, fr_d.t), "DragonRail_slab", stone)
    for ob in (relief, sl):
        unwrap(ob)
        collection.objects.link(ob)
    stats["dragon_tris"] = sum(len(p.vertices) - 2 for ob in (relief, sl) for p in ob.data.polygons)
    stats["dragon_relief_tris"] = sum(len(p.vertices) - 2 for p in relief.data.polygons)
    stats["bends"] = info["bends"]
    stats["dragon_length"] = round(info["dragon_length_measured"], 4)
    # long van rail
    S2, fr_l = long_van_relief(rp)
    relief2 = _soup_to_object(S2, "LongVanRail_relief", trim, smooth=True)
    sl2 = _bm_to_object(slab(fr_l, fr_l.t), "LongVanRail_slab", stone)
    for ob in (relief2, sl2):
        unwrap(ob)
        collection.objects.link(ob)
    stats["long_van_tris"] = sum(len(p.vertices) - 2 for ob in (relief2, sl2) for p in ob.data.polygons)
    stats["objects"] = [o.name for o in collection.objects]
    return stats
