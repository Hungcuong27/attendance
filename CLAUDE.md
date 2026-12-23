# Attendance

API chấm công bằng khuôn mặt qua điện thoại cá nhân cho nhân viên nội bộ

Đọc `docs/REQUIREMENTS.md` và `docs/SYSTEM_DESIGN.md` trước khi thêm tính năng.

## Lệnh

Dùng Python trong `.venv` của project, không dùng Python hệ thống.

- Chạy: `uvicorn --factory attendance.main:create_app --reload`
- Test: `pytest`
- Lint và format: `ruff check . && ruff format .`

## Quy ước

- `domain/` không import từ `services/`, `adapters/` hay framework.
- `services/` nhận adapter qua tham số, nhờ vậy test được mà không cần dịch vụ thật.
- Chỉ `config.py` đọc biến môi trường. Thêm biến mới thì cập nhật cả `.env.example`.
- Không đọc, in hay commit `.env`.
- Thêm thư viện bằng cách sửa `pyproject.toml` rồi cài lại vào `.venv`.
- Thay đổi kiến trúc thì thêm một file trong `docs/adr/`.
- Đổi model hoặc `alignment.py` thì phải chạy lại `attendance.evaluation.benchmark`, cập nhật ngưỡng và đăng ký lại khuôn mặt.
- Không lưu ảnh khuôn mặt, không ghi ảnh hay vector vào log.
