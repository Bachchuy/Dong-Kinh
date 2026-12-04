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

## R5-P5 (2026-12-05)
- Thay đổi:
  - Đổi `base` của `kinh_thien` trong `data/master_plan.json` từ `3,1 m` xuống `2,7 m` (theo số đo VASS S10, chứng cứ A, khớp `dragon_profile.stair.platform_height`).
  - Thay phần thềm trước và rồng ống đơn giản hóa trong `PalaceBuilder.build` (`blender/imperial_architecture.py`) bằng thềm 3 lối, 11 bậc, rộng tổng `13,6 m`, dài `5,08 m` (bỏ nẹp bậc rời); chỉnh khe lan can trước sang `±(stair_half + 0,4)` để khớp thềm mới.
  - Tích hợp 2 prototype từ `dragon_sculpt.py` (`Prototype_DragonRail` `73.140` tris, `bends = 7`, `dragon_length = 5,2000 m`; `Prototype_LongVanRail` `13.036` tris) vào `blender/thang_long_scene.py` với 4 instance (`kinh_thien_dragon_left/right`, `kinh_thien_longvan_left/right`, phía phải mirror `scale.x = -1`). Lưu ý `unique_prototypes` vẫn báo `33` (`len(cache)`); hai prototype rồng/long vân nằm ngoài `cache`.
  - Bổ sung kiểm tra 4 instance thành rồng/long vân trong `tests/verify_scene.py`.
- Kết quả build (`python build.py --width 1600 --height 900`, `35,26 s`, exit 0): `75` buildings, `4` corridors, `8` gates, `33` `unique_prototypes` (trong `cache`, cộng thêm `2` prototype rồng/long vân), `302` instances, `545.268` source `mesh_faces`, `3` renders (`overview`, `imperial_axis`, `ground_view`).
- Kiểm định (`python build.py --verify-only` và `tests.test_diag_math` + `tests.test_dragon_profile`): đạt (`79` footprints không chồng chéo, `58` ray checks, `90` courtier, `4` instance rồng/long vân, `0` degenerate faces; `13/13` unit tests OK).
- Chẩn đoán (`python build.py --diagnose --no-crops`): `36` nhóm quét (`93,158 s`), `0` degenerate faces; `Prototype_kinh_thien` giữ nguyên `same_facing = 68` (giảm còn `128.436` faces); toàn scene `same_facing = 498` (tăng từ `253` do thêm `242` cặp chồng nội bộ trong `Prototype_DragonRail` và `3` trong `Prototype_LongVanRail`). Chi tiết xem `docs/ARTIFACT_LOG.md`.
- Hạn chế còn lại: chỗ nối gáy với cổ rồng và nét chạm vẫn là bản xấp xỉ (người dùng đánh giá ở vòng R2 là chưa giống lắm); bố cục long vân và độ cao dải trên bậc là giả định C. Phần tinh chỉnh điêu khắc và bake/LOD chuyển sang R3.

## R5-A (2026-12-05)
- Nguyên nhân đã tìm thấy ở `blender/thang_long_scene.py`: hai khối code dựng chung bộ đồ đồng sân trước/sau Kính Thiên bị lệch tọa độ (`Ground` đặt đế `stone_trim` hở 1 cm ở `z = 0,08` và thân `timber`/`gold_rib` tại `y ∈ {-12, 32}`, còn `Ceremonial_flags_and_bronzes` đặt nắp/quai `bronze` tại `y ∈ {-14, 32}` ở `z = 1,07`, khiến nắp và quai phía trước lơ lửng cách thân `2 m`, thân sai vật liệu gỗ và lư đặc không có lòng).
- Thay đổi:
  - Xóa 5 dòng dựng đế/thân `timber`/`gold_rib` cũ trong khối `Ground` (`blender/thang_long_scene.py`); các mesh `Ground_timber` và `Ground_gold_rib` không còn được tạo.
  - Thay khối `bronze` rời trong `Ceremonial_flags_and_bronzes` bằng hai hàm `lathe()` và `censer()` đặt tại `(±11, -12)` và `(±11, 32)`: lư đồng ba chân liền khối, chân cắm vào đế `stone_trim` (`z = 0,05..0,30`), hai quai gắn liền vành (`z = 1,38..1,44`), lòng rỗng có lớp tro (`soil`, đỉnh quanh `z = 1,175`). Hình dáng là giả định mỹ thuật **C** (chưa có tư liệu đồ đồng sân Kính Thiên năm 1490).
  - Bổ sung `6` ray check trong `tests/verify_realism.py` (`checks` tăng từ `58` lên `64`): bắn từ trên xuống tại 4 vị trí lư `(±11, -12/32)` phải trúng mặt tro trong lòng (`1,05 < z < 1,25`) và tại 2 vị trí nắp lơ lửng cũ `(±11, -14)` không còn vật thể nổi (`z < 0,35`).
