# Yêu cầu: Attendance

## Bối cảnh và mục tiêu

Công ty có khoảng 1.000 nhân viên, cần chấm công bằng khuôn mặt chụp từ điện thoại của từng người. Hệ thống phải nhận ra cùng một người khi trang điểm, đeo kính hoặc đeo khẩu trang.

## Người dùng

| Vai trò | Cần làm gì |
|---|---|
| Nhân viên | Chụp ảnh để chấm công, xem lịch sử của mình |
| Quản trị (nhân sự) | Tạo nhân viên, đăng ký và xóa khuôn mặt, xem báo cáo |
| Ứng dụng điện thoại | Gọi API, gửi ảnh và GPS (nằm ngoài project này) |

## Yêu cầu chức năng

| Mã | Mô tả | Tiêu chí nghiệm thu | Ưu tiên |
|---|---|---|---|
| FR-1 | Tạo nhân viên và cấp token | Token chỉ trả về một lần; mã trùng bị từ chối | Cao |
| FR-2 | Đăng ký khuôn mặt từ 3 đến 10 ảnh | Thiếu đồng ý, thiếu ảnh hoặc lẫn ảnh người khác thì bị từ chối | Cao |
| FR-3 | Chấm công bằng ảnh và GPS | Áp dụng đủ BR-1 đến BR-4; bị từ chối thì không ghi công | Cao |
| FR-4 | Xem lịch sử | Nhân viên chỉ thấy của mình; quản trị thấy tất cả | Cao |
| FR-5 | Xóa khuôn mặt | Sau khi xóa không chấm công được nữa | Cao |
| FR-6 | Quan sát việc tự bổ sung mẫu | Ghi lại mẫu sẽ học và các ca sẽ đổi kết quả; kết quả chấm công không đổi | Trung bình |

## Quy tắc nghiệp vụ

- **BR-1:** Chỉ nhận khi ở trong bán kính nơi làm việc và sai số GPS không quá mức cho phép. Ví dụ bán kính 150 m: cách 111 m thì nhận, cách 222 m thì từ chối.
- **BR-2:** Xác suất ảnh chụp trực tiếp phải đạt ngưỡng, nếu không coi là chụp lại màn hình hoặc giấy.
- **BR-3:** Ảnh chỉ so với khuôn mặt của chính người giữ token (1:1). Khớp khi điểm với mẫu thường hoặc mẫu khẩu trang đạt ngưỡng riêng của loại mẫu đó.
- **BR-4:** Hai lần chấm cách nhau dưới 5 phút tính là một, trả về lần đầu. Đúng 5 phút thì tính lần mới.
- **BR-5:** Khi đăng ký, mỗi ảnh phải khớp ít nhất một ảnh khác trong cùng bộ.
- **BR-6:** Giờ chấm công là giờ máy chủ, không dùng giờ điện thoại.
- **BR-7:** Một lần chấm thành công sẽ được học khi đạt cả bốn điều kiện: điểm với ảnh đăng ký gốc từ 0,5; điểm ảnh thật từ 0,9; không giống mẫu nào đã có quá 0,8; chưa đủ 10 mẫu tự học. Mẫu tự học không bao giờ dùng để xét mẫu tiếp theo có được học hay không.

## Yêu cầu phi chức năng

- Dữ liệu khuôn mặt là dữ liệu cá nhân nhạy cảm. Không lưu ảnh, chỉ lưu vector và thời điểm đồng ý.
- Chạy được bằng CPU.

## Ngoài phạm vi

Ứng dụng điện thoại, tính lương, ca làm việc, nghỉ phép.

## Giả định

- Có một nơi làm việc, bán kính 150 m, sai số GPS tối đa 100 m.
- API chỉ ghi các lần chấm. Lần đầu và lần cuối trong ngày có thể hiểu là giờ vào và giờ ra, phần này do hệ thống báo cáo tính.
- Ảnh đăng ký do nhân sự kiểm soát, nên không kiểm tra giả mạo ở bước đăng ký.

## Câu hỏi mở

- Pháp chế đã xác nhận cách xin đồng ý và thời hạn lưu theo Luật 91/2025/QH15 chưa?
- Trọng số model có được phép dùng trong công ty không? Xem ADR 0001.
- Có bao nhiêu địa điểm làm việc? Có ca đêm không?
