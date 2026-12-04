"""Hero stair rails of Kinh Thien palace: dragon rail (round sculpture on top) and long-van rail.

Independent of PalaceBuilder. Local axes: X across rail thickness (centre X=0), Y along the
stair (up-stair), Z up. Origin at the foot of the rail, thickness centre.
Evidence tags (A/B/C) live in data/dragon_profile.json. Run inside Blender (bpy, bmesh).
"""
import json, math
from pathlib import Path
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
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
    """Slab top runs parallel to the stair, `band` metres above the tread noses.
    VASS 2.7 m is the rail height at the top end level with the platform; the band above
    the tread noses forms the sloped coping on which the dragon troughs rest (B/C)."""
    def __init__(self, length, thickness, band, slope, rise, steps, y_offset=0.0):
        self.L, self.t, self.band_h = length, thickness, band
        self.slope = slope
        self.rise = rise
        self.y_off = y_offset
        self.steps = steps
        self.h0, self.h1 = self.top(0.0), self.top(length)

    def nosing(self, y):
        return self.slope * (y + self.y_off) + self.rise

    def top(self, y):
        return self.nosing(y) + self.band_h

    def band(self, y):
        return self.band_h

    def mid(self, y):
        return self.nosing(y) + 0.5 * self.band_h


def spine_points(rp, count=400):
    """Vertical-undulating dragon spine along the slab top (X~0). Returns (pts, frame, ts, disp, head_origin, F, U)."""
    dr = rp["dragon_rail"]
    st = rp["stair"]
    L = val(dr["base_length"])
    t_ = val(dr["thickness"])
    fr = RailFrame(L, t_, val(dr["band_above_steps"]),
                   val(st["platform_height"]) / val(st["run_total"]),
                   val(st["platform_height"]) / val(st["steps"]),
                   val(st["steps"]))
    dl = val(dr["dragon_length"])
    bends = val(dr["bends"])
    a0, a1 = val(dr["hump_amplitude_start"]), val(dr["hump_amplitude_end"])
    tf = val(dr["trough_factor"])
    sway = val(dr["lateral_sway"])

    hd = dr["head"]
    hl = val(hd["length"])
    pitch = math.radians(val(hd["pitch_up_deg"]))
    proj = val(hd["projection_beyond_foot"])
    hc = val(hd["center_height"])
    F = Vector((0.0, -math.cos(pitch), math.sin(pitch))).normalized()
    U = Vector((0.0, math.sin(pitch), math.cos(pitch))).normalized()
    # a=0 at nape, a=1 at nose tip -> nose tip sits at y = -proj
    y_head_back = -proj + hl * math.cos(pitch)
    head_origin = Vector((0.0, y_head_back, hc - 0.04))
    head_tip = head_origin + F * hl

    # Solve y_end so tip-to-tip distance along the stair axis equals dragon_length (5.2 m)
    d_ax = Vector((0.0, 1.0, fr.slope)).normalized()
    y_neck = 0.22
    c_base = fr.top(0.0) + 0.04
    # pts[-1] = (0, y_end, fr.slope*y_end + c_base) -> dot with d_ax = y_end*d_ax.y + (fr.slope*y_end + c_base)*d_ax.z
    denom = d_ax.y + fr.slope * d_ax.z
    y_end = (dl + head_tip.dot(d_ax) - c_base * d_ax.z) / denom

    pts, ts, disp = [], [], []
    for i in range(count + 1):
        s = i / count
        y = y_neck + (y_end - y_neck) * s
        amp = a0 + (a1 - a0) * s
        raw = math.sin(bends * math.pi * s)
        d_val = amp * raw if raw >= 0.0 else tf * amp * raw
        x = sway * math.sin(bends * math.pi * s)
        z = fr.top(y) + 0.04 + d_val
        pts.append(Vector((x, y, z)))
        ts.append(s)
        disp.append(d_val)
    return pts, fr, ts, disp, head_origin, F, U, head_tip, d_ax


