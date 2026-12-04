# Đông Kinh 1490 / DongKinh1490
Dự án phục dựng 3D độc lập, tách từ IsoForge. Phạm vi hiện tại là quần thể cung đình trung tâm và một phần ngoại cảnh giả định, không phải bản đo toàn kinh đô.
## Chạy
PowerShell:
```powershell
cd D:\code\DongKinh1490
python build.py --verify-only
python build.py --diagnose
python build.py --smoke
python build.py --width 1600 --height 900
```
Blender mặc định D:\blender.exe; truyền --blender nếu khác. Không cần cài Python package ngoài stdlib; bpy chạy trong Blender. Smoke không ghi đè output. Render đầy đủ kiểm tra rồi thay thế sáu file canonical.
## Cấu trúc
- blender/: procedural geometry và scene
- data/master_plan.json: quy hoạch nguồn
- docs/: roadmap, nguồn lịch sử, baseline, provenance
- tests/: kiểm định scene
- output/final/scenes/thang_long_imperial_citadel/: Blender và 3 render canonical
- work/: thư mục tạm, bỏ qua bởi Git
Đọc docs/ROADMAP.md trước khi triển khai. Không sửa ngược IsoForge. Không commit output/work vào Git. Dự án gốc là baseline lưu giữ, không còn là nơi phát triển scene mới.

## Ghi chú
- output/final/.../ chứa bản sao master_plan.json và historical_references.md có chủ đích (để file .blend và verify tự chứa); nguồn chính là data/ và docs/.
- Nguồn tư liệu và trạng thái kiểm chứng: docs/evidence_registry.json. Kích thước thềm rồng chưa được xác minh bằng nguồn chính thức.
- Giấy phép: MIT (xem LICENSE).
