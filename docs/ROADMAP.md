# ĐÔNG KINH 1490 — ROADMAP PHỤC DỰNG ĐỘC LẬP
## Mục tiêu
Từ scene cung đình procedural hiện tại phát triển môi trường di sản số có thể tham quan, quay cinematic và xuất tài nguyên cho game. Mốc tham chiếu 1490; không tự nhận là phục dựng khảo cổ chính xác toàn kinh đô. Giữ bản đồ, trục Đoan Môn–Đan Trì–Kính Thiên và phân cấp kiến trúc đã có, trừ khi tư liệu hoặc review yêu cầu sửa.

## Baseline đã ghi nhận
75 công trình, 4 hành lang, 8 cổng, 33 prototype, 298 instances, 508.060 faces mesh gốc (source faces; đo 2026-12-05: ~1,06 triệu tris nguồn, ~2,51 triệu tris hiệu dụng khi tính instance — xem docs/BASELINE.md), 90 nhân vật, 3 render 1600x900. Kiểm tra trước đây: 79 footprint không giao nhau theo AABB, 58 ray checks góc thành/cổng, 0 face suy biến. Không đồng nghĩa toàn scene không giao cắt. Ảnh người dùng: rồng giống ống đá gắn hạt; mái nhìn xa nhiễu; viewport tối; đồ đồng có phần rời bất hợp lý; sân và ngoại thành thiếu chi tiết. Các vệt trên viewport có thể là z-fighting, aliasing, shadow bias hoặc overlay của camera/đèn; cần tái hiện và đo trước khi kết luận.

## Quy tắc sản phẩm
- Một thư mục output canonical: output/final/scenes/thang_long_imperial_citadel. Không nhân bản phiên bản trong final. Chạy thử trong work/ hoặc thư mục tạm; chỉ promote kết quả đủ gate.
- Mỗi hạng mục hero có camera cận cảnh và kiểm tra near/mid/far. Không dùng tổng số polygon làm tiêu chí đẹp.
- Evidence A/B/C: A = chứng cứ trực tiếp về đặc trưng; B = suy luận có căn cứ; C = giả định mỹ thuật. Tách thời Lê sơ khỏi Lê Trung hưng và Nguyễn. Ghi nguồn, ngày truy cập, giấy phép, phạm vi sử dụng trong docs/evidence_registry.json; ảnh phục dựng không tự động trở thành bằng chứng.
- Không nhập code GPL vào phần lõi MIT; addon GPL có thể dùng độc lập nếu phù hợp, không coi giấy phép addon là giấy phép asset xuất ra. Không tải model/texture chưa có quyền sử dụng; không cài phần mềm hoặc tải trọng số lớn khi chưa duyệt.
- Không làm thay đổi IsoForge hay game. Công cụ Blender 5.3 tại D:/blender.exe; Python host stdlib. Tài nguyên thực tế phải đo lại mỗi phiên; baseline máy đã từng có 15,31 GiB RAM, RTX 2050 4GB (ghi chú máy của người dùng, không nằm trong AGENTS.md của repo) nhưng RAM khả dụng thấp, không giả định GPU luôn sẵn.

