# Thềm rồng điện Kính Thiên — tư liệu tham chiếu cho R2

Ngày tra cứu: 2026-12-05. Nguồn chính: S10 (VASS, "Cấu trúc nền móng và mặt bằng Điện Kính Thiên thời Lê Trung hưng...", dựa trên nghiên cứu của Trung tâm Bảo tồn Di sản Hoàng thành Thăng Long). Chi tiết nguồn xem `docs/evidence_registry.json`. Mức bằng chứng ghi A/B/C theo ROADMAP.

## 1. Dữ liệu từ tư liệu

| Hạng mục | Giá trị theo tư liệu | Nguồn | Mức |
|---|---|---|---|
| Niên đại thành bậc | tạo tác 1465–1467 đời Lê Thánh Tông (nhiều khả năng); lan can dựng 15/8/1467 | S10, S02, S09 | A (tồn tại), B (năm chính xác) |
| Công nhận | Bảo vật quốc gia (2020; 2022 cho bộ còn lại) | S09, S10 | A |
| Số bộ thành bậc | 2 bộ còn lại (mặt trước và mặt sau nền điện) | S09, S10 | A |
| Chiều rộng tổng thềm bậc trước | 13,6 m, 3 lối | S10 | A |
| Lối giữa / lối bên | 4,3 m (giữa hai thành rồng: 4,8 m) / 3,85 m mỗi bên | S10 | A |
| Số bậc | 11 | S10 | A |
| Thành bậc rồng (lối giữa) | cạnh đáy 5,08 m, dày 44 cm, cao 2,7 m, rồng dài 5,2 m | S10 | A |
| Thành bậc hai bên (long vân + hoa sen dây) | cạnh đáy 4,64 m, dày 36 cm, cao 2,7 m | S10 | A |
| Chiều cao nền điện (suy từ thành bậc) | 2,7 m so với sân Đan Trì; hiện trạng còn 2,14 m ("gần 3 m" theo S09) | S10, S09 | A/B |
| Hình thái rồng | trườn từ trên xuống; đầu ngẩng cao, trán dô, miệng ngậm ngọc, mũi cao, mắt tròn, mi cong, hai nanh; râu xoắn đầu; tai thú; sừng dài có nhánh; bờm liền một khối tỉa rãnh, lượn dọc lưng thành đoạn vây | S10 | A |
| Thân rồng | **tròn mập, KHÔNG có vảy**, uốn 7 khúc hình sin; vây lưng hình ngọn lửa trải đều; tại các khúc uốn bờm vặn sang một bên; ức và bụng tỉa các khoang song song | S10 | A |
| Chân | 4 chân to; 5 móng dài nhọn; một chân trước đưa ra nắm râu, chân sau co về sau, hai chân giữa chống song song | S10 | A |
| Nền / họa tiết kèm | rồng trườn trên cuộn sóng nước; ở khúc uốn cao có khối mây lớn 3 ngọn | S10 | A |
| Ngự đạo | dài 136,7 m, rộng 6,8–6,9 m | S10 | A (thời Lê Trung hưng; B cho Lê sơ) |
| Sân Đan Trì | gần 12.000 m² | S10 | A (Lê Trung hưng) |
| Mặt bằng điện (Lê Trung hưng) | 54,37 × 27,3 m; 10 hàng cột, 9 gian: 3,4–5,58–6,523–6,523–6,8–6,523–6,523–5,58–3,4 m; sâu 5 bước: 3,4–5,35–6,8–5,35–3,4 m | S10 | B (suy luận từ móng cột; Lê Trung hưng) |

## 2. So sánh scene hiện tại với tư liệu

| Hạng mục | Scene (`imperial_architecture.py`) | Tư liệu | Nhận xét |
|---|---|---|---|
| Vảy thân rồng | ellipsoid "vảy" gắn dọc thân | thân **không có vảy** | **Mâu thuẫn trực tiếp.** Đây là lý do rồng giống "ống gắn hạt". |
| Hình khối / vị trí | phù điêu mỏng trên mặt bên phiến | tượng tròn trên đỉnh thành | Bản sandbox đầu tiên đặt rồng làm phù điêu mỏng trên mặt +X nên sai hình thái cơ bản. |
| Số khúc / dạng | 2 chu kỳ sin (~4 khúc), ống tròn đều | 7 khúc sin, thân mập thay đổi bán kính | Cần dựng lại đường xương sống 7 khúc. |
| Chiều dài rồng | ~6,0 m (đường dẫn 36 đoạn) | 5,2 m | Lệch ~15%. |
| Số bậc | 12 bậc (rise ≈ 0,26 m, run 0,48 m) | 11 bậc | Lệch 1 bậc. |
| Chiều cao nền | `base` = 3,1 m | 2,7 m (Lê), hiện còn 2,14 m | Cao hơn ~0,4 m so với tư liệu. |
| Bề rộng thềm | ~27 m (4 thành ở x = ±0,25w và ±0,083w, w = 54) | 13,6 m (thành rồng cách nhau 4,8 m) | Rộng gấp ~2 lần; khoảng cách hai rồng giữa ~9 m so với 4,8 m. |
| Số thành rồng | 4 thành đều là rồng | 2 thành rồng (lối giữa) + 2 thành long vân/hoa sen (hai bên) | Cần phân biệt hai loại thành bậc. |
| Chân rồng | không có chân/móng rõ ràng | 4 chân, 5 móng | Cần dựng. |
| Sóng nước, mây 3 ngọn | không có | có | Làm bằng relief/bake, không đắp hình học vô hạn. |
| Mặt bằng điện | 54 × 32 m, 9 gian đều nhau, 5 bước sâu | 54,37 × 27,3 m, gian không đều | Chiều ngang khớp; chiều sâu và phân gian chưa khớp (scene có thể bao gồm mái đua). Chỉ là B/Lê Trung hưng. |
| Ngự đạo | rộng 6,9 m | 6,8–6,9 m | Khớp. |
| Đan Trì | ~13.800 m² | ~12.000 m² | Lớn hơn ~15% (giả định bố cục). |

