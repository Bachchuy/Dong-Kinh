"""Read-only scene diagnostics for ROADMAP R4 (cameras, coplanar/near-coplanar, roof Nyquist, crops).

Usage:
  blender -b <blend> --python blender/diagnostics.py -- <payload.json>
Does NOT modify or save the .blend file; writes report.json (and optional crop PNGs) to out_dir.
"""
import bisect
import collections
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import diag_math as dm


def _scene_world_bounds(scene):
    """Return (min_xyz, max_xyz) across evaluated/world objects and collection instances."""
    mins = [float("inf")] * 3
    maxs = [float("-inf")] * 3
    for ob in scene.objects:
        if ob.type == "MESH":
            for c in ob.bound_box:
                w = ob.matrix_world @ Vector(c)
                for k in range(3):
                    mins[k] = min(mins[k], w[k])
                    maxs[k] = max(maxs[k], w[k])
        elif ob.instance_type == "COLLECTION" and ob.instance_collection:
            for sub in ob.instance_collection.all_objects:
                if sub.type == "MESH":
                    M = ob.matrix_world @ sub.matrix_world
                    for c in sub.bound_box:
                        w = M @ Vector(c)
                        for k in range(3):
                            mins[k] = min(mins[k], w[k])
                            maxs[k] = max(maxs[k], w[k])
    if mins[0] == float("inf"):
        return Vector((0, 0, 0)), Vector((0, 0, 0))
    return Vector(mins), Vector(maxs)


def diagnose_cameras(scene):
    bmin, bmax = _scene_world_bounds(scene)
    corners = [
        Vector((x, y, z))
        for x in (bmin.x, bmax.x)
        for y in (bmin.y, bmax.y)
        for z in (bmin.z, bmax.z)
    ]
    kt = Vector((0.0, 12.0, 5.0))
    out = {}
    for ob in scene.objects:
        if ob.type != "CAMERA":
            continue
        cam = ob.data
        loc = ob.location
        d_orig = loc.length
        d_far = max((loc - c).length for c in corners)
        d_kt = (loc - kt).length
        out[ob.name] = {
            "location": [round(v, 3) for v in loc],
            "lens_mm": round(cam.lens, 3),
            "sensor_width_mm": round(cam.sensor_width, 3),
            "clip_start_m": round(cam.clip_start, 6),
            "clip_end_m": round(cam.clip_end, 3),
            "clip_ratio": round(cam.clip_end / max(cam.clip_start, 1e-9), 2),
            "dist_to_origin_m": round(d_orig, 3),
            "dist_to_kinh_thien_m": round(d_kt, 3),
            "dist_to_furthest_bound_m": round(d_far, 3),
            "depth_resolution_at_kinh_thien_m": dm.depth_resolution(d_kt, cam.clip_start),
            "depth_resolution_at_furthest_m": dm.depth_resolution(d_far, cam.clip_start),
        }
    return out


def _collect_group_faces(objs, use_world=True):
    """Extract lightweight face records from a list of mesh objects."""
    recs = []
    for obj_idx, ob in enumerate(objs):
        me = ob.data
        if not me.polygons:
            continue
        M = ob.matrix_world if use_world else None
        verts = [tuple(M @ v.co) if M is not None else tuple(v.co) for v in me.vertices]
        mats = [m.name if m else "none" for m in me.materials]
        for p in me.polygons:
            if p.area < 1e-10:
                continue
            v_idx = tuple(p.vertices)
            if M is not None:
                c = tuple(M @ p.center)
                n_raw = dm._norm(tuple((M.to_3x3().inverted().transposed() @ p.normal)))
            else:
                c = tuple(p.center)
                n_raw = dm._norm(tuple(p.normal))
            n_canon, d, _ = dm.canonical_plane(n_raw, c)
            pts3 = [verts[i] for i in v_idx]
            xs = [q[0] for q in pts3]
            ys = [q[1] for q in pts3]
            zs = [q[2] for q in pts3]
            mat_name = mats[p.material_index] if p.material_index < len(mats) and mats else "none"
            recs.append({
                "obj": obj_idx,
                "vset": frozenset(v_idx),
                "mat": mat_name,
                "n_raw": n_raw,
                "n": n_canon,
                "d": d,
                "c": c,
                "pts3": pts3,
                "bb3": (min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)),
            })
    return recs


