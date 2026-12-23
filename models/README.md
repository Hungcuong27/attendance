# Model

File `.onnx` không đưa vào git. Chép từ máy đã có, hoặc tải lại theo bảng.

| File | Nguồn | Giấy phép |
|---|---|---|
| `yunet.onnx` | [OpenCV Zoo, YuNet 2023mar](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | MIT |
| `adaface_kprpe_b.onnx` | [CVLFace KP-RPE WebFace12M](https://huggingface.co/minchul/cvlface_adaface_vit_base_kprpe_webface12m), chuyển bằng `scripts/export_kprpe.py` | Code MIT; trọng số yêu cầu tuân theo giấy phép của bộ dữ liệu huấn luyện |
| `minifasnet_v2.onnx`, `minifasnet_v1se.onnx` | [Bản ONNX của yakhyo](https://github.com/yakhyo/face-anti-spoofing/releases/tag/weights), gốc [Silent-Face-Anti-Spoofing](https://github.com/minivision-ai/Silent-Face-Anti-Spoofing) | Apache-2.0 |

SHA-256:

```text
fb47d82e71fff548661127ced913e68735bd37184261de7f81c7acfc8123ca0f  adaface_kprpe_b.onnx
ebab7f90c7833fbccd46d3a555410e78d969db5438e169b6524be444862b3676  minifasnet_v1se.onnx
b32929adc2d9c34b9486f8c4c7bc97c1b69bc0ea9befefc380e4faae4e463907  minifasnet_v2.onnx
8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4  yunet.onnx
```
