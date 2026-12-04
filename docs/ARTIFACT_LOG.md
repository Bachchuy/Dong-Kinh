# Nhật ký chẩn đoán lỗi & hiện tượng (ROADMAP R4)

Ngày đo: 2026-12-05. Công cụ: [diagnostics.py](file:///d:/code/DongKinh1490/blender/diagnostics.py) + [diag_math.py](file:///d:/code/DongKinh1490/blender/diag_math.py), chạy bằng `python build.py --diagnose` trên Blender 5.3.0 (`BLENDER_EEVEE`, không sửa hình học hay file canonical). Báo cáo đầy đủ nằm tại `work/diagnostics/report.json`.

## 1. Bảng tổng hợp các triệu chứng (ROADMAP §Baseline)

| Triệu chứng | Trạng thái | Bằng chứng & Số đo | Giả thuyết nguyên nhân | Đề xuất sửa (CHƯA áp dụng) |
|---|---|---|---|---|
| **Mái nhìn xa nhiễu** | **Đã tái hiện & đo** | `work/diagnostics/crop_1920_1.png` (`hf_energy = 0,228829`) vs `crop_1920_64.png` (`hf_energy = 0,046746`); ở `overview` **75/75 công trình** có bước sống ngói `< 2 px` ở 1600×900 (`kinh_thien = 0,883 px`) và **71/75** ở 1920×1080. | **Moiré / aliasing hình học dưới mức pixel** do hàng sống ngói dày (`0,38 m` ở Kính Thiên, `0,55 m` ở công trình khác) vi phạm giới hạn Nyquist. Vệt sóng biến mất hoàn toàn khi tăng `taa_render_samples` từ `1` lên `64`. | Thêm LOD mái cho góc xa: giữ hình học thật ở cự ly gần, chuyển sang mái phẳng + normal/roughness map đã lọc mip cho `overview`/cự ly xa (cần thêm UV). |
| **Vệt trên viewport** | **Chưa tái hiện** (đã đo nguy cơ hình học) | Không tái hiện được ở chế độ headless (`-b` không có viewport OpenGL). Tuy nhiên đã đo được **738 cặp `same_facing`** và **11.698 cặp `near_coplanar`** (`min Δd = 0,002567 m`), trong khi `depth_resolution` ước lượng (chuẩn 24-bit) ở `overview` là `0,111 m` tại Kính Thiên và `0,281 m` ở biên xa (`clip_start = 0,35 m`, `clip_end = 1500 m`, tỉ lệ `4285,71:1`). | Có thể do z-fighting giữa các cặp đồng phẳng (`same_facing` ở Kính Thiên `418` cặp, `world` `153`, Đoan Môn `87`) hoặc khoảng tách lớp Z (`3–25 mm`) nhỏ hơn bước lượng tử depth ở cự ly xa; cũng có thể do shadow bias hoặc overlay. | 1) Tăng `clip_start` cho `overview` (ví dụ `5–10 m`) để giảm tỉ lệ clip; 2) Loại bỏ các cặp `same_facing` và thay các lớp sân/đường offset Z nhỏ bằng mặt phẳng phân vùng; 3) Bạn chụp ảnh viewport (tắt overlay) ở chế độ Solid và Material để đối chứng. |
| **Viewport tối** | **Đã kiểm ảnh viewport** | Ảnh viewport Solid + màu vật liệu ngày 2026-12-05 từ người dùng không thấy tối hay vệt rõ; đã đặt `s.eevee.taa_samples = 64` trong `thang_long_scene.py` cho Material Preview/Rendered. | Anti-aliasing của chế độ Solid nằm trong `Edit → Preferences → Viewport → Anti-Aliasing`, không lưu trong file `.blend`. | Người dùng chỉnh tay `Anti-Aliasing` trong Preferences (16 hoặc 32 samples) nếu muốn khử răng cưa ngay ở chế độ Solid. |
| **Đồ đồng có phần rời bất hợp lý** | **Đã sửa (R5-A)** | `tests/verify_realism.py`: `64` ray checks (`4` lư ở `(±11, -12/32)` trúng lòng `1,05 < z < 1,25`; `2` điểm `(±11, -14)` không còn nắp nổi `z < 0,35`); `0` degenerate faces; kiểm tra ảnh cận cảnh `censer_r5a.png`. | Do hai khối code dựng lệch nhau trong `thang_long_scene.py`: thân `timber` ở `y = -12` (đế hở `1 cm`), nắp `bronze` ở `y = -14` nên lơ lửng cách `2 m`. | Đã thay bằng `censer()` liền khối (lư ba chân có lòng và tro, giả định C). |
| **Sân và ngoại thành thiếu chi tiết** | **Chưa đo** (ngoài phạm vi R4) | Chưa kiểm tra trong đợt R4. | Bố cục mặt đất, cây cối và khu dân cư đơn giản ở baseline (ROADMAP R6). | Xử lý ở pha **R6** (cảnh quan Bắc Bộ, instancing theo seed). |
| **Thềm rồng giống ống gắn hạt** | **Tạm hoãn** | Theo yêu cầu của người dùng ngày 2026-12-05 (sandbox R2 giữ tại commit `6997003`, chưa tích hợp P5). | — | Tiếp tục R2/R3 khi bạn quyết định quay lại phần rồng. |