def count_bends(disp):
    """Number of half-waves (khuc) of the vertical displacement = zero crossings + 1."""
    eps = 1e-4
    s = [x for x in disp if abs(x) > eps]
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


def dragon_round(rp):
    """Round-sculpted dragon perched atop the balustrade slab, visible from both sides."""
    dr = rp["dragon_rail"]
    pts, fr, ts, disp, origin, F, U, head_tip, d_ax = spine_points(rp, count=400)
    t_ = fr.t
    S = Soup()
    table = val(dr["body_radius_table"])
    flat = val(dr["body_flatten_out"])
    rib_pitch = val(dr["belly_ribs"]["pitch"])
    rib_depth = val(dr["belly_ribs"]["depth"])
    Xo = Vector((1.0, 0.0, 0.0))

    # cumulative arc length for parallel belly ribs
    arc = [0.0]
    for a, b in zip(pts, pts[1:]):
        arc.append(arc[-1] + (b - a).length)

    # With ref = -Xo, e2 = tg x (-X) points roughly UP (+Z), so sin(a) < 0 is the -Z belly
    def body_r(i, t, a):
        r = _interp(table, t)[0]
        belly = max(0.0, -math.sin(a))
        r *= 1.0 + belly * (rib_depth / max(r, 0.05)) * math.cos(math.tau * arc[i] / rib_pitch)
        return (r * flat, r)

    tube(S, pts, body_r, n=24, ref=-Xo)

    # --- Head (round sculpture projecting forward at foot, nearly horizontal)
    hd = dr["head"]
    hl = val(hd["length"])
    stations = val(hd["stations"])
    sx = 2.0

    def head_ring(a, sx_scale=1.0, sz_scale=1.0, z_shift=0.0, n=22):
        w, h, zoff = _interp(stations, a)
        c = origin + F * (a * hl) + U * (zoff + z_shift)
        ring = []
        for j in range(n):
            ang = j * math.tau / n
            cx, sy = math.cos(ang), math.sin(ang)
            px = math.copysign(abs(cx) ** (2 / sx), cx)
            py = math.copysign(abs(sy) ** (2 / sx), sy)
            ring.append(c + Xo * (px * w * sx_scale) + U * (py * h * sz_scale))
        return ring

    # Upper skull / snout
    rings = [head_ring(-0.10 + 1.10 * i / 24) for i in range(25)]
    loft(S, rings, True, True)

    # Lower jaw (clearly open at front ~0.085 m for the pearl, tapering smoothly into the cheeks)
    jaw = []
    for i in range(14):
        u = i / 13
        a = 0.20 + 0.75 * u
        w, h, zoff = _interp(stations, a)
        taper = max(0.08, math.sin(math.pi * min(1.0, u * 1.10)) ** 0.7)
        c = origin + F * (a * hl) + U * (zoff - h * 0.72 - 0.085 * u)
        ring = []
        for j in range(16):
            ang = j * math.tau / 16
            ring.append(c + Xo * (math.cos(ang) * w * 0.74 * taper) + U * (math.sin(ang) * h * 0.34 * taper))
        jaw.append(ring)
    loft(S, jaw, True, True)

    # Pearl held in front of open mouth (U-01, U-02)
    pr = val(hd["pearl_radius"])
    ellipsoid(S, origin + F * (hl * 0.88) + U * (-0.025), pr * 0.92, pr, pr * 0.95, n=16, m=12)

    # Upturned lion nose + nostril spirals (U-02)
    ellipsoid(S, origin + F * (hl * 0.91) + U * 0.135, 0.068, 0.080, 0.072, n=14, m=10, axes=(Xo, F, U))
    for sgn in (1, -1):
        nc = origin + F * (hl * 0.84) + U * 0.115 + Xo * (sgn * 0.068)
        nsp = spiral((nc.y, nc.z), 0.036, 1.25, (F.y, F.z), (U.y, U.z), nc.x, start_angle=0.5, n=20)
        tube(S, nsp, lambda i, t, a: (0.012, 0.014 * (1 - 0.5 * t) + 0.004), n=6, ref=Xo)

    # Large bulging eyes under thick brow ridges + 3 flame brow tufts (U-02)
    er = val(hd["eye_radius"])
    ew, eh, eoff = _interp(stations, 0.42)
    for sgn in (1, -1):
        ec = origin + F * (hl * 0.42) + U * (eoff + 0.04) + Xo * (sgn * ew * 0.84)
        ellipsoid(S, ec, er, er * 1.15, er, n=14, m=10, axes=(Xo, F, U))
        # Thick arched brow ridge
        brow = [ec + F * (-0.11 + 0.22 * k / 10) + U * (er * 1.15 + 0.045 * math.sin(math.pi * k / 10)) + Xo * (sgn * 0.012) for k in range(11)]
        tube(S, brow, lambda i, t, a: 0.036 * (0.55 + 0.55 * math.sin(math.pi * t)), n=10)
        # 3 flame-like brow plumes sweeping back over the temple
        for b in range(3):
            b0 = ec + F * (-0.04 - 0.03 * b) + U * (er * 1.35 + 0.015 * b) + Xo * (sgn * (0.01 + 0.01 * b))
            bpath = [b0 + (-F) * (0.22 * q / 8) + U * (0.04 * math.sin(math.pi * q / 8) + 0.03 * q / 8) + Xo * (sgn * 0.015 * q / 8) for q in range(9)]
            tube(S, bpath, lambda i, t, a: (0.010, 0.026 * (1 - t) ** 0.7 + 0.004), n=6, ref=Xo)

    # Upper & lower lip bars + 7 spiral curls per side per lip (U-02 signature detail)
    n_curls = val(hd["lip_curls_per_side"])
    for sgn in (1, -1):
        # Upper lip tube + flush carved spiral rosettes
        ulip = []
        for k in range(15):
            a = 0.16 + 0.78 * k / 14
            w, h, zoff = _interp(stations, a)
            ulip.append(origin + F * (a * hl) + U * (zoff - h * 0.42) + Xo * (sgn * w * 0.84))
        tube(S, ulip, lambda i, t, a: 0.025 * (0.7 + 0.3 * math.sin(math.pi * t)), n=8)
        for c in range(n_curls):
            a = 0.20 + 0.68 * c / max(1, n_curls - 1)
            w, h, zoff = _interp(stations, a)
            cp = origin + F * (a * hl) + U * (zoff - h * 0.48) + Xo * (sgn * w * 0.86)
            sp = spiral((cp.y, cp.z), 0.032, 1.45, (F.y, F.z), (U.y, U.z), cp.x, start_angle=c * 0.4, n=22)
            tube(S, sp, lambda i, t, a: (0.015, 0.014 * (1 - 0.45 * t) + 0.004), n=8, ref=Xo)

        # Lower lip tube + flush carved spiral rosettes
        llip = []
        for k in range(13):
            a = 0.32 + 0.60 * k / 12
            w, h, zoff = _interp(stations, a)
            u = (a - 0.20) / 0.75
            taper = max(0.08, math.sin(math.pi * min(1.0, u * 1.10)) ** 0.7)
            llip.append(origin + F * (a * hl) + U * (zoff - h * 0.72 - 0.085 * u - h * 0.08) + Xo * (sgn * w * 0.72 * taper))
        tube(S, llip, lambda i, t, a: 0.021 * (0.7 + 0.3 * math.sin(math.pi * t)), n=8)
        for c in range(n_curls):
            a = 0.34 + 0.54 * c / max(1, n_curls - 1)
            w, h, zoff = _interp(stations, a)
            u = (a - 0.20) / 0.75
            taper = max(0.08, math.sin(math.pi * min(1.0, u * 1.10)) ** 0.7)
            cp = origin + F * (a * hl) + U * (zoff - h * 0.72 - 0.085 * u - h * 0.11) + Xo * (sgn * w * 0.74 * taper)
            sp = spiral((cp.y, cp.z), 0.026, 1.35, (F.y, F.z), (U.y, U.z), cp.x, start_angle=math.pi + c * 0.3, n=20)
            tube(S, sp, lambda i, t, a: (0.013, 0.012 * (1 - 0.45 * t) + 0.004), n=8, ref=Xo)

        # Tusks & short teeth
        t0 = origin + F * (hl * 0.78) + U * (-0.015) + Xo * (sgn * 0.095)
        tube(S, [t0, t0 + F * 0.02 - U * 0.04, t0 + F * 0.03 - U * 0.085], lambda i, t, a: 0.024 * (1 - 0.82 * t) + 0.003, n=8)
        for k in range(3):
            ta_ = 0.56 + 0.07 * k
            tw, th, tz = _interp(stations, ta_)
            tb = origin + F * (hl * ta_) + U * (tz - th * 0.60) + Xo * (sgn * tw * 0.72)
            tube(S, [tb, tb - U * 0.035], lambda i, t, a: 0.012 * (1 - 0.7 * t), n=6)

        # Straight tapering horns sweeping horizontally backward (U-01)
        hlen = val(hd["horn_length"])
        hb = origin + F * (hl * 0.22) + U * 0.18 + Xo * (sgn * 0.14)
        hpath = [hb + (-F) * (hlen * k / 11) + U * (0.04 * (k / 11) + 0.02 * math.sin(math.pi * k / 11)) + Xo * (sgn * 0.04 * k / 11) for k in range(12)]
        tube(S, hpath, lambda i, t, a: 0.038 * (1 - 0.82 * t) + 0.006, n=10)

        # Ears swept back behind eyes
        eb = origin + F * (hl * 0.24) + U * 0.05 + Xo * (sgn * 0.20)
        epath = [eb + (-F) * (0.18 * k / 7) + Xo * (sgn * 0.03 * math.sin(math.pi * k / 7)) for k in range(8)]
        tube(S, epath, lambda i, t, a: (0.016, 0.042 * math.sin(math.pi * (0.15 + 0.75 * t)) + 0.005), n=8, ref=Xo)

        # Flowing cheek/chin beard tendrils tucked along the jaw/neck (no protruding side ball)
        b0 = origin + F * (hl * 0.24) + U * (-0.11) + Xo * (sgn * 0.12)
        bpath = [b0 + (-F) * (0.28 * k / 10) + U * (-0.03 * math.sin(math.pi * k / 10)) + Xo * (sgn * 0.01 * k / 10) for k in range(11)]
        endb = bpath[-1]
        bcurl = spiral((endb.y, endb.z), 0.032, 1.15, (F.y, F.z), (U.y, U.z), endb.x, start_angle=0.0, n=18)
        tube(S, bpath + bcurl, lambda i, t, a: 0.015 * (1 - 0.55 * t) + 0.004, n=6)

    # --- Carved stone chin coil support touching ground (U-03, C)
    if val(dr.get("chin_support", "stone_coil")) == "stone_coil":
        chin_p = origin + F * (hl * 0.52) + U * (-0.21)
        # Compact C-shaped cloud scroll descending from under chin to ground ring
        stem = []
        for k in range(16):
            u = k / 15
            stem.append(Vector((0.0, chin_p.y - 0.14 * math.sin(math.pi * u), chin_p.z * (1 - u) + 0.055 * u)))
        tube(S, stem, lambda i, t, a: 0.072 * (1.0 - 0.12 * math.sin(math.pi * t)), n=12)
        # Ground cloud coil resting on the paving at Z=0.05
        gx, gy, gz = 0.0, chin_p.y + 0.04, 0.05
        coil_pts = []
        for k in range(36):
            u = k / 35
            ang = 1.6 * math.tau * u
            rr = 0.24 * (1.0 - 0.72 * u)
            coil_pts.append(Vector((gx + rr * math.sin(ang), gy + rr * math.cos(ang), gz)))
        tube(S, coil_pts, lambda i, t, a: 0.055 * (1.0 - 0.35 * t), n=10)

    # --- Mane: 3 plumes x 6 flat grooved blades sweeping steeply up-back from nape (U-01)
    mp = dr["mane"]
    n_plumes = val(mp["plumes"])
    n_blades = val(mp["blades_per_plume"])
    mlen = val(mp["length"])
    x_layers = (0.0, -0.048, 0.048)
    for p_idx in range(n_plumes):
        s_base = 0.002 + 0.036 * p_idx
        i0 = min(len(pts) - 1, int(s_base * (len(pts) - 1)))
        p0 = pts[i0]
        r_body = _interp(table, s_base)[0]
        for xl in x_layers:
            for b in range(n_blades):
                u_b = (b - (n_blades - 1) / 2) / max(1, (n_blades - 1) / 2)
                bpath = []
                for q in range(14):
                    t = q / 13
                    dy = mlen * t * (0.62 + 0.14 * abs(u_b)) + 0.04 * u_b * (1 - t)
                    dz = r_body * 0.80 + mlen * (0.72 * t - 0.18 * t * t) + 0.04 * math.sin(t * math.pi * 1.6 + p_idx) + 0.025 * u_b
                    dx = xl + 0.018 * math.sin(t * math.pi + p_idx) * (1 if xl >= 0 else -1)
                    bpath.append(Vector((p0.x + dx, p0.y + dy, p0.z + dz)))
                # per-blade tilt (~±7°) so stacked blades are not coplanar
                tube(S, bpath, lambda i, t, a: (0.014, 0.044 * (1 - t * 0.82) + 0.005), n=8, ref=Vector((1.0, 0.0, 0.12 * u_b)).normalized())

    # --- Dorsal plumes at each crest (hump peaks: s = 1/14, 5/14, 9/14, 13/14) + regular small fins
    bends = val(dr["bends"])
    n_dorsal_blades = val(dr["dorsal_plume_blades"])
    for c_k in range(0, bends, 2):
        s_peak = (2 * c_k + 1) / (2 * bends)
        if c_k == 0:
            s_peak = 0.085  # merge smoothly behind nape mane on first high hump
        i0 = min(len(pts) - 1, int(s_peak * (len(pts) - 1)))
        p0 = pts[i0]
        r_body = _interp(table, s_peak)[0]
        scale_h = 1.0 - 0.45 * s_peak
        for b in range(n_dorsal_blades):
            u_b = (b - (n_dorsal_blades - 1) / 2)
            bpath = []
            for q in range(10):
                t = q / 9
                dy = 0.07 * u_b + 0.32 * scale_h * t
                dz = r_body * 0.85 + 0.24 * scale_h * t + 0.025 * math.sin(t * math.pi)
                bpath.append(Vector((p0.x, p0.y + dy, p0.z + dz)))
            tube(S, bpath, lambda i, t, a: (0.012, 0.040 * scale_h * (1 - t * 0.85) + 0.004), n=8, ref=Xo)

    fn = val(dr["dorsal_fin"]["count"])
    fh = val(dr["dorsal_fin"]["height"])
    for k in range(fn):
        s = 0.05 + 0.92 * k / max(1, fn - 1)
        i0 = min(len(pts) - 1, int(s * (len(pts) - 1)))
        p = pts[i0]
        r_body = _interp(table, s)[0]
        h = fh * (1.0 - 0.55 * s)
        fpath = [p + Vector((0.0, h * 0.9 * u * u, r_body * 0.85 + h * u)) for u in [q / 5 for q in range(6)]]
        tube(S, fpath, lambda i, t, a: (0.010, 0.026 * (1 - t * 0.85) + 0.003), n=6, ref=Xo)

    # --- 4 legs placed symmetrically on +-X (front pair + rear pair), 5 claws gripping slab/clouds
    legs_t = val(dr["legs"]["anchors_t"])
    claws = val(dr["legs"]["claws_per_foot"])
    for pair_idx, ta in enumerate((legs_t[0], legs_t[2])):
        i0 = min(len(pts) - 1, int(ta * (len(pts) - 1)))
        p = pts[i0]
        r_body = _interp(table, ta)[0]
        for sgn in (1, -1):
            hip = Vector((p.x + sgn * r_body * 0.45, p.y, p.z - r_body * 0.15))
            if pair_idx == 0:
                # Front leg emerges from first trough, bends forward to grip the slab/cloud
                knee = Vector((sgn * (t_ / 2 + 0.05), p.y - 0.16, p.z - 0.02))
                foot = Vector((sgn * (t_ / 2 + 0.02), p.y - 0.34, fr.nosing(p.y - 0.34) + 0.14))
            else:
                knee = Vector((sgn * (t_ / 2 + 0.04), p.y + 0.08, p.z - r_body * 0.65))
                foot = Vector((sgn * (t_ / 2 + 0.02), p.y + 0.24, fr.nosing(p.y + 0.24) + 0.16))
            leg_pts = [(1 - u) ** 2 * hip + 2 * (1 - u) * u * knee + u ** 2 * foot for u in [q / 10 for q in range(11)]]
            tube(S, leg_pts, lambda i, t, a: (0.080 * (1 - 0.45 * t), 0.110 * (1 - 0.48 * t)), n=12, ref=Xo, caps=(True, True))
            ellipsoid(S, foot, 0.040, 0.052, 0.042, n=10, m=7)
            fdir = Vector((0.0, -1.0 if pair_idx == 0 else 1.0, -0.35)).normalized()
            for c in range(claws):
                off = (c - (claws - 1) / 2) * 0.020
                f0 = foot + Vector((0.0, off * 0.5, off)) + fdir * 0.02
                claw = [f0 + fdir * (0.075 * k / 4) + Vector((-sgn * 0.02 * (k / 4), 0.0, -0.02 * (k / 4) ** 2)) for k in range(5)]
                tube(S, claw, lambda i, t, a: 0.013 * (1 - 0.85 * t) + 0.002, n=6)

    # --- Clouds & Waves carved on BOTH +-t/2 slab faces (U-01, U-03)
    nl = val(dr["clouds"]["lobes_per_cloud"])
    nw = val(dr["waves"]["count"])
    for sgn in (1, -1):
        fx = sgn * (t_ / 2 + 0.006)
        # 3-lobe cloud clusters under each hump
        for c_k in range(0, bends, 2):
            s_peak = (2 * c_k + 1) / (2 * bends)
            i0 = min(len(pts) - 1, int(s_peak * (len(pts) - 1)))
            py = pts[i0].y
            base_z = fr.nosing(py) + 0.16
            for k in range(nl):
                ang = math.radians(30 + 45 * k)
                cy = py + (k - 1) * 0.13
                cz = base_z + 0.11 * (1 - abs(k - 1) * 0.5)
                sp = spiral((cy, cz), 0.085 - 0.012 * k, 1.35, (1, 0), (0, 1), fx, start_angle=ang, n=24)
                tube(S, sp, lambda i, t, a: (0.016, 0.022 * (1 - 0.55 * t) + 0.004), n=6, ref=Xo)
        # Continuous wave band + spirals along stair nosing on both sides
        wave_pts = []
        y0w, y1w = 0.25, fr.L - 0.25
        for q in range(160):
            u = q / 159
            y = y0w + (y1w - y0w) * u
            wave_pts.append(Vector((fx, y, fr.nosing(y) + 0.09 + 0.045 * math.sin(u * math.tau * nw))))
        tube(S, wave_pts, lambda i, t, a: (0.014, 0.026), n=8, ref=Xo)
        for k in range(nw):
            y = y0w + (y1w - y0w) * (k + 0.3) / nw
            z = fr.nosing(y) + 0.15
            sp = spiral((y, z + 0.04), 0.070, 1.25, (1, 0), (0, 1), fx, start_angle=-math.pi / 2, n=24)
            tube(S, sp, lambda i, t, a: (0.014, 0.020 * (1 - 0.55 * t) + 0.004), n=6, ref=Xo)

    info = {
        "bends": count_bends(disp),
        "frame": fr,
        "head_tip": head_tip,
        "tail_tip": pts[-1],
        "axis": d_ax,
        "dragon_length_measured": abs((pts[-1] - head_tip).dot(d_ax)),
    }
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
    Xo = Vector((1, 0, 0))
    for p in range(val(lv["panels"])):
        y0 = 0.25 + p * (L - 0.5) / 2
        y1 = y0 + (L - 0.5) / 2 - 0.12
        for z_fn in (lambda yy: fr.nosing(yy) + 0.05, lambda yy: fr.top(yy) - 0.05):
            tube(S, [Vector((fx + 0.006, y0 + (y1 - y0) * k / 12, z_fn(y0 + (y1 - y0) * k / 12))) for k in range(13)], (0.014, 0.020), n=6, ref=Xo)
        for yy in (y0, y1):
            tube(S, [Vector((fx + 0.006, yy, fr.nosing(yy) + 0.05)), Vector((fx + 0.006, yy, fr.top(yy) - 0.05))], (0.014, 0.020), n=6, ref=Xo)
        path = []
        for q in range(120):
            u = q / 119
            y = y0 + 0.08 + (y1 - y0 - 0.16) * u
            band = fr.band(y) - 0.14
            z = fr.nosing(y) + 0.07 + band * (0.52 + 0.30 * math.sin(u * math.tau * 1.5 + p))
            path.append(Vector((fx + 0.012, y, z)))
        tube(S, path, lambda i, t, a: (0.018, 0.044 * (0.35 + 0.65 * math.sin(math.pi * t)) + 0.005), n=8, ref=Xo)
        vine = []
        for q in range(100):
            u = q / 99
            y = y0 + 0.10 + (y1 - y0 - 0.20) * u
            band = fr.band(y) - 0.14
            z = fr.nosing(y) + 0.07 + band * (0.48 - 0.28 * math.sin(u * math.tau * 1.5 + p))
            vine.append(Vector((fx + 0.008, y, z)))
        tube(S, vine, lambda i, t, a: (0.010, 0.016), n=6, ref=Xo)
        for c in range(val(lv["cloud_lobes_large"])):
            q = int(120 * (0.18 + 0.28 * c))
            py, pz = path[q].y, path[q].z
            for k in range(3):
                sp = spiral((py + (k - 1) * 0.06, pz + 0.05 + 0.03 * (1 - abs(k - 1))), 0.06 - 0.01 * k, 1.3, (1, 0), (0, 1), fx + 0.015, start_angle=c + k, n=20)
                tube(S, sp, lambda i, t, a: (0.011, 0.016 * (1 - 0.6 * t) + 0.003), n=6, ref=Xo)
        q = int(120 * 0.86)
        sp = spiral((path[q].y, path[q].z + 0.05), 0.042, 1.2, (1, 0), (0, 1), fx + 0.015, n=18)
        tube(S, sp, lambda i, t, a: (0.010, 0.013 * (1 - 0.6 * t) + 0.003), n=6, ref=Xo)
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
    S, info = dragon_round(rp)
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
    S2, fr_l = long_van_relief(rp)
    relief2 = _soup_to_object(S2, "LongVanRail_relief", trim, smooth=True)
    sl2 = _bm_to_object(slab(fr_l, fr_l.t), "LongVanRail_slab", stone)
    for ob in (relief2, sl2):
        unwrap(ob)
        collection.objects.link(ob)
    stats["long_van_tris"] = sum(len(p.vertices) - 2 for ob in (relief2, sl2) for p in ob.data.polygons)
    stats["objects"] = [o.name for o in collection.objects]
    return stats