## R0 — Tách dự án + reproducible baseline (P0)
Deliverable: Blender script, master plan, historical references, baseline renders, runner độc lập, tests, license, Git local, README.
Gate: Blender mở lại file, smoke build không đọc IsoForge, checksum bản sao baseline khớp, test AABB/rays/degenerates đạt. Không xóa dự án gốc.
## R1 — Research & art direction (P0)
1. Thu thập ảnh chính diện, nghiêng, cận mặt và vảy của thềm rồng Kính Thiên 1467 từ nguồn bảo tồn; ghi rõ đôi rồng nào, vị trí, niên đại, kích thước nếu có. Không áp dụng hình rồng Nguyễn hoặc rồng fantasy.
2. Ưu tiên tài liệu khảo cổ, bản vẽ/thống kê chính thức; tìm dữ liệu scan/photogrammetry được phép. Nếu không có, tự dựng theo reference, đánh dấu B/C.
3. Research kỹ thuật: Blender Manual Bevel, Weighted Normal, baking, mesh normals, BVH overlap; Blender Artists/Blender Stack Exchange về Z-fighting/clip range, mipmapping và shadow artifacts; GitHub EasyLOD/AutoLOD như ví dụ workflow; không mặc định code tương thích 5.3. Kiểm tra license và phiên bản trước tích hợp.
4. Thiết lập 3 camera chuẩn: head close-up 1–3 m, stair 8–15 m, facade 60–90 m; overview toàn thành. Cùng ánh sáng, FOV, exposure và resolution để so sánh.
Gate: reference board + evidence registry + ảnh baseline đánh dấu lỗi, thiết kế rồng được duyệt trước khi thay toàn scene.

## R2 — Hero Dragon (P0, ưu tiên cao nhất)
Tạo blender/dragon_sculpt.py và data/dragon_profile.json; geometry độc lập khỏi PalaceBuilder. Không thêm chi tiết vào ống rồng cũ.
- Primary: biên dạng thân thuôn theo dốc thềm, thể tích đầu có trán/hàm/mõm, mắt nằm trong hốc, sừng/râu/bờm theo reference. Đuôi kết thúc có chủ đích. Dáng rồng gắn với khối đá lan can, không như rắn nằm trên thanh ray.
- Secondary: vảy so le theo hệ tọa độ dọc thân (parallel transport), sống lưng có nhịp, chân/móng bám bệ; mặt bên có relief. Dùng biến dạng mesh theo spline, radius profile, symmetry có kiểm soát. Tránh các viên hình cầu gắn đều trên mặt. Cập nhật 2026-12-05 theo tư liệu (docs/dragon_stair_reference.md): thân rồng thềm Kính Thiên được mô tả là tròn mập, không có vảy, uốn 7 khúc sin, rồng dài 5,2 m, 11 bậc, thềm rộng 13,6 m; vì vậy thay "vảy so le" bằng bờm, vây lưng hình ngọn lửa, chân 5 móng, sóng nước và mây ba ngọn.
- Tertiary: chạm khắc, gờ vảy, sứt nhẹ và hạt đá dùng shader/bake, không đắp hình học vô hạn.
- Có thể dựng thủ công bằng sculpt hoặc mesh có giấy phép nếu reference phù hợp; procedural chỉ là trợ lực. Hero mesh dùng voxel remesh/subdivision cục bộ nếu cần, giữ bản editable; đánh giá hình dáng rồi mới bake.
- Tích hợp 4 rail qua shared meshes/instances, phân biệt mức trang trí theo vị trí có căn cứ, chân đế tiếp xúc bậc đá. Bỏ toàn bộ placeholder cũ. Kiểm tra mặt sau và underside. **(Cập nhật 2026-12-05 — R5-P5: đã tích hợp mẫu R2 `dragon_round` và `LongVanRail` cùng thềm VASS 13,6 m / 11 bậc / nền 2,7 m vào scene chính; phần tinh chỉnh nối gáy–cổ và chạm khắc chi tiết chuyển sang R3 để sculpt/bake.)**
Gate: ảnh cận đầu/thân/thềm không còn hình khối đồ chơi; người dùng duyệt reference và hình dáng. Đo độ suy biến, non-manifold ở phần cần kín; BVH kiểm tra giao cắt bất hợp lý, cho phép giao cắt kết cấu có chủ đích. Không tuyên bố chính xác lịch sử khi chưa đối chiếu.