def _scan_group(name, recs, near_limit=0.03, coplanar_limit=0.002, n_dot_min=0.9995, n_step=0.02):
    """Find same_facing, opposite_facing, and near_coplanar overlapping face pairs."""
    buckets = collections.defaultdict(list)
    for idx, r in enumerate(recs):
        nx, ny, nz = r["n"]
        nkey = (round(nx / n_step), round(ny / n_step), round(nz / n_step))
        buckets[nkey].append(idx)

    same_cnt = 0
    opp_cnt = 0
    near_cnt = 0
    area_same = 0.0
    area_opp = 0.0
    area_near = 0.0
    mat_pairs = collections.Counter()
    examples = []
    examples_by_pair = {}
    min_near_dd = None

    # Pre-sort each normal bucket by d so we only scan |d1 - d2| < near_limit
    sorted_buckets = {}
    bucket_ds = {}
    for nkey, idxs in buckets.items():
        idxs.sort(key=lambda i: recs[i]["d"])
        sorted_buckets[nkey] = idxs
        bucket_ds[nkey] = [recs[i]["d"] for i in idxs]

    checked_bucket_pairs = set()
    for nkey, idxs1 in sorted_buckets.items():
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    nkey2 = (nkey[0] + dx, nkey[1] + dy, nkey[2] + dz)
                    if nkey2 not in sorted_buckets:
                        continue
                    pair_key = (nkey, nkey2) if nkey <= nkey2 else (nkey2, nkey)
                    if pair_key in checked_bucket_pairs:
                        continue
                    checked_bucket_pairs.add(pair_key)

                    idxs2 = sorted_buckets[nkey2]
                    ds2 = bucket_ds[nkey2]
                    same_bucket = (nkey == nkey2)

                    for pos1, i1 in enumerate(idxs1):
                        r1 = recs[i1]
                        d1 = r1["d"]
                        bb1 = r1["bb3"]
                        start = pos1 + 1 if same_bucket else bisect.bisect_left(ds2, d1 - near_limit)
                        end = bisect.bisect_right(ds2, d1 + near_limit)
                        for pos2 in range(start, end):
                            i2 = idxs2[pos2]
                            if same_bucket and i2 <= i1:
                                continue
                            r2 = recs[i2]
                            dd = abs(r2["d"] - d1)
                            if dd >= near_limit:
                                continue
                            # 3D AABB reject (inflated by near_limit)
                            bb2 = r2["bb3"]
                            if (bb1[3] + near_limit < bb2[0] or bb2[3] + near_limit < bb1[0] or
                                bb1[4] + near_limit < bb2[1] or bb2[4] + near_limit < bb1[1] or
                                bb1[5] + near_limit < bb2[2] or bb2[5] + near_limit < bb1[2]):
                                continue
                            if r1["obj"] == r2["obj"] and not r1["vset"].isdisjoint(r2["vset"]):
                                continue
                            dot_canon = dm._dot(r1["n"], r2["n"])
                            if dot_canon <= n_dot_min:
                                continue

                            # Project onto shared 2D plane basis and test center-in-polygon
                            u, v = dm.plane_basis(r1["n"])
                            poly1 = [(dm._dot(p, u), dm._dot(p, v)) for p in r1["pts3"]]
                            poly2 = [(dm._dot(p, u), dm._dot(p, v)) for p in r2["pts3"]]
                            c1_2d = (dm._dot(r1["c"], u), dm._dot(r1["c"], v))
                            c2_2d = (dm._dot(r2["c"], u), dm._dot(r2["c"], v))
                            if not (dm.point_in_polygon_2d(c1_2d, poly2) or dm.point_in_polygon_2d(c2_2d, poly1)):
                                continue

                            a1 = (min(p[0] for p in poly1), min(p[1] for p in poly1),
                                  max(p[0] for p in poly1), max(p[1] for p in poly1))
                            a2 = (min(p[0] for p in poly2), min(p[1] for p in poly2),
                                  max(p[0] for p in poly2), max(p[1] for p in poly2))
                            ov_area = dm.aabb2d_overlap_area(a1, a2)
                            raw_dot = dm._dot(r1["n_raw"], r2["n_raw"])
                            mpair = " | ".join(sorted((r1["mat"], r2["mat"])))

                            if dd < coplanar_limit:
                                if raw_dot > 0.0:
                                    same_cnt += 1
                                    area_same += ov_area
                                    kind = "same_facing"
                                else:
                                    opp_cnt += 1
                                    area_opp += ov_area
                                    kind = "opposite_facing"
                                full_key = f"{kind}:{mpair}"
                                mat_pairs[full_key] += 1
                                if full_key not in examples_by_pair and len(examples_by_pair) < 30:
                                    examples_by_pair[full_key] = {
                                        "kind": kind,
                                        "center": [round(x, 3) for x in r1["c"]],
                                        "delta_d_m": round(dd, 6),
                                    }
                                if kind == "same_facing" and len(examples) < 20:
                                    examples.append({
                                        "kind": kind,
                                        "center": [round(x, 3) for x in r1["c"]],
                                        "delta_d_m": round(dd, 6),
                                        "materials": [r1["mat"], r2["mat"]],
                                    })
                            else:
                                if raw_dot > 0.0:
                                    near_cnt += 1
                                    area_near += ov_area
                                    full_key = f"near_coplanar:{mpair}"
                                    mat_pairs[full_key] += 1
                                    if full_key not in examples_by_pair and len(examples_by_pair) < 30:
                                        examples_by_pair[full_key] = {
                                            "kind": "near_coplanar",
                                            "center": [round(x, 3) for x in r1["c"]],
                                            "delta_d_m": round(dd, 6),
                                        }
                                    if min_near_dd is None or dd < min_near_dd:
                                        min_near_dd = dd
                                    if len(examples) < 20:
                                        examples.append({
                                            "kind": "near_coplanar",
                                            "center": [round(x, 3) for x in r1["c"]],
                                            "delta_d_m": round(dd, 6),
                                            "materials": [r1["mat"], r2["mat"]],
                                        })

    return {
        "faces": len(recs),
        "same_facing_count": same_cnt,
        "opposite_facing_count": opp_cnt,
        "near_coplanar_count": near_cnt,
        "min_near_coplanar_delta_d_m": round(min_near_dd, 6) if min_near_dd is not None else None,
        "overlap_area_aabb_upper_bound": {
            "same_facing_m2": round(area_same, 3),
            "opposite_facing_m2": round(area_opp, 3),
            "near_coplanar_m2": round(area_near, 3),
            "note": "Can tren theo tong dien tich giao AABB 2D (co the tinh trung neu nhieu cap chong len nhau)",
        },
        "material_pairs": dict(mat_pairs.most_common(15)),
        "examples_by_pair": examples_by_pair,
        "examples": examples,
    }