- Kết quả build (`python build.py --width 1600 --height 900`, `24,65 s`, exit 0): `75` buildings, `4` corridors, `8` gates, `33` `unique_prototypes` (trong `cache`, cộng thêm `2` prototype rồng/long vân), `302` instances, `547.732` source `mesh_faces`, `3` renders.
- Kiểm định (`python build.py --verify-only` và `tests.test_diag_math` + `tests.test_dragon_profile`): đạt (`79` footprints, `64` ray checks, `90` courtier, `0` degenerate faces; `13/13` unit tests OK).
- Chẩn đoán (`python build.py --diagnose --no-crops`): `36` nhóm (`88,388 s`), `0` degenerate faces; tổng `same_facing = 498` (không đổi), nhóm `world` (`121.004` faces) giữ nguyên `same_facing = 153` (`opposite_facing` giảm từ `626` xuống `622`). Chi tiết xem `docs/ARTIFACT_LOG.md`.

## Dọn lỗi nhỏ sau R5-A (2026-12-05)
- Nguyên nhân `same_facing` bên trong `Prototype_DragonRail` (`242` cặp): thử nghiệm biến thể cho thấy `233/242` cặp đến từ các lưỡi bờm phẳng ở gáy (`x_layers` × `n_blades`), do các lưỡi trong cùng chùm/lớp chia sẻ cùng mặt phẳng. Các phép dịch vị trí theo trục X/Y/Z đều không hiệu quả (`base = 242`; dịch X/Y/Z cho `219–303`).
- Sửa đổi:
  - `blender/dragon_sculpt.py`: nghiêng nhẹ mặt phẳng từng lưỡi bờm bằng `ref=Vector((1.0, 0.0, 0.12 * u_b)).normalized()` (~±7°), giữ nguyên `tris = 73.140` và biên `X = [-0,299, 0,293]`.
  - `blender/thang_long_scene.py`: đặt `s.eevee.taa_samples = 64` cho viewport (chế độ Material Preview/Rendered; anti-aliasing của chế độ Solid nằm trong Preferences của Blender).
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `18,82 s`, exit 0): `302` instances, `547.732` source `mesh_faces`, `3` renders; `python build.py --dragon-preview --no-render` + `tests/verify_dragon.py` đạt (`tris=73.140`, `deg=0`, `X=[-0,299, 0,293]`, `Y=[-0,703, 4,848]`, `max_z=3,107`, `slab_non_manifold=0`); `--verify-only` đạt (`64` ray checks, `0` degenerate); `13/13` unit tests OK; kiểm tra blend báo `CHK 64 64` (`taa_samples`, `taa_render_samples`).
- Chẩn đoán (`python build.py --diagnose --no-crops`, `55,33 s`): `0` degenerate faces; `Prototype_DragonRail` giảm `same_facing` từ `242` xuống **`21`** (`opposite_facing` `50 → 22`, `near_coplanar` `2.561 → 678`); tổng toàn scene `same_facing` giảm từ `498` xuống **`277`** (`opposite_facing` `2.184`, `near_coplanar` `12.624`). Chi tiết xem `docs/ARTIFACT_LOG.md`.

