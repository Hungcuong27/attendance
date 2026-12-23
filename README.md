# Attendance

API chấm công bằng khuôn mặt qua điện thoại cá nhân cho nhân viên nội bộ

- Yêu cầu nghiệp vụ: [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md)
- Thiết kế hệ thống: [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md)
- Quyết định kiến trúc: [docs/adr/](docs/adr/)

## Cài đặt

Cần Python >= 3.12.

Với [uv](https://docs.astral.sh/uv/):

```bash
uv sync --extra dev
```

Hoặc với pip:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

Tạo file cấu hình rồi điền giá trị thật (không commit file này):

```bash
cp .env.example .env             # Windows: copy .env.example .env
```

Đặt file model vào `models/` theo [models/README.md](models/README.md).

## Chạy

Kích hoạt `.venv`, sau đó:

```bash
docker compose up -d db    # bật PostgreSQL trên máy local
alembic upgrade head       # tạo hoặc cập nhật bảng
uvicorn --factory attendance.main:create_app --reload
```

Trang web để thử: <http://localhost:8000/> (tắt khi `APP_ENV=production`). Tài liệu API: <http://localhost:8000/docs>. PostgreSQL của project dùng cổng 5434.

## Đo model và chọn ngưỡng

Mỗi người một thư mục tên là số, ít nhất 9 ảnh `.jpg`. Với ảnh nhân viên thật, đặt ngoài git (thư mục `data/` đã được bỏ qua).

```bash
uv sync --extra dev --extra eval
python scripts/fetch_public_eval_data.py      # ảnh công khai, chỉ để đo
python -m attendance.evaluation.benchmark --data data/eval --model models/adaface_kprpe_b.onnx
```

Chép `threshold_plain` và `threshold_masked` vào `MATCH_THRESHOLD` và `MATCH_THRESHOLD_MASKED`. Lệnh này mất vài phút.

## Kiểm tra

```bash
pytest
ruff check .
ruff format .
```

## Cấu trúc

| Đường dẫn | Vai trò |
|---|---|
| `src/attendance/domain/` | Thực thể và quy tắc nghiệp vụ, không phụ thuộc framework |
| `src/attendance/services/` | Use case, điều phối domain và adapter |
| `src/attendance/adapters/` | Kết nối ra ngoài: database, API bên thứ ba, file |
| `src/attendance/config.py` | Nơi duy nhất đọc biến môi trường |
| `src/attendance/evaluation/` | Đo model và chọn ngưỡng |
| `tests/` | `unit/` không chạm I/O, `integration/` kiểm tra các phần ghép nối |
