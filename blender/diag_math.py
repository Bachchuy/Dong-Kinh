"""Pure-stdlib math helpers for R4 scene diagnostics (no bpy dependency)."""
import math


def pixel_spacing(spacing_m, distance_m, lens_mm, sensor_mm, res_x):
    """Projected screen spacing (pixels) between repeating features of size `spacing_m`."""
    if distance_m <= 1e-9 or sensor_mm <= 1e-9:
        return float("inf")
    return spacing_m * (lens_mm / sensor_mm * res_x) / distance_m


def depth_resolution(distance_m, near_m, bits=24):
    """Approximate depth-buffer quantum (metres) at `distance_m` for a standard perspective Z-buffer.

    This is an estimate for a standard non-linear perspective depth buffer; actual precision
    depends on the GPU's depth format (e.g., 24-bit integer vs 32-bit float / reverse-Z).
    """
    if near_m <= 1e-9:
        return float("inf")
    return (distance_m * distance_m) / (near_m * (1 << bits))


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _norm(v):
    l = math.sqrt(_dot(v, v))
    if l <= 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / l, v[1] / l, v[2] / l)


def canonical_plane(n, c):
    """Normalize `n` and flip sign so its first non-zero component is positive.

    Returns (n_canon, d, flipped) where d = dot(n_canon, c).
    """
    nn = _norm(n)
    flipped = False
    for comp in nn:
        if abs(comp) > 1e-8:
            if comp < 0.0:
                nn = (-nn[0], -nn[1], -nn[2])
                flipped = True
            break
    d = _dot(nn, c)
    return nn, d, flipped


def plane_bucket_key(n, d, n_step=0.02, d_step=0.002):
    """Quantized hash key for spatial/angular plane bucketing."""
    return (
        round(n[0] / n_step),
        round(n[1] / n_step),
        round(n[2] / n_step),
        round(d / d_step),
    )


def plane_basis(n):
    """Return two orthonormal tangent vectors (u, v) perpendicular to unit normal `n`."""
    nn = _norm(n)
    axes = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    axis = min(axes, key=lambda a: abs(_dot(nn, a)))
    u = _norm(_cross(nn, axis))
    v = _norm(_cross(nn, u))
    return u, v


def point_in_polygon_2d(pt, poly):
    """2D ray-casting point-in-polygon test. `poly` is a sequence of (x, y) pairs."""
    x, y = pt
    inside = False
    m = len(poly)
    if m < 3:
        return False
    j = m - 1
    for i in range(m):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def aabb2d_overlap_area(a, b):
    """Overlap area of two 2D AABBs (min_x, min_y, max_x, max_y)."""
    ox = min(a[2], b[2]) - max(a[0], b[0])
    oy = min(a[3], b[3]) - max(a[1], b[1])
    if ox <= 0.0 or oy <= 0.0:
        return 0.0
    return ox * oy