## 3. Hệ quả cho ROADMAP R2

- Bỏ ý tưởng "vảy so le": theo S10 thân rồng Lê sơ không có vảy. Chi tiết nằm ở bờm, vây lưng hình ngọn lửa, râu, khoang song song ở ức/bụng, sóng nước và mây ba ngọn.
- Dùng 13,6 m / 11 bậc / rồng 5,2 m làm số đo chuẩn cho `data/dragon_profile.json`; ghi mức A cho số đo, C cho các chi tiết chưa có ảnh đối chiếu.
- Hai thành long vân phải là prototype riêng, nhỏ hơn.
- Việc chỉnh bề rộng thềm ảnh hưởng bố cục mặt trước Kính Thiên; cần quyết định riêng (giữ bố cục hiện tại cho tới khi duyệt) để không phá master plan.
- Chưa dùng ảnh hay bản dựng của nguồn nào làm asset khi chưa kiểm tra giấy phép.

## 4. Quan sát từ ảnh người dùng (mức B)

Ngày 2026-12-05, người dùng cung cấp 3 ảnh hiện trạng (`U-01`, `U-02`, `U-03` trong `docs/references/`):
- **Hình khối cơ bản:** Rồng là tượng tròn nằm **trên đỉnh thành bậc**, nhìn được từ cả hai mặt; thân dày gần bằng bề dày phiến (≈ 0,40 m).
- **Nhịp uốn:** 7 khúc uốn theo **phương đứng** (các vồng nhô cao lên trên đỉnh thành; vồng đầu tiên sau gáy cao nhất; đáy khúc tì xuống đỉnh phiến), không phải uốn ngang trong mặt phẳng phiến.
- **Đầu rồng:** Ở đầu dưới, nhô ra trước chân thành ≈ 0,7 m, gần nằm ngang, kích thước lớn (dài ≈ 0,95 m, cao ≈ 0,5 m, rộng ≈ 0,45 m), tâm đầu cao ≈ 0,85 m. Dưới cằm có cuộn xoắn đá chạm đất (`U-03`; có thể không phải nguyên gốc). Giá kim loại cong dưới cằm trong `U-01` là đồ hiện đại, bị loại trừ.
- **Chi tiết đầu:** Mắt lồi tròn lớn dưới gờ mày dày; mũi sư tử hếch với thùy mũi tròn to ở đầu mõm; **hàng xoắn ốc chạy dọc môi trên và môi dưới**; sừng dài thẳng thon vuốt ngang ra sau; túm lông mày dạng ngọn lửa; bờm là các chùm lưỡi phẳng có rãnh song song vuốt lên và ra sau (khoảng 3 chùm ở gáy trong `U-01`); râu và cằm xoăn.
- **Lưng, bụng, mặt phiến:** Đỉnh mỗi vồng lưng có chùm vây dạng lưỡi có rãnh; bụng có khoang song song; thân không vảy (khớp VASS). Hai mặt phiến chạm mây và sóng; chân có móng bám trên mặt phiến và hông thân.
- **Diễn giải số đo "cao 2,7 m" (B):** Số đo 2,7 m của VASS là chiều cao thành bậc ở đầu trên (ngang mặt nền); phần phiến phía trên mép bậc mang dải đỡ để các đáy khúc rồng tì lên.

## 5. Việc còn mở

- Đọc hồ sơ Bảo vật quốc gia và trang gốc của Trung tâm Bảo tồn Di sản (script không truy cập được; cần mở bằng trình duyệt).
- Thu thập ảnh chính diện/nghiêng/cận đầu có giấy phép rõ ràng.
- Xác định phần nào của thành bậc thuộc Lê sơ, phần nào do Lê Trung hưng tu bổ.
