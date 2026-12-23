from pathlib import Path

import cv2
import numpy as np

from attendance.adapters.face_models import (
    DetectedFace,
    FaceDetector,
    FaceRecognizer,
    LivenessDetector,
)
from attendance.adapters.occlusion import add_mask
from attendance.domain.errors import (
    InvalidImageError,
    LowQualityError,
    MultipleFacesError,
    NoFaceError,
)
from attendance.services.ports import EnrollmentPhoto, Probe

MIN_FACE_PX = 100
BYSTANDER_RATIO = 0.4  # a second face smaller than this share of the main one is ignored


class OnnxFaceAnalyzer:
    def __init__(self, models_dir: Path, recognizer_file: str):
        self.model_name = recognizer_file
        self._detector = FaceDetector(models_dir / "yunet.onnx")
        self._recognizer = FaceRecognizer(models_dir / recognizer_file)
        self._liveness = LivenessDetector(
            models_dir / "minifasnet_v2.onnx", models_dir / "minifasnet_v1se.onnx"
        )

    def analyze_probe(self, photo: bytes) -> Probe:
        image, face = self._single_face(photo)
        return Probe(
            self._recognizer.embed(image, face), self._liveness.real_probability(image, face)
        )

    def analyze_enrollment(self, photo: bytes) -> EnrollmentPhoto:
        image, face = self._single_face(photo)
        masked = add_mask(image, face.landmarks)
        return EnrollmentPhoto(
            self._recognizer.embed(image, face), self._recognizer.embed(masked, face)
        )

    def _single_face(self, photo: bytes) -> tuple[np.ndarray, DetectedFace]:
        # IMREAD_COLOR also applies the EXIF rotation that phones write.
        data = np.frombuffer(photo, np.uint8)
        image = cv2.imdecode(data, cv2.IMREAD_COLOR) if len(data) else None
        if image is None:
            raise InvalidImageError("File không phải ảnh hợp lệ")
        faces = self._detector.detect(image)
        if not faces:
            raise NoFaceError("Không thấy khuôn mặt trong ảnh")
        if len(faces) > 1 and faces[1].area > BYSTANDER_RATIO * faces[0].area:
            raise MultipleFacesError("Ảnh có nhiều hơn một khuôn mặt")
        if min(faces[0].box[2:]) < MIN_FACE_PX:
            raise LowQualityError("Khuôn mặt quá nhỏ, hãy đưa điện thoại lại gần")
        return image, faces[0]