def diagnose_coplanar(scene):
    t0 = time.time()
    proto_objs = set()
    groups = []
    for col in bpy.data.collections:
        if col.name.startswith("Prototype_"):
            meshes = [o for o in col.all_objects if o.type == "MESH"]
            proto_objs.update(meshes)
            groups.append((col.name, meshes, False))

    world_meshes = [o for o in scene.objects if o.type == "MESH" and o not in proto_objs]
    groups.append(("world", world_meshes, True))

    results = {}
    totals = {"same_facing": 0, "opposite_facing": 0, "near_coplanar": 0}
    min_near_global = None
    for gname, objs, use_world in groups:
        gt0 = time.time()
        recs = _collect_group_faces(objs, use_world=use_world)
        res = _scan_group(gname, recs)
        res["elapsed_s"] = round(time.time() - gt0, 3)
        del recs
        totals["same_facing"] += res["same_facing_count"]
        totals["opposite_facing"] += res["opposite_facing_count"]
        totals["near_coplanar"] += res["near_coplanar_count"]
        if res["min_near_coplanar_delta_d_m"] is not None:
            if min_near_global is None or res["min_near_coplanar_delta_d_m"] < min_near_global:
                min_near_global = res["min_near_coplanar_delta_d_m"]
        if (
            res["same_facing_count"]
            or res["opposite_facing_count"]
            or res["near_coplanar_count"]
            or gname in ("world", "Prototype_kinh_thien", "Prototype_doan_mon")
        ):
            results[gname] = res

    return {
        "totals": totals,
        "min_near_coplanar_delta_d_m": min_near_global,
        "groups_scanned": len(groups),
        "elapsed_s": round(time.time() - t0, 3),
        "groups": results,
    }


def diagnose_roof_frequency(scene):
    blend_dir = Path(bpy.data.filepath).parent
    plan_path = blend_dir / "master_plan.json"
    if not plan_path.is_file():
        plan_path = Path(__file__).resolve().parent.parent / "data" / "master_plan.json"
    plan = json.loads(plan_path.read_text(encoding="utf8"))

    out = {}
    for cam_name in ("overview", "imperial_axis", "ground_view"):
        ob = scene.objects.get(cam_name)
        if ob is None or ob.type != "CAMERA":
            continue
        cam = ob.data
        u1600, u1920 = [], []
        vals_1600, vals_1920 = [], []
        for b in plan["buildings"]:
            spacing = 0.38 if b["id"] == "kinh_thien" else 0.55
            target = Vector((b["xy"][0], b["xy"][1], b["base"] + b["height"]))
            dist = (ob.location - target).length
            p16 = dm.pixel_spacing(spacing, dist, cam.lens, cam.sensor_width, 1600)
            p19 = dm.pixel_spacing(spacing, dist, cam.lens, cam.sensor_width, 1920)
            vals_1600.append((p16, b["id"]))
            vals_1920.append((p19, b["id"]))
            if p16 < 2.0:
                u1600.append(b["id"])
            if p19 < 2.0:
                u1920.append(b["id"])
        vals_1600.sort()
        vals_1920.sort()
        out[cam_name] = {
            "total_buildings": len(plan["buildings"]),
            "under_2px_1600x900_count": len(u1600),
            "under_2px_1600x900_ids": u1600,
            "under_2px_1920x1080_count": len(u1920),
            "under_2px_1920x1080_ids": u1920,
            "min_px_1600": round(vals_1600[0][0], 3) if vals_1600 else None,
            "min_px_1600_id": vals_1600[0][1] if vals_1600 else None,
            "max_px_1600": round(vals_1600[-1][0], 3) if vals_1600 else None,
            "min_px_1920": round(vals_1920[0][0], 3) if vals_1920 else None,
            "kinh_thien_px_1600": round(next(p for p, bid in vals_1600 if bid == "kinh_thien"), 3),
            "kinh_thien_px_1920": round(next(p for p, bid in vals_1920 if bid == "kinh_thien"), 3),
        }
    return out