## R5-B1 (2026-12-05)
- Thay đổi kiến trúc điện Kính Thiên (`data/master_plan.json`, `blender/imperial_architecture.py`, `blender/thang_long_scene.py`):
  - Áp dụng số đo mặt bằng theo VASS (S10, mức **B**, vốn là mặt bằng thời Lê Trung hưng dùng làm giả thuyết tỷ lệ cho năm 1490): kích thước nền `54,37 × 27,3 m`, 9 gian ngang (`[3,4, 5,58, 6,523, 6,523, 6,8, 6,523, 6,523, 5,58, 3,4]`, tổng `50,852 m`) × 5 bước sâu (`[3,4, 5,35, 6,8, 5,35, 3,4]`, tổng `24,3 m`).
  - Dựng `48` cột nhìn thấy dọc 2 vòng cột ngoài (`12` cột trong lòng điện bị khối lõi che nên không dựng); hiên `3,4 m` bao quanh với vách cửa 7 gian và vách hồi đặt trên hàng cột thứ 2 (giả định bố cục **C**).
  - Chân tảng: đế vuông `3r × 3r` kèm trống tròn trên nền (mức **B/C** theo dấu tích chân tảng Thăng Long, chưa khẳng định cho năm 1490).
  - Lan can thềm trên lùi ra `w/2 - 0,45` và `d/2 - 0,45` để không đâm vào chân cột biên. Các công trình còn lại không có `bay_widths`/`bay_depths` nên không thay đổi hình học (`face_delta_total == face_delta_kinh_thien == -3.936`).
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `19,07 s`, exit 0): `302` instances, `543.796` source `mesh_faces`, `3` renders; `--verify-only` đạt (`79` footprints không chồng lấn, `64` ray checks, `90` courtier, `0` degenerate faces); `13/13` unit tests OK.
- Chẩn đoán (`python build.py --diagnose --no-crops`, `50,333 s`): `0` degenerate faces; `Prototype_kinh_thien` `124.500` faces, `same_facing = 72` (tăng từ `68`), `opposite_facing = 284`, `near_coplanar = 1.027`; tổng toàn scene `same_facing = 281`, `opposite_facing = 2.159`, `near_coplanar = 12.656`. Chi tiết xem `docs/ARTIFACT_LOG.md`.
- Phần R5-B2 (độ dày mái, đầu đao, đấu củng) để sang đợt sau.

## R5-B2 (2026-12-05)
- Thay đổi chỉ áp dụng cho nhánh hero Kính Thiên (`detail == 2` ở `RoofBuilder.build` và `royal and grid` ở `PalaceBuilder.build` trong `blender/imperial_architecture.py`), mang mức chứng cứ diễn giải **B/C** (74 công trình còn lại giữ nguyên hình học: `face_delta_total == face_delta_kinh_thien == +11.552`):
  - `RoofBuilder.build`: nâng độ cong góc mái `lift = 0,26` (nhà thường giữ `0,12`), thêm đầu đao góc mái uốn vểnh, và dải đầu ngói ống dọc mép mái.
  - `PalaceBuilder.build`: nâng chân mái hero thêm `0,35 m` (`e = b + h + 0,78`) để tránh va chạm soffit; thêm tay đấu 3 tầng vươn ra hiên (`1,0 / 1,6 / 2,2 m` theo hướng X, `0,8 / 1,3 / 1,8 m` theo hướng Y, tay hướng Y nhích `+0,012 m` tránh trùng mặt góc) kèm con đấu ở 2 tầng dưới và xà tàu trên tầng trên cùng.
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `22,91 s`, exit 0): `302` instances, `555.348` source `mesh_faces`, `3` renders; `--verify-only` đạt (`79` footprints không chồng lấn, `64` ray checks, `90` courtier, `0` degenerate faces); `13/13` unit tests OK.
- Chẩn đoán (`python build.py --diagnose --no-crops`, `76,905 s`): `0` degenerate faces; `Prototype_kinh_thien` `136.052` faces, `same_facing = 78` (≤ 120; tăng 6 từ `72`), `opposite_facing = 368`, `near_coplanar = 1.759`; tổng toàn scene `same_facing = 287`, `opposite_facing = 2.243`, `near_coplanar = 13.388`. Chi tiết xem `docs/ARTIFACT_LOG.md`.