## R3 — Retopo, UV, baking, LOD (P1)
Tạo blender/dragon_bake.py, blender/lod_pipeline.py, tests/verify_lod.py. Hero -> low/mid mesh, UV unwrap tránh overlap (trừ mirror có chủ ý), cage/ray distance theo kích thước, bake tangent-space normal, AO và curvature/mask (curvature tự sinh nếu không có bake pass). Normal/AO Non-Color; albedo sRGB; kiểm tra seam, padding/mip bleed; ưu tiên 1K/2K, 4K chỉ khi cần. Cycles CPU bake độc lập, không ép GPU. Bake từng phần, giới hạn RAM.
LOD0 hero cận, LOD1 giữ silhouette/đầu/móng, LOD2 giữ hình lớn và normal, LOD3 xa hoặc impostor chỉ khi có ích. Ngưỡng theo projected screen size, hysteresis chống popping; không coi decimation tự động là đạt. Budget đề xuất ban đầu 80–150k tris hero/rail, LOD1 20–40k, LOD2 4–10k, LOD3 0.5–2k; đo lại, không phải cam kết. Dùng một prototype chia sẻ 4 rail. Blender scene ưu tiên hero/LOD tĩnh theo camera kiểm chứng; xuất LOD game về sau. Không cài addon nếu không cần.
Gate: ảnh near/mid/far, silhouette mask IoU mục tiêu >=0.95 cho LOD1 và >=0.90 LOD2 trong camera chuẩn; sai khác hình ảnh được duyệt; không popping rõ; ghi face/tri, memory, thời gian. Đo trên cùng máy/camera; không bịa benchmark.

## R4 — Far-distance artifact & viewport (P0, song song R2)
Tạo blender/diagnostics.py và docs/ARTIFACT_LOG.md.
- Tắt overlay để phân biệt các đường camera/light/relationship khỏi lỗi hình học. So sánh solid, material, rendered và ảnh PNG.
- Kiểm tra clip_start/end, scene scale, gần–xa; thử camera near 0.2–0.5 m cho overview và viewport 0.2–1 m tùy thao tác, tránh cắt chi tiết cận. Không đổi clipping mù quáng.
- Detect coplanar surfaces bằng spatial broad phase + BVH/triangle checks có lọc. Bỏ mặt đồng phẳng dư, thay bằng surface phân vùng; không chỉ đẩy Z tùy tiện. Kiểm tra mái hip seams, tile lips và gờ mái; tường góc, sân và đường.
- Chẩn đoán moiré từ hàng ngói dày bằng test crop cùng camera ở 720p/1080p/4K nếu đủ RAM. Near giữ geometry; far sử dụng texture đã lọc mip/normal hoặc LOD. Render oversampling chỉ khi cần. Không làm mất đường mái.
- Bevel có kiểm soát cho cạnh đá/gỗ, normals phù hợp từng mặt; thử weighted normals trên mesh cứng, smooth/sharp theo góc trên mesh hữu cơ. AO/contact shadow qua thiết lập thực sự hỗ trợ Blender 5.3; không bê API 4.0 vào 5.3.
Gate: không sọc dễ thấy ở overview và crop roof, không clipping bất thường ở camera cận, screenshot/PNG near/far đối chứng; lỗi chưa tái hiện ghi rõ. Kiểm tra 6 mặt suy biến cũ không tái xuất hiện.

