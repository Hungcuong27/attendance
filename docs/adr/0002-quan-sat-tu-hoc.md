# 0002. Tự bổ sung mẫu khuôn mặt, chạy ở chế độ quan sát

Ngày: 2026-12-23
Trạng thái: Đã chấp nhận

## Bối cảnh

Mong muốn càng chấm công thì nhận diện càng tốt. Rủi ro là học nhầm mặt người khác.

## Quyết định

Lưu vector của những lần chấm đủ tin cậy (BR-7) và ghi lại chúng sẽ thay đổi kết quả nào, nhưng **chưa dùng để chấm công**. Chưa có chế độ bật thật; làm sau khi xem số liệu quan sát.

## Kết quả mô phỏng

Lệnh `python -m attendance.evaluation.learning`, 220 người trong bộ ảnh công khai. Mỗi người đăng ký 3 ảnh, 5 ảnh cuối (1.100 ảnh) dùng để kiểm tra. Ngưỡng học 0,5 và độ giống tối đa 0,8.

| | Nhận đúng | Nhận nhầm |
|---|---|---|
| Chưa tự học | 91,8% | 0,056% |
| Tự học, giữ ngưỡng chấm 0,35 | 93,1% | 0,096% |
| Tự học, nâng ngưỡng chấm lên khoảng 0,376 | 92,7% | 0,056% |

- Lợi ích khi giữ nguyên tỷ lệ nhận nhầm chỉ khoảng 0,9 điểm, có thể do nhiễu.
- Ảnh người khác đạt mức được học: 119 trên 576.189 (0,02%). Một phần có thể do bộ ảnh gán nhầm người.
- Mô phỏng không tính điểm chống giả mạo và không có khẩu trang.
- Ảnh nghệ sĩ không có cảnh cùng một người chấm hằng ngày, nên kết quả với nhân viên thật có thể khác.

## Hệ quả

- Nếu bật thật thì phải nâng ngưỡng chấm công cùng lúc, nếu không tỷ lệ nhận nhầm tăng gần gấp đôi.
- Ca đeo khẩu trang ít khi đủ điểm để học. Phần này cần cách khác.
- Lưu thêm vector khuôn mặt, nên nội dung xin đồng ý phải nêu cả việc này.
- Khi đủ 10 mẫu thì ngừng học, chưa thay mẫu cũ.