## R5-C1 (2026-12-05)
- Thay đổi khối tích Đoan Môn (`data/master_plan.json`, `blender/imperial_architecture.py`, `blender/thang_long_scene.py`, `tests/verify_realism.py`):
  - Cập nhật `doan_mon` theo số đo đã công bố (tổng hợp qua công cụ tìm kiếm từ `hoangthanhthanglong.vn`, ngày 2026-12-05, chưa đối chiếu bản gốc — mức **B**): mặt bằng chữ U quay Nam, rộng `47 m`, đoạn giữa sâu `13 m`, hai cánh gà nhô về Nam (tổng sâu `26,5 m`), 5 cửa vòm dàn ở đoạn giữa (cửa giữa `2,7 × 4,0 m`, 4 cửa bên `2,5 × 3,8 m`).
  - Giả định **C**: bề rộng mỗi cánh gà `7,5 m`, 5 cửa chia đều trên đoạn giữa `32 m`, và giữ nguyên lầu hiện tại trên đỉnh.
  - Mở rộng khoảng hở nam của `precinct.gates` từ `37` lên `47 m` và dời đường ngang phía nam từ `y ∈ [-178, -170]` sang `[-190, -182]` để không cắt qua hai cánh gà; cập nhật tọa độ X trong `tests/verify_realism.py` cho 5 vòm Đoan Môn (`checks = 64`). Các cổng khác (`GateBuilder` mặc định) không đổi số faces.
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `16 s`, exit 0): `302` instances, `557.532` source `mesh_faces`, `3` renders; `--verify-only` đạt (`79` footprints, `64` ray checks gồm 10 tia xuyên vòm Đoan Môn, `90` courtier, `0` degenerate faces); `13/13` unit tests OK.
- Chẩn đoán (`python build.py --diagnose --no-crops`, `52,325 s`): `0` degenerate faces; `Prototype_doan_mon` `24.052` faces (tăng `3.096`), `same_facing = 28` (không đổi, ≤ 50), `opposite_facing = 367`, `near_coplanar = 70`; tổng toàn scene `same_facing = 286`, `opposite_facing = 2.258`, `near_coplanar = 13.315` (`Continuous_miter_walls` giảm `912` faces do nới gap nam nên tổng scene tăng ròng `2.184`). Chi tiết xem `docs/ARTIFACT_LOG.md`.

## R5-M1 (2026-12-05)
- Rà soát toàn bộ số đo công trình (`docs/MEASUREMENT_AUDIT.md`) và điều chỉnh trục Ngự đạo theo tư liệu mức **B** (tổng hợp qua công cụ tìm kiếm, chưa đối chiếu gốc, dữ liệu thời Lê Trung hưng):
  - Dời `doan_mon` và cạnh nam `precinct.rect` từ `y = -160` lên `y = -150` (`west_precinct_gate`/`east_precinct_gate` từ `-56` lên `-51`; `dan_tri` từ `-146` lên `-143,5`), đưa chiều dài Ngự đạo từ mặt Bắc Đoan Môn (`-143,5`) tới chân thềm rồng (`-6,73`) về **`136,77 m`** (so với tư liệu `136,7 m`). Sân Đan Trì còn `104 × 130,5 = 13.572 m²` (vẫn lớn hơn `~12.000 m²` khoảng `13%`, tạm giữ hành lang).
  - Thu bề rộng `axis` từ `6,9 m` xuống **`6,8 m`** và thêm hai gờ chia 3 làn trong `blender/thang_long_scene.py` (`3,8 m` làn giữa + hai làn bên `1,5 m`).
  - Bổ sung kiểm tra chiều dài Ngự đạo (`abs(ngu_dao - 136,7) < 0,3`) và bề rộng `6,8 m` trong `tests/verify_scene.py`.
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `20,7 s`, exit 0): `302` instances, `555.720` source `mesh_faces`, `3` renders; `--verify-only` đạt (`79` footprints, `64` ray checks, `90` courtier, `0` degenerate faces); `13/13` unit tests OK.
- Chẩn đoán (`python build.py --diagnose --no-crops`, `49,989 s`): `0` degenerate faces; nhóm `world` (`118.280` faces) giảm `same_facing` từ `153` xuống `150`; tổng toàn scene `same_facing = 284`, `opposite_facing = 2.267`, `near_coplanar = 13.166`; `Prototype_doan_mon` và các cổng khác giữ nguyên số faces (`doan_mon = 24.052`). Chi tiết xem `docs/ARTIFACT_LOG.md`.

## R5-D (2026-12-05)
- Thay đổi: thêm hàm `pbr()` trong `blender/thang_long_scene.py` gắn 8 profile vật liệu procedural (không dùng texture ngoài, tọa độ Object) cho 18 vật liệu:
  - `wood` (`timber`, `darkwood`): vân Wave và bump;
  - `lacquer`: biến thiên màu nhẹ, roughness `0,32–0,5`, Coat `0,25`;
  - `stone` (`stone`, `stone_trim`): Voronoi, roughness theo noise, bump;
  - `glaze` (`gold`, `green` và các `_rib`): roughness `0,28`, Coat `0,3`;
  - `tile` (`terra`, `gray` và các `_rib`);
  - `bronze`: Metallic `0,85`, patina xanh xám nhẹ;
  - `pave` (`paving`, `axis`, `road`): bump theo mạch gạch;
  - `water`: roughness `0,06`, bump nhẹ.