## 2. Số liệu đo chi tiết (`work/diagnostics/report.json`)

### a) Camera & độ phân giải depth ước lượng (mô hình Z-buffer chuẩn 24-bit)

| Camera | Clip (m) | Tỉ lệ clip | Khoảng cách tới Kính Thiên (m) | `depth_resolution` tại Kính Thiên (m) | Khoảng cách biên xa nhất (m) | `depth_resolution` tại biên xa (m) |
|---|---|---|---|---|---|---|
| `overview` | `0,35` – `1500` | `4285,71` | `807,235` | **0,1110** | `1284,465` | **0,2810** |
| `imperial_axis` | `0,35` – `1500` | `4285,71` | `218,403` | `0,0081` | `711,536` | `0,0862` |
| `ground_view` | `0,35` – `1500` | `4285,71` | `84,061` | `0,0012` | `606,356` | `0,0626` |

> [!NOTE]
> `depth_resolution` là ước lượng lý thuyết cho perspective depth buffer 24-bit chuẩn (`d² / (near · 2²⁴)`); độ chính xác thực tế phụ thuộc định dạng depth của GPU/EEVEE trong Blender 5.3.

### b) Bề mặt đồng phẳng & cận đồng phẳng (34 nhóm quét trong `83,831 s`)

- Tổng toàn scene: **`same_facing = 738`** cặp, **`opposite_facing = 2.153`** cặp, **`near_coplanar = 11.698`** cặp (`0,002 ≤ |Δd| < 0,03 m`).
- `min_near_coplanar_delta_d_m` nhỏ nhất toàn scene: **`0,002567 m`** (tại `Prototype_Tree_010`), **`0,003118 m`** (ở nhóm `world`), và **`0,005 m`** ở các prototype kiến trúc. Giá trị này nhỏ hơn `depth_resolution` ước lượng ở `overview` (`0,111 m`) khoảng **22–43 lần**.
- Các nhóm có `same_facing > 0` (nguy cơ z-fighting trực tiếp):

| Nhóm | Faces | `same_facing` | `opposite_facing` | `near_coplanar` | Cận trên diện tích chồng `same_facing` (m²) | Cặp vật liệu chính (`same_facing`) |
|---|---|---|---|---|---|---|
| `Prototype_kinh_thien` | 136.486 | **418** | 321 | 872 | 159,681 | `gold_rib \| timber` (224), `gold_rib \| lacquer` (90), `stone_trim \| stone_trim` (48), `stone \| stone_trim` (36) |
| `world` | 118.540 | **153** | 626 | 9.441 | 33,393 | `stone \| stone` (130), cùng với `9.441` cặp `near_coplanar` (`stone \| stone` 8.027, `stone \| stone_trim` 1.328) |
| `Prototype_doan_mon` | 20.956 | **87** | 358 | 17 | 214,545 | `stone \| stone_trim` (67), `stone_trim \| stone_trim` (20) |
| `Prototype_south_city_gate` | 10.936 | **43** | 196 | 10 | 105,585 | `stone \| stone_trim` (43) |
| `Prototype_inner_gate` | 4.347 | **13** | 74 | 9 | 24,479 | `stone \| stone_trim` (13) |
| `Prototype_north_city_gate` | 4.449 | **12** | 68 | 4 | 26,362 | `stone \| stone_trim` (12) |
| `Prototype_west_precinct_gate` | 3.735 | **12** | 74 | 19 | 18,830 | `stone \| stone_trim` (12) |

