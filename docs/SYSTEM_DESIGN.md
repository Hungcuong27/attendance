# Thiết kế hệ thống: Attendance

## Tổng quan

Một dịch vụ FastAPI chạy model ONNX ngay trong tiến trình, lưu dữ liệu vào PostgreSQL. Không có queue, cache hay dịch vụ GPU vì 1.000 người chấm công vài lần mỗi ngày chưa cần tới.

```mermaid
flowchart LR
  P["Điện thoại nhân viên"] -->|"ảnh, GPS, token"| A["API Attendance"]
  H["Nhân sự"] -->|"X-Admin-Key"| A
  A --> M["Model ONNX (CPU)"]
  A --> D[("PostgreSQL")]
```

## Thành phần

| Thành phần | Trách nhiệm | Module | Yêu cầu |
|---|---|---|---|
| Quy tắc | GPS, chống giả mạo, so khớp, chống trùng | `domain/rules.py` | BR-1 đến BR-5 |
| Đăng ký | Tạo nhân viên, token, mẫu khuôn mặt | `services/enrollment.py` | FR-1, FR-2 |
| Chấm công | Ghép các quy tắc và ghi công | `services/check_in.py` | FR-3, BR-6 |
| Phân tích ảnh | Tìm mặt, tạo vector, kiểm tra ảnh thật | `adapters/face_analyzer.py`, `adapters/face_models.py` | FR-2, FR-3 |
| Khẩu trang giả lập | Tạo mẫu khẩu trang từ ảnh đăng ký | `adapters/occlusion.py` | FR-2 |
| Quan sát tự học | Quyết định sẽ học gì, ghi lại ảnh hưởng | `domain/learning.py`, `services/learning.py` | FR-6, BR-7 |
| Lưu trữ | Nhân viên, mẫu, lịch sử | `adapters/repository.py` | FR-1 đến FR-5 |
| Đo model | So sánh model, chọn ngưỡng | `evaluation/benchmark.py` | BR-3 |

## Luồng chấm công

```mermaid
sequenceDiagram
  participant P as Điện thoại
  participant A as API
  participant M as Model
  participant D as PostgreSQL
  P->>A: POST /me/attendance
  A->>D: tìm nhân viên theo hash của token
  A->>A: kiểm tra GPS
  A->>D: lấy mẫu của đúng người đó
  A->>M: tìm mặt, vector, xác suất ảnh thật
  alt không đạt một quy tắc
    A-->>P: 422 kèm code, không ghi công
  else đạt
    A->>D: khóa dòng nhân viên, xem lần chấm gần nhất
    A->>D: ghi mới, hoặc trả lần cũ nếu dưới 5 phút
    A-->>P: 200
  end
```

## Mô hình dữ liệu

```mermaid
erDiagram
  employees ||--o{ face_templates : "có"
  employees ||--o{ check_ins : "có"
  employees { int id PK
    string code UK
    string name
    string token_hash UK
    datetime consent_at }
  face_templates { int id PK
    int employee_id FK
    string model
    bytes plain
    bytes masked }
  check_ins { int id PK
    int employee_id FK
    datetime occurred_at
    float latitude
    float longitude
    float score
    float liveness }
```

Hai bảng phục vụ quan sát tự học: `learned_templates` (vector sẽ học) và `learning_observations` (kết quả từng lần, kể cả lần bị từ chối vì không khớp mặt). Đăng ký lại hoặc xóa khuôn mặt thì vector tự học cũng bị xóa.

Mỗi mẫu ghi tên model đã tạo ra nó. Đổi model thì mẫu cũ không được dùng, nhân viên phải đăng ký lại.

## Giao diện

| Endpoint | Xác thực | Việc |
|---|---|---|
| `POST /admin/employees` | `X-Admin-Key` | Tạo nhân viên, nhận token |
| `PUT /admin/employees/{id}/faces` | `X-Admin-Key` | Đăng ký hoặc thay ảnh (`photos`, `consent`) |
| `DELETE /admin/employees/{id}/faces` | `X-Admin-Key` | Xóa dữ liệu khuôn mặt |
| `GET /admin/attendance?start&end` | `X-Admin-Key` | Báo cáo |
| `GET /admin/learning?start&end` | `X-Admin-Key` | Báo cáo quan sát tự học |
| `DELETE /admin/employees/{id}/learned` | `X-Admin-Key` | Xóa mẫu tự học, giữ ảnh đăng ký gốc |
| `POST /me/attendance` | Bearer token | Chấm công (`photo`, `latitude`, `longitude`, `accuracy_m`) |
| `GET /me/attendance?start&end` | Bearer token | Lịch sử cá nhân |

Tài liệu tương tác ở `/docs`.

## Xử lý lỗi

- Vi phạm quy tắc trả `{"code", "detail"}`. Ứng dụng dựa vào `code` (ví dụ `no_face`, `face_mismatch`), không dựa vào câu chữ.
- Bấm nhiều lần cùng lúc: khóa dòng nhân viên nên chỉ ghi một lần.
- Commit diễn ra trước khi trả lời, nên ghi thất bại thì điện thoại nhận lỗi 500.
- Thiếu file model: yêu cầu đầu tiên cần tới model sẽ lỗi và nêu đường dẫn thiếu.

## Cấu hình và bảo mật

- Biến môi trường ở `.env.example`. Khóa quản trị ít nhất 16 ký tự.
- Token chỉ lưu dạng hash. Ảnh không được lưu và không ghi vào log.
- Phải đặt sau HTTPS, vì ảnh và token đi qua mạng.

## Triển khai và vận hành

`docker compose up` chạy API và PostgreSQL. Thư mục `models/` được gắn vào container, không nằm trong image. Log ghi mã nhân viên nội bộ và lý do mỗi lần bị từ chối.

## Rủi ro và hướng mở rộng

- **GPS giả:** điện thoại có thể gửi tọa độ giả. Nếu đây là vấn đề thật, thêm kiểm tra thiết bị (Play Integrity, App Attest) hoặc Wi-Fi công ty.
- **Giả mạo tinh vi:** model hiện tại chỉ xem một ảnh. Bước tiếp theo là yêu cầu quay đầu hoặc chớp mắt trong ứng dụng.
- **Nhiều địa điểm:** chuyển tọa độ từ `.env` sang bảng `workplaces`.
- **Mất điện thoại:** chưa có chức năng cấp lại token.