- Màu chế độ Solid (`diffuse_color`) không đổi; vật liệu mới thấy ở Material Preview / Rendered. Mức chứng cứ: loại chất liệu là **B/C**; độ bóng, màu chi tiết và patina là **C**.
- Kiểm định mở rộng (`tests/verify_realism.py`): kiểm tra `pbr_profile` trên 18 vật liệu và `bronze.Metallic ≥ 0,8`.
- Kết quả build & verify (`python build.py --width 1600 --height 900`, `25,45 s`, exit 0; render xong tại `overview` `00:18,95`, `imperial_axis` `00:20,80`, `ground_view` `00:22,44`): `302` instances, `555.720` source `mesh_faces` (**không đổi**, không chạy `--diagnose` vì hình học giữ nguyên), `3` renders; `--verify-only` đạt (`79` footprints, `64` ray checks, `90` courtier, `0` degenerate faces, đủ `pbr_profile`); `13/13` unit tests OK.

## R6 (2026-12-05)
- Thay đổi cảnh quan Bắc Bộ, hồ, ngoại thành và bố cục camera (toàn bộ mang mức chứng cứ **C**, giữ nguyên kiến trúc Kính Thiên, Đoan Môn, hành lang, cổng, tường thành, Ngự đạo và đồ đồng):
  - **Ngoại thành hữu cơ (`data/master_plan.json`):** bố trí lại `28` công trình `zone == "urban"` thành cụm nhà chữ L / sân xóm bất đối xứng Đông–Tây–Nam (`13–19 × 8–10 m`, `3–5` gian, xen mái `gray`/`terra`, xoay `0/90`) kèm `4` dải đường xóm ven hào và phố chợ nam tách cao độ Z (`blender/thang_long_scene.py`).
  - **Hồ vườn có bờ kè giật cấp:** đáy chìm `soil` (`z = 0..0,03`), mặt nước `water` (`z = 0,14..0,16`), thành đá `stone` + viền `stone_trim` (`z = 0,28..0,35`) chừa khe cầu, bậc đá xuống nước, đá hộc, lau sậy, cuống sen cắm đáy (`z = 0,06..0,20`) đỡ lá sen (`z = 0,205`) và nụ sen (`lacquer`), cùng cầu vòm tiếp giáp viền `0,35 m`.
  - **6 dáng cây Bắc Bộ (`Prototype_Tree_*`, 137 cây):** đại thụ/cây đa tán rộng có bạnh gốc (`v = 0, 1`), muỗm/nhãn tán tròn cao (`v = 2, 3`), khóm tre 8 thân rủ (`v = 4`), cây thấp/bụi vườn (`v = 5`); rải theo seed `rng` cả ở hành lang ngoài, 2 hồ, **Ngự uyển phía Bắc `[-55, 168, 55, 208]`** và các xóm ngoại thành với `clear_tree()` tránh nhà, cổng, hồ, đường, hào và tường.
  - **Bầu trời gradient & 3 camera `1920×1080`:** shader trời gradient ban ngày (`Strength = 0,55`, không dùng fog che lỗi); tinh chỉnh `overview` (`[365, -575, 445]`, lens `37`), `imperial_axis` (`[0, -264, 58]`, lens `31`), `ground_view` (`[0, -58, 2,4]`, lens `32`).
- Mở rộng kiểm định (`tests/verify_realism.py`): kiểm tra `>= 6` prototype cây và `>= 100` instance cây.
- Kết quả build & verify (`python build.py --width 1920 --height 1080`, `19,62 s`, exit 0; RAM trống trước `5,59 GB` → sau `5,48 GB` / `15,31 GB`; thời gian lưu render: `overview` `00:12,11`, `imperial_axis` `00:14,44`, `ground_view` `00:16,58`): `48` `unique_prototypes` (trong `cache`, cộng `2` prototype rồng/long vân), `300` instances (gồm `137` cây), `638.391` source `mesh_faces`, `3` renders `1080p`; `--verify-only` đạt (`79` footprints, `64` ray checks, `90` courtier, `0` degenerate faces, `18` vật liệu PBR, `6` prototype cây / `137` cây); `13/13` unit tests OK.
- Chẩn đoán (`python build.py --diagnose --no-crops`, `50,03 s`, `51` nhóm): `0` degenerate faces; nhóm `world` (`121.374` faces) giảm `same_facing` từ `150` xuống **`144`**, loại bỏ hoàn toàn `83` cặp `near_coplanar: leaf2 | water`; tổng toàn scene `same_facing = 278` (giảm từ `284`), `opposite_facing = 2.622`, `near_coplanar = 13.178`. Chi tiết xem `docs/ARTIFACT_LOG.md`.
