# Chạy bài Day 26

Mở terminal tại thư mục repo. Môi trường `.venv` đã được cài trên máy hiện tại.

```bash
source .venv/bin/activate
pytest -q
python src/run.py status
python submission/verify_reports.py
```

Production hiện là v2. Các report, audit và log trong `submission/` được sinh từ lần chạy ngày 12/12/2026. Báo cáo ở [2A202603867_NguyenDinhMinh.md](report/individual/2A202603867_NguyenDinhMinh.md).

Muốn chạy lại toàn bộ luồng init → gate → promote → hotfix → override → rollback trong thư mục tạm riêng:

```bash
python submission/reproduce.py
```

Script in đường dẫn thư mục kết quả khi chạy xong. Không làm thay đổi production của repo hiện tại.

## Kết nối dịch vụ

Langfuse EU và Gemini đã kết nối thành công. Bốn ví dụ ADK và 290 trace ticket đã được xác nhận trên dịch vụ. Năm dòng audit cuối là lượt phát hành có tracing bật, kết thúc ở v2. Muốn chạy lại, dùng các lệnh dưới đây; `.env` được Git bỏ qua:

```bash
python src/part1_adk_tracing.py
python src/run.py eval --bundle release/bundles/v1.yaml --out submission/reports/traced-v1.json
python src/run.py eval --bundle release/bundles/v2.yaml --out submission/reports/traced-v2.json
python src/run.py eval --bundle release/bundles/v3-hotfix.yaml --out submission/reports/traced-hotfix.json
```

Chụp bốn trace CP1, hai lỗi priority của baseline, hai lỗi JSON hotfix, ảnh lọc version và so sánh cùng ticket giữa v1/v2. Ghi trace id thực tế vào báo cáo.

GitHub Actions đã bật. PR #1 từ `minhnd` vào `main` có check xanh và đã merge. PR #2 từ `minhnd-hotfix` vào `main` có check đỏ đúng do JSON hợp lệ và score drop vi phạm policy; giữ chưa merge. Ảnh và log được lưu trong `submission/evidence/`. Báo cáo, audit và các bằng chứng bổ sung cần được commit/push trước khi nộp.

Lưu ý: `release` dùng action blocked/paused để thể hiện bị chặn nhưng CLI vẫn có thể trả exit code 0. Trong CI phải dùng `ci` hoặc `gate`, vì hai lệnh này trả 1 cho FAIL và 2 cho INCONCLUSIVE.

Kiểm tra lại dữ liệu trên Langfuse:

```bash
python submission/check_langfuse.py
```

Bằng chứng xác nhận nằm trong `submission/evidence/langfuse-confirmed.json`.