## R5 — Hero architecture & vật liệu (P1)
Kính Thiên: nền/thềm, mặt đứng chín gian theo giả thuyết, cột có chân tảng, cửa gỗ, bộ đấu củng có truyền lực hợp lý, mái có chiều dày và đầu đao/đầu ngói. **(Cập nhật 2026-12-05 — R5-B1 và R5-B2 đã làm: mặt bằng VASS 54,37 × 27,3 m, lưới cột 9×5, chân tảng, vách cửa trên hàng cột thứ 2, lùi lan can, cong góc mái + đầu đao + đầu ngói ống và tay đấu 3 tầng + xà tàu ở mức B/C. Phần còn lại của R5: Đoan Môn, vật liệu PBR.)** Tránh tỷ lệ phóng đại và trang trí vô căn cứ. Đoan Môn: xác minh phân kỳ niên đại, 5 cửa là giả thuyết nếu chưa xác nhận năm 1490; thiết kế lầu riêng. **(Cập nhật 2026-12-05 — R5-C1 khối tích Đoan Môn đã làm: chữ U 47 × 13 m với hai cánh 26,5 m và kích thước 5 cửa mức B chưa đối chiếu bản gốc; R5-M1 đã rà soát toàn bộ số đo tại `docs/MEASUREMENT_AUDIT.md`, chỉnh Ngự đạo về 136,7 m × 6,8 m chia 3 làn; lầu Đoan Môn và vật liệu PBR còn lại.)** Đồ đồng: sửa vật thể rời, chân/đế, hình khối lư hương có lòng; kiểm tra đối xứng và va chạm.
Vật liệu PBR: đá vôi/đá thềm, gỗ sơn son có vân theo trục, men gốm phản xạ vừa phải, variation nhỏ, normal/roughness tách riêng. Palette viewport dễ đọc nhưng render vẫn chân thực; ánh sáng có bóng tiếp xúc và không cháy sáng. **(Cập nhật 2026-12-05 — R5-D vật liệu procedural đã làm: 8 profile cho 18 vật liệu, chưa có UV/bake — chuyển R3.)**
Gate: hero shot cận Kính Thiên/Đoan Môn, review từng cấu kiện, không dùng ảnh tổng quan để duyệt chi tiết.

## R6 — Environment & cinematic (P2)
Cảnh quan Bắc Bộ: cây có tán đa dạng, vườn, hồ và bờ nước thực sự có chiều sâu, đường và cụm dân cư có bố cục hữu cơ, không rải nhà đều tăm tắp. Dùng instancing, seed reproducible, loại trừ mặt bằng kiến trúc; tránh chi tiết ngoài khung camera không cần thiết. Nghi trượng/nhân vật có tỉ lệ và phục trang đối chiếu; placeholder cũ được thay theo khả năng.
Camera ground/axis/overview có composition rõ; atmospheric perspective tinh tế nếu phù hợp, tránh fog che lỗi. 1080p ưu tiên, 4K (3840x2160) chỉ sau khi benchmark đủ RAM/VRAM và qua gate mỹ thuật. Render tuần tự; lưu bản kết quả duy nhất.
Gate: 3 camera render thực, so sánh trước/sau, report runtime/memory, reopen blend, không mất dữ liệu. **(Cập nhật 2026-12-05 — R6 đã hoàn thành ở mức C: 6 dáng cây Bắc Bộ với 137 instance, 2 hồ bờ kè giật cấp có chiều sâu/bậc nước/đá/lau/sen, 28 nhà ngoại thành bất đối xứng + 4 đường xóm, bầu trời gradient ban ngày và 3 camera 1920×1080; giữ nguyên 90 nhân vật nghi trượng hiện tại.)**

## R7 — Release & kiểm định (P2)
Unit tests master plan; geometry QA (degenerate, duplicate, normals, AABB/BVH, sampled ray), asset attribution, camera framing, file integrity và clean rebuild. Full-scene BVH phân vùng + whitelist kết cấu lắp ghép; không coi mọi overlap đều là lỗi. Review mỹ thuật độc lập và historical review. Release metadata ghi seed, phiên bản Blender, hashes, file output, giới hạn lịch sử và lỗi còn lại. Tài liệu xuất glTF/LOD cho game chỉ khi scene heritage ổn định.

## Thứ tự thực thi
R0 hoàn thành trước; R1 và R4 chẩn đoán song song; R2 hero rồng duyệt cận cảnh; R3 bake/LOD; R5 kiến trúc; R6 cảnh quan; R7 release. Mỗi phase có gate và kết quả thực tế, không tuyên bố xong chỉ vì đã viết code. Bước ngay tiếp theo: reference board rồng 1467 + 3 camera close-up + chẩn đoán artefact mái xa, sau đó thay module rồng.