*(Ghi chú: diện tích chồng tính bằng tổng diện tích giao AABB 2D nên là cận trên, có thể đếm lặp khi nhiều cặp giao nhau.)*

### c) Tần số bước sống ngói (`roof_frequency`)

| Camera | Số công trình `< 2 px` (1600×900) | `min_px` (1600×900) | `kinh_thien` (1600×900) | Số công trình `< 2 px` (1920×1080) | `kinh_thien` (1920×1080) |
|---|---|---|---|---|---|
| `overview` | **75 / 75** | `0,883 px` (`kinh_thien`) | `0,883 px` | **71 / 75** | `1,059 px` |
| `imperial_axis` | **2 / 75** | `1,987 px` (`east_north_2`) | `2,571 px` | **0 / 75** | `3,085 px` |
| `ground_view` | **0 / 75** | `2,930 px` (`east_north_2`) | `6,793 px` | **0 / 75** | `8,151 px` |

### d) Mặt suy biến (`degenerate_faces`)
- Đo được: **`0`** mặt có diện tích `< 10⁻¹⁰ m²`. Kiểm chứng lại 6 mặt suy biến cũ không tái xuất hiện.

### e) Crop render quanh mái Kính Thiên từ `overview` (`border = [0.4482, 0.4517, 0.5713, 0.6278]`)

| Tệp | Kích thước crop | `taa_render_samples` | `hf_energy` (trung bình \|Laplacian\|) | Thời gian (s) | Quan sát |
|---|---|---|---|---|---|
| `crop_1280_1.png` | 158×126 | 1 | `0,251002` | 5,418 | Sọc moiré đồng tâm rất rõ trên toàn bộ mái |
| `crop_1280_64.png` | 158×126 | 64 | `0,054375` | 0,750 | Vân sóng biến mất, mái mịn |
| `crop_1920_1.png` | 236×190 | 1 | `0,228829` | 0,336 | Sọc moiré rõ nét trên tất cả các mái |
| `crop_1920_64.png` | 236×190 | 64 | `0,046746` | 0,723 | Vân sóng biến mất hoàn toàn (`hf_energy` giảm ~4,9×) |

## 3. Đề xuất cho giai đoạn B (sửa lỗi — chờ bạn duyệt)

Thứ tự ưu tiên đề xuất:
1. **Giảm moiré mái xa (ưu tiên 1):** Không rải hình học sống ngói `0,38–0,55 m` cho góc nhìn xa/overview; dùng biến thể LOD mái hoặc shader/texture có mipmapping & normal map cho cự ly xa, giữ hình học thật cho cận cảnh.
2. **Xử lý `same_facing` & mặt đất phân vùng (ưu tiên 2):** Dọn `738` cặp `same_facing` (đặc biệt `418` cặp ở Kính Thiên và các bề mặt `stone | stone_trim` ở Đoan Môn/cổng thành, `153` cặp ở `world`), đồng thời thay các lớp đường/sân chồng offset Z nhỏ bằng lưới mặt đất phân vùng không chồng lấn.
3. **Chỉnh `clip_start` riêng cho camera `overview` (ưu tiên 3):** Tăng `clip_start` từ `0,35 m` lên mức an toàn cho toàn cảnh (ví dụ `5–10 m`) để thu hẹp tỉ lệ clip từ `4.285:1` xuống `< 300:1`.
4. **Kiểm tra viewport thực tế:** Bạn mở `thang_long_imperial_citadel.blend` trên máy, tắt overlay, chụp màn hình ở chế độ Solid và Material để xác nhận phần "viewport tối" và "vệt trên viewport" trước khi chỉnh shading/đèn.

> [!IMPORTANT]
> Mọi thay đổi ở giai đoạn B đều làm thay đổi hình học hoặc camera trong scene chính (và cần rebuild + promote lại `output/final/`).

## 4. Giai đoạn B (2026-12-05 — đã triển khai và promote canonical)