def diagnose_crops(scene, out_dir, res_list):
    cam_ob = scene.objects.get("overview")
    if cam_ob is None:
        return {"error": "overview camera missing"}
    scene.camera = cam_ob
    corners = [
        Vector((x, y, z))
        for x in (-30.0, 30.0)
        for y in (12.0 - 18.0, 12.0 + 18.0)
        for z in (0.0, 25.0)
    ]
    uvs = [world_to_camera_view(scene, cam_ob, c) for c in corners]
    min_u = max(0.0, min(p.x for p in uvs))
    max_u = min(1.0, max(p.x for p in uvs))
    min_v = max(0.0, min(p.y for p in uvs))
    max_v = min(1.0, max(p.y for p in uvs))
    pad_u = 0.10 * (max_u - min_u)
    pad_v = 0.10 * (max_v - min_v)
    min_u = max(0.0, min_u - pad_u)
    max_u = min(1.0, max_u + pad_u)
    min_v = max(0.0, min_v - pad_v)
    max_v = min(1.0, max_v + pad_v)

    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = min_u
    scene.render.border_max_x = max_u
    scene.render.border_min_y = min_v
    scene.render.border_max_y = max_v
    scene.render.image_settings.file_format = "PNG"

    runs = []
    for w, h in res_list:
        for taa in (1, 64):
            fname = f"crop_{w}_{taa}.png"
            fpath = out_dir / fname
            entry = {"file": fname, "width": w, "height": h, "taa_samples": taa}
            try:
                t0 = time.time()
                scene.render.resolution_x = w
                scene.render.resolution_y = h
                scene.render.resolution_percentage = 100
                scene.eevee.taa_render_samples = taa
                scene.render.filepath = str(fpath)
                bpy.ops.render.render(write_still=True)

                img = bpy.data.images.load(str(fpath))
                iw, ih = img.size[0], img.size[1]
                arr = np.array(img.pixels[:], dtype=np.float32).reshape(ih, iw, 4)
                bpy.data.images.remove(img)
                lum = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
                lap = lum[:-2, 1:-1] + lum[2:, 1:-1] + lum[1:-1, :-2] + lum[1:-1, 2:] - 4.0 * lum[1:-1, 1:-1]
                entry["crop_size"] = [iw, ih]
                entry["hf_energy"] = round(float(np.mean(np.abs(lap))), 6)
                entry["elapsed_s"] = round(time.time() - t0, 3)
            except Exception as exc:
                entry["error"] = str(exc)
            runs.append(entry)

    return {
        "border": [round(min_u, 4), round(min_v, 4), round(max_u, 4), round(max_v, 4)],
        "runs": runs,
    }


def main():
    pj = Path(sys.argv[sys.argv.index("--") + 1])
    payload = json.loads(pj.read_text(encoding="utf8"))
    out_dir = Path(payload["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    report = {
        "blend_file": bpy.data.filepath,
        "blender_version": list(bpy.app.version),
        "render_engine": scene.render.engine,
        "cameras": diagnose_cameras(scene),
        "coplanar": diagnose_coplanar(scene),
        "roof_frequency": diagnose_roof_frequency(scene),
        "degenerate_faces": sum(f.area < 1e-10 for m in bpy.data.meshes for f in m.polygons),
    }
    if payload.get("crop_render", True):
        res_list = payload.get("res_list", [[1280, 720], [1920, 1080]])
        report["crops"] = diagnose_crops(scene, out_dir, res_list)

    report_path = out_dir / "report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf8")
    print(f"DIAGNOSTICS DONE {report_path}")


if __name__ == "__main__":
    main()
