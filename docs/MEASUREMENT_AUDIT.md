# Rà soát toàn bộ số đo công trình (2026-12-05 — sau R5-M1)

Tài liệu này tổng hợp kết quả kiểm tra toàn bộ kích thước trong [master_plan.json](file:///D:/code/DongKinh1490/data/master_plan.json) (75 công trình, 4 hành lang, 8 cổng, 2 vòng thành, sân, đường) so với các tư liệu đã thu thập tính đến R5-M1.

> [!NOTE]
> Trừ số liệu VASS về thềm rồng (`S10`), phần lớn kích thước Đoan Môn, Ngự đạo và Đan Trì dưới đây được tổng hợp qua công cụ tìm kiếm (từ `hoangthanhthanglong.vn`, `baotintuc.vn`, `nhandan.vn`, `congly.vn`), **chưa đọc trực tiếp bài gốc / bản vẽ đo đạc**, và phản ánh lớp di tích thời **Lê Trung hưng** (dùng làm tỷ lệ tham chiếu cho mốc 1490, không coi là số đo xác thực năm 1490).

## 1. Các hạng mục có tư liệu số đo (sau khi sửa R5-M1)

| Hạng mục | Model hiện tại (sau R5-M1) | Tư liệu | Mức chứng cứ | Trạng thái sau sửa |
|---|---|---|---|---|
| **Thềm rồng Kính Thiên** | Rộng 13,6 m, 3 lối, 11 bậc, nền cao 2,7 m, dài 5,08 m, rồng dài 5,2 m | VASS (`S10`): rộng 13,6 m, 11 bậc, cao 2,7 m, rồng 5,2 m | **A** | **Khớp** (đã chỉnh R5-P5) |
| **Mặt bằng Kính Thiên** | `54,37 × 27,3 m`, lưới `9` gian ngang × `5` bước sâu không đều | VASS (`S10`): `54,37 × 27,3 m`, `9 × 5` gian không đều (Lê Trung hưng) | **B** | **Khớp số liệu VASS** (giả thuyết tỷ lệ cho 1490; R5-B1) |
| **Đoan Môn (tổng thể & 5 cửa)** | Chữ U `47 × 13 m`, 2 cánh gà sâu `26,5 m` (rộng `7,5 m`), 5 cửa (giữa `2,7 × 4,0 m`, bên `2,5 × 3,8 m`) | Tổng hợp tìm kiếm (`hoangthanhthanglong.vn`): dài `46,5–47,5 m`, giữa sâu `~13 m`, cánh `~26,5 m`, nền `~6 m`, 5 cửa `2,7 × 4 m` / `2,5 × 3,8 m` | **B** (số đo) / **C** (bề rộng cánh, chia cửa, lầu) | **Khớp số tóm tắt**; còn tranh luận cách đo chiều sâu cánh gà (R5-C1) |
| **Chiều dài Ngự đạo** | `136,77 m` (mặt Bắc Đoan Môn tại `y = -143,5` tới chân thềm rồng tại `y = -6,73`) | `136,7 m` (cửa giữa Đoan Môn tới thềm rồng Kính Thiên) | **B** | **Khớp** (đã dời Đoan Môn & Cấm thành nam lên `y = -150` ở R5-M1) |
| **Bề rộng & 3 làn Ngự đạo** | Rộng `6,8 m`, chia 3 làn: giữa `3,8 m` + hai bên `1,5 m` mỗi làn | Rộng `6,7–6,8 m`, 3 làn: giữa `~3,8 m`, hai bên `1,1–1,5 m` | **B** | **Khớp** (đã chỉnh `axis` và thêm 2 gờ chia làn ở R5-M1) |
| **Sân Đan Trì** | `104 × 130,5 = 13.572 m²` (`rect = [-52, -143,5, 52, -13]`) | Khoảng `12.000 m²` | **B** | **Còn lệch ~+13%** (tạm giữ; xem mục 3) |

## 2. Hạng mục giả định thuần túy (mức C — chưa có số đo)

- **72 / 75 công trình** (`buildings`): chỉ lặp lại từ **15 mẫu kích thước** (chiều rộng `12–36 m`, chiều sâu `8–20 m`, chiều cao cột `3,0–5,7 m`, bước gian `3,15–5,01 m`, nền `0,25–1,5 m`). Các tỷ lệ hình khối hiện hợp lý (không nhà nào sâu hơn rộng, không gian quá hẹp/quá rộng), nhưng vị trí và kích thước cụ thể hoàn toàn là giả định thiết kế.
- **4 hành lang (`corridors`):** hành lang Nghi lễ `119 × 5,4 m` (28 gian) và hành lang Nội điện `79 × 4,6 m` (18 gian). Tư liệu mới xác nhận có dấu vết hành lang, chưa có số đo cụ thể.
- **Cấm thành (`precinct`):** tường bao `120 × 198 m` (sau R5-M1: `y ∈ [-150, 48]`), cao `2,6 m`, dày `1,5 m` — giả định bố cục.
- **Thành ngoài (`outer_wall`):** `300 × 440 m`, cao `6,5 m`, dày `3,6 m`, 4 cổng thành — hồ sơ đã ghi rõ là khuôn viên diễn giải, không phải đường biên thực của kinh đô năm 1490.
- **Chiều cao cột Kính Thiên (`8,2 m`) và chiều cao/độ cong mái, đầu đao, đấu củng:** chưa có số đo khảo cổ xác thực (diễn giải B/C).
- **Lầu Đoan Môn, đồ đồng (`censer()`), cờ, cây, 90 nhân vật:** hoàn toàn giả định mỹ thuật (C).

## 3. Các điểm còn treo sau R5-M1

1. **Cánh gà Đoan Môn:** con số "cánh gà 26,5 m" trong tóm tắt tìm kiếm hiện đang hiểu là tổng chiều sâu Bắc–Nam tính cả đoạn giữa (`13 m` đoạn giữa + `13,5 m` nhô về Nam). Nếu `26,5 m` là chiều dài nhô riêng của mỗi cánh thì cánh gà trong model đang ngắn hơn khoảng `13 m`; cần bản vẽ mặt bằng hoặc đo kiểm từ ảnh vệ tinh / bảng thuyết minh di tích để chốt, cùng với bề rộng mỗi cánh (`7,5 m`, hiện là C).
2. **Sân Đan Trì (`13.572 m²` vs `~12.000 m²`):** sau khi dời Đoan Môn lên `y = -150`, diện tích Đan Trì giảm từ `13.832 m²` xuống `13.572 m²`, vẫn lớn hơn `~12.000 m²` khoảng `13%`. Muốn đưa về đúng `12.000 m²` sẽ phải dịch hai dãy hành lang Đông/Tây và tường bên vào trong mỗi bên khoảng `6 m`; hạng mục này được **tạm giữ** theo thỏa thuận để giữ nguyên phân khu hành lang.
