# 0001. So khớp 1:1 bằng AdaFace ViT-B KP-RPE, chạy CPU

Ngày: 2026-12-23
Trạng thái: Đã chấp nhận

## Bối cảnh

Khoảng 1.000 nhân viên chấm công bằng điện thoại cá nhân. Phải nhận ra cùng một người khi trang điểm, đeo kính, đeo khẩu trang. Chưa có ảnh nhân viên để đo.

## Quyết định

1. **So khớp 1:1.** Token cho biết đó là ai, ảnh chỉ xác nhận đúng người. Không tìm một mặt trong 1.000 người.
2. **AdaFace ViT-B KP-RPE (WebFace12M)**, chuyển sang ONNX, chạy bằng ONNX Runtime trên CPU.
3. **Mỗi ảnh đăng ký tạo hai mẫu:** mẫu thường và mẫu có khẩu trang giả lập, mỗi loại một ngưỡng.
4. **Chưa finetune.** Bộ ảnh công khai duy nhất tìm được gán nhầm nhiều người và là ảnh sân khấu, không giống ảnh tự chụp.

## Kết quả đo

Bộ [face-celeb-vietnamese](https://huggingface.co/datasets/fptudsc/face-celeb-vietnamese), 222 người, có cả nghệ sĩ nước ngoài. Ngưỡng chọn trên 111 người, kết quả tính trên 111 người còn lại: 444 cặp cùng người và 48.840 cặp khác người mỗi điều kiện. Kính và khẩu trang là vẽ thêm.

Tỷ lệ nhận đúng (tỷ lệ nhận nhầm):

| Điều kiện | KP-RPE | LVFace-B |
|---|---|---|
| Ảnh gốc, nhiều trang điểm | 92,3% (0,08%) | 91,0% (0,10%) |
| Kính trong | 88,5% (0,08%) | 83,3% (0,09%) |
| Kính râm | 81,1% (0,07%) | 72,1% (0,10%) |
| Khẩu trang | 75,2% (0,21%) | 67,1% (0,29%) |
| Khẩu trang và kính trong | 37,8% (0,14%) | 21,6% (0,13%) |

Với KP-RPE, nếu bỏ mẫu khẩu trang giả lập thì tỷ lệ nhận đúng khi đeo khẩu trang giảm từ 75,2% xuống 62,6%.

Cách đọc các số này:

- Dùng để so sánh hai model, không phải dự báo cho nhân viên thật.
- Bộ ảnh có thư mục chứa nhiều người khác nhau, ảnh em bé, ảnh nghiêng hẳn. Điều này kéo tỷ lệ nhận đúng xuống.
- Khẩu trang vẽ thêm dễ hơn khẩu trang thật. Điều này đẩy tỷ lệ lên.
- Không tách riêng được ảnh hưởng của trang điểm, vì không có cặp ảnh có và không trang điểm.

## Phương án đã cân nhắc

- **LVFace-B:** nhanh hơn khoảng 2,5 lần nhưng thua ở cả năm điều kiện; README ghi trọng số chỉ cho nghiên cứu.
- **InsightFace `buffalo_l`:** trọng số chỉ cho nghiên cứu phi thương mại; điểm công bố của nhóm Đông Á thấp (74,96).
- **Tìm 1:N với pgvector:** cần cho máy chấm công chung, không cần khi mỗi người có token.

## Hệ quả

- Triển khai đơn giản, không cần GPU. Mỗi lần chấm công mất khoảng 0,3 giây khi máy phát triển rảnh, đến 1 giây khi máy tải cao.
- **Giấy phép chưa rõ:** trang model yêu cầu tuân theo giấy phép của bộ dữ liệu WebFace, nội dung chưa đọc được. Cần xác nhận trước khi dùng thật, kể cả nội bộ.
- Ngưỡng 0,35 và 0,40 phải đo lại bằng ảnh nhân viên thật.
- Vừa khẩu trang vừa kính thì phần lớn bị từ chối. Ứng dụng nên hướng dẫn bỏ kính hoặc kéo khẩu trang xuống.
