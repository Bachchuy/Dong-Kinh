# Architectural Realism Pass

Implemented in blender/imperial_architecture.py and blender/thang_long_scene.py. Retains existing 75-building master plan; adds curved dragon stair rails (interpretive), roof soffits and rafters, ridge ornaments, revised palette and lighting, foliage clusters, 90 courtier instances, 12 silk flags, bronze vessels, viewport studio/material settings and depth separation for selected paving surfaces. Parallel-transport tube frames fix 6 degenerate flag-edge faces found in first verification.

Final execution: `python -m isoforge.imperial_scene --width 1600 --height 900` exit 0; 75 buildings, 4 galleries, 8 gates, 33 shared prototypes, 298 instances, 508060 source mesh faces; 3 renders. Blender reopened successfully; 79 building/gallery roof bounds have no pairwise overlaps; 58 sampled corner/vault ray checks passed; 90 courtier instances; zero degenerate mesh faces. Visual inspection of previews before final tube-frame correction: brighter and clearer palette after exposure rebalancing; detailed facade and ritual groups visible. Final render regenerated after correction. No whole-scene triangle intersection certification or interactive viewport visual verification; dragons/costumes are stylized and not historical scans; landscape and exterior remain simplified. 4K not attempted owing to available memory. Canonical directory unchanged; no prior game props edited.

## Ghi chú bổ sung (2026-12-05)
Phần trên là bản ghi gốc, giữ nguyên làm tài liệu lưu trữ (không sửa nội dung lịch sử; checksum trong docs/MIGRATION.json ghi tại thời điểm chuyển dự án).

- Lệnh python -m isoforge.imperial_scene là lệnh của dự án gốc IsoForge. Dự án này chạy độc lập bằng python build.py (xem README.md); kết quả tương đương nhau cho 3 render 1600x900.
- Phân biệt các chỉ số geometry (đo 2026-12-05 bằng Blender 5.3 trên file canonical, tính theo tris):
  - Source faces (baseline cũ): 508.060 faces (quad/ngon), tương đương 1.060.496 tris trong dữ liệu mesh nguồn.
  - Trong đó prototype chia sẻ: 821.736 tris (33 prototype); mesh không instance (nền, tường, ao, cờ...): 238.760 tris.
  - Hiệu dụng khi tính 298 instance: 2.267.246 tris cho instance + 238.760 tris mesh nền = ~2,51 triệu tris.
  - Prototype Kính Thiên một mình: 290.096 tris (136.486 faces), chỉ 1 instance.
  - Vật liệu *_rib (sống ngói) chiếm khoảng 195 nghìn faces nguồn (gold_rib 110.672; green_rib 56.136; terra_rib 27.792).
- Mesh chưa có UV (0/220); vật liệu procedural theo tọa độ Object, không có ảnh. Cần UV trước khi bake (R3).
- Kiểm tra AABB chỉ hợp lệ với rotation 0/90 (plan hiện có 57 công trình 0 độ, 22 công trình 90 độ) và dùng hệ số 1,07/1,10 xấp xỉ mái, không phải hình học mái thật.
- Phân loại chứng cứ theo công trình: 72 loại C, 3 loại B, 0 loại A (công trình) / 7 C + 1 B (cổng) / 2 B + 2 C (hành lang). Registry nguồn: docs/evidence_registry.json.

## R4-B (2026-12-05)
- Bản sao lưu baseline trước R4-B nằm tại: `work/baseline_backup_20261205/` (6 tệp canonical).
- Thay đổi: giảm chồng phẳng nhìn thấy được ở nẹp bậc Kính Thiên, đấu củng, cửa Kính Thiên và vành vòm `GateBuilder`; đặt `clip_start` riêng cho `overview` (`5,0 m`) và `imperial_axis` (`1,0 m`); tăng `taa_render_samples` lên `64`.
- Kết quả build mới (`python build.py --width 1600 --height 900`, `26,1 s`, exit 0): `75` buildings, `4` corridors, `8` gates, `33` unique_prototypes, `298` instances, `508.060` source mesh_faces, `3` renders (`overview`, `imperial_axis`, `ground_view`).
- Kiểm định (`python build.py --verify-only`): đạt (`79` building/gallery footprints không chồng chéo, `58` ray checks góc tường và 5 vòm Đoan Môn đạt, `90` courtier instances, `0` degenerate faces).
- Chẩn đoán (`python build.py --diagnose`): `same_facing` giảm từ `738` xuống `253`; `depth_resolution` ước lượng ở `overview` tại Kính Thiên giảm từ `0,1110 m` xuống `0,007768 m`. Chi tiết xem `docs/ARTIFACT_LOG.md`.