Các sửa đổi tối thiểu đã áp dụng và kiểm chứng qua `python build.py --width 1600 --height 900` (thời gian build + render 3 ảnh + verify + promote: **26,1 s**; bản sao lưu baseline trước sửa lưu tại `work/baseline_backup_20261205/`):

### Các dòng mã đã sửa
- `blender/imperial_architecture.py`:
  - Dòng 110 (nẹp bậc thềm Kính Thiên): đổi `z` từ `hh-.075` sang `hh-.065` (mặt trên nẹp cao hơn mặt bậc 1 cm).
  - Dòng 176 (đấu củng `gold_rib` Kính Thiên): đổi độ sâu từ `r*.85` sang `r*.95`.
  - Dòng 203 (nan dọc/ngang cửa Kính Thiên, cặp `gold_rib | lacquer`): nâng `z` từ `b+h*(.56+j*.065)` lên `b+h*(.56+j*.065)+.015` (+1,5 cm).
  - Dòng 234–235 (`GateBuilder`): tách bán kính trong của vành `stone_trim` thành `r-.015` (`p2, q2`), giữ nguyên khối `stone` ở bán kính `r`.
- `blender/thang_long_scene.py`: dòng 20 tăng `taa_render_samples` từ `24` lên `64`; dòng 232 dùng `c.get("clip_start", .35)`.
- `data/master_plan.json`: thêm `"clip_start": 5.0` cho `overview`, `"clip_start": 1.0` cho `imperial_axis` (`ground_view` giữ `0,35`), cập nhật `revision` thành `"R4-B: overview/axis clip_start, coplanar trims, TAA 64"`.

### Bảng so sánh trước / sau

| Chỉ số | Trước (Baseline) | Sau (R4-B) | Ghi chú |
|---|---|---|---|
| Tổng `same_facing` toàn scene | `738` | **`253`** | Giảm 485 cặp (~65,7%) |
| `Prototype_kinh_thien` (`same_facing`) | `418` | **`68`** | Hết hoàn toàn `stone\|stone_trim`, `gold_rib\|timber`, `gold_rib\|lacquer` |
| `Prototype_doan_mon` (`same_facing`) | `87` | **`28`** | Hết mặt trong vòm `stone\|stone_trim` |
| `Prototype_south_city_gate` (`same_facing`) | `43` | **`4`** | — |
| `inner_gate` / `north_city_gate` / `west_precinct_gate` | `13` / `12` / `12` | **`0` / `0` / `0`** | Sạch hoàn toàn |
| `world` (`same_facing`) | `153` | `153` | Đáy hộp ở `z = 0` bị che khuất, giữ nguyên |
| `overview` `clip_start` / tỉ lệ clip | `0,35 m` / `4.285,71:1` | **`5,0 m` / `300,0:1`** | `imperial_axis`: `1,0 m` / `1.500:1` |
| `depth_resolution` ước lượng (`overview`, tại Kính Thiên) | `0,1110 m` | **`0,007768 m`** | Cải thiện ~14,3× |
| `depth_resolution` ước lượng (`overview`, biên xa nhất) | `0,2810 m` | **`0,019668 m`** | Cải thiện ~14,3× |
| `taa_render_samples` (build canonical) | `24` | **`64`** | Kiểm tra ảnh `overview.png` mới: mái sạch, không còn moiré |
| `degenerate_faces` | `0` | **`0`** | Không hồi quy |

### Còn lại sau giai đoạn B
- **LOD mái hình học & UV/mip texture:** giải quyết căn bản cho camera xa/game export được chuyển sang **R3** (hiện tại render đã khử moiré nhờ TAA 64).
- **Viewport tối & vệt trên viewport:** vẫn chưa tái hiện được trong môi trường headless (`-b`); cần ảnh chụp viewport thật (tắt overlay, chế độ Solid/Material) từ người dùng.
- **Mặt đáy bị che khuất & `near_coplanar` mạch tường:** mặt đáy ở `z = 0` (nhóm `world`) và đáy lan can trên đỉnh Đoan Môn không nhìn thấy; `near_coplanar` của mạch gạch tường (`WallBuilder`) và đường/sân giữ nguyên theo thiết kế hiện tại.

## 5. Chẩn đoán sau R5-P5 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi tích hợp thềm VASS (13,6 m, 11 bậc, nền 2,7 m) và 2 prototype rồng / long vân:

- Tổng thời gian quét coplanar (`36` nhóm): `93,158 s`.
- `degenerate_faces`: **`0`**.
- `Prototype_kinh_thien`: `128.436` faces, `same_facing = 68` (không tăng so với R4-B), `opposite_facing = 309`, `near_coplanar = 995`.
- `Prototype_DragonRail`: `38.388` faces, `same_facing = 242`, `opposite_facing = 50`, `near_coplanar = 2.561` (`stone_trim | stone_trim`, `min Δd = 0,002001 m`, `same_facing` AABB upper bound `0,395 m²`).
- `Prototype_LongVanRail`: `6.870` faces, `same_facing = 3`, `opposite_facing = 16`, `near_coplanar = 15` (`min Δd = 0,002031 m`).
- Tổng toàn scene: `same_facing = 498` (R4-B là `253`; phần tăng `245` đến hoàn toàn từ hai prototype R2), `opposite_facing = 2.216`, `near_coplanar = 14.507`, `min_near_coplanar_delta_d_m = 0,002001 m`.
- Các nhóm kiến trúc khác (`Prototype_doan_mon` `28`, `Prototype_south_city_gate` `4`, `world` `153`) giữ nguyên như R4-B.

## 6. Sau R5-A (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi thay đồ đồng rời/thân gỗ bằng 4 đỉnh đồng ba chân liền khối (`censer()`, giả định C):

- Tổng thời gian quét coplanar (`36` nhóm): `88,388 s`.
- `degenerate_faces`: **`0`**.
- Nhóm `world`: `121.004` faces, `same_facing = 153` (không đổi), `opposite_facing = 622` (giảm từ `626`), `near_coplanar = 9.441` (không đổi).
- Tổng toàn scene: `same_facing = 498` (không đổi), `opposite_facing = 2.212` (giảm từ `2.216`), `near_coplanar = 14.507` (không đổi), `min_near_coplanar_delta_d_m = 0,002001 m`.
- Kiểm định `tests/verify_realism.py`: `64` ray checks đạt (bao gồm `4` tia trúng lòng tro lư tại `(±11, -12/32)` và `2` tia xác nhận `(±11, -14)` sạch ở `z < 0,35`).

## 7. Dọn lỗi nhỏ sau R5-A (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi nghiêng từng lưỡi bờm rồng (`ref = (1, 0, 0.12·u_b)`, ~±7°) và đặt `s.eevee.taa_samples = 64`:

- Thử nghiệm biến thể `DragonRail_relief`: `base = 242` (`nomane = 9`, `nodorsal = 242`); dịch chuyển X/Y/Z cho `219–303`; nghiêng mặt phẳng lưỡi bờm giảm xuống `21`.
- Tổng thời gian quét coplanar (`36` nhóm): `55,33 s`.
- `degenerate_faces`: **`0`**.
- `Prototype_DragonRail`: `38.388` faces, `same_facing = 21` (giảm từ `242`), `opposite_facing = 22` (giảm từ `50`), `near_coplanar = 678` (giảm từ `2.561`).
- Tổng toàn scene: `same_facing = 277` (giảm từ `498`), `opposite_facing = 2.184` (giảm từ `2.212`), `near_coplanar = 12.624` (giảm từ `14.507`).
- Viewport: `s.eevee.taa_samples = 64`, `s.eevee.taa_render_samples = 64` (kiểm chứng trên canonical blend: `CHK 64 64`). Ảnh viewport Solid + màu vật liệu ngày 2026-12-05 từ người dùng không thấy tối hay vệt rõ; AA của chế độ Solid thuộc `Preferences → Viewport → Anti-Aliasing`.

## 8. Sau R5-B1 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi áp dụng mặt bằng VASS `54,37 × 27,3 m`, lưới cột `9×5` không đều, chân tảng vuông + trống tròn, vách đặt trên hàng cột thứ 2 và lùi lan can:

- Tổng thời gian quét coplanar (`36` nhóm): `50,333 s`.
- `degenerate_faces`: **`0`**.
- `Prototype_kinh_thien`: `124.500` faces (giảm `3.936` faces; tổng scene `543.796` faces cũng giảm đúng `3.936` faces, xác nhận 74 công trình khác giữ nguyên hình học), `same_facing = 72` (tăng 4 so với `68`), `opposite_facing = 284` (giảm từ `309`), `near_coplanar = 1.027`.
- Tổng toàn scene: `same_facing = 281` (tăng 4 từ `277`), `opposite_facing = 2.159` (giảm từ `2.184`), `near_coplanar = 12.656` (từ `12.624`).

## 9. Sau R5-B2 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi thêm cong góc mái (`lift = 0,26`), đầu đao, đầu ngói ống, tay đấu 3 tầng vươn ra hiên + xà tàu và nâng chân mái Kính Thiên lên `b + h + 0,78`:

- Tổng thời gian quét coplanar (`36` nhóm): `76,905 s`.
- `degenerate_faces`: **`0`**.
- `Prototype_kinh_thien`: `136.052` faces (tăng `11.552` faces; tổng scene `555.348` faces cũng tăng đúng `11.552` faces, 74 công trình khác giữ nguyên), `same_facing = 78` (tăng 6 từ `72`, dưới ngưỡng `120`), `opposite_facing = 368` (từ `284`), `near_coplanar = 1.759` (từ `1.027`).
- Tổng toàn scene: `same_facing = 287` (từ `281`), `opposite_facing = 2.243` (từ `2.159`), `near_coplanar = 13.388` (từ `12.656`).

## 10. Sau R5-C1 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi chỉnh Đoan Môn sang mặt bằng chữ U `47 × 13 m`, hai cánh gà sâu `26,5 m`, 5 cửa theo kích thước công bố, nới gap tường `precinct` lên `47 m` và dời đường nam:

- Tổng thời gian quét coplanar (`36` nhóm): `52,325 s`.
- `degenerate_faces`: **`0`**.
- `Prototype_doan_mon`: `24.052` faces (tăng `3.096` faces từ `20.956`), `same_facing = 28` (không đổi, ≤ `50`), `opposite_facing = 367` (từ `361`), `near_coplanar = 70` (từ `67`).
- Các prototype cổng khác giữ nguyên số faces (`inner_gate = 4.347`, `north_city_gate = 4.449`, `south_city_gate = 10.936`, `west_precinct_gate = 3.735`).
- Tổng toàn scene: `same_facing = 286` (từ `287`), `opposite_facing = 2.258` (từ `2.243`), `near_coplanar = 13.315` (từ `13.388`).

## 11. Sau R5-M1 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi dời Đoan Môn và tường Cấm thành phía nam lên `y = -150` (Ngự đạo `136,77 m`) và chia Ngự đạo `6,8 m` thành 3 làn (`3,8 m` + hai bên `1,5 m`):

- Tổng thời gian quét coplanar (`36` nhóm): `49,989 s`.
- `degenerate_faces`: **`0`**.
- Nhóm `world`: `118.280` faces, `same_facing = 150` (giảm từ `153`), `opposite_facing = 640`, `near_coplanar = 9.216`.
- `Prototype_doan_mon` (`24.052` faces, `same_facing = 28`) và các cổng khác giữ nguyên số faces.
- Tổng toàn scene: `same_facing = 284` (từ `286`), `opposite_facing = 2.267` (từ `2.258`), `near_coplanar = 13.166` (từ `13.315`).

## 12. Sau R6 (2026-12-05)

Chạy `python build.py --diagnose --no-crops` sau khi triển khai cảnh quan R6 (6 dáng cây Bắc Bộ, hồ bờ kè giật cấp với lá sen nâng cao `z = 0,205` và cuống sen `z = 0,06..0,20`, ngoại thành hữu cơ + đường xóm, bầu trời gradient và 3 camera `1920×1080`):

- Tổng thời gian quét coplanar (`51` nhóm): `50,03 s`.
- `degenerate_faces`: **`0`**.
- Nhóm `world`: `121.374` faces, `same_facing = 144` (giảm từ `150`), `opposite_facing = 664`, `near_coplanar = 9.194`. Loại bỏ hoàn toàn `83` cặp `near_coplanar: leaf2 | water` trước đây và `0` cặp `same_facing: leaf | water`.
- Tổng toàn scene: `same_facing = 278` (giảm từ `284`), `opposite_facing = 2.622`, `near_coplanar = 13.178`.

