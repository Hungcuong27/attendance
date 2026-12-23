"""Thin wrappers around the ONNX models: detection, recognition, liveness."""

import threading
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from attendance.adapters.alignment import FACE_SIZE, align


@dataclass(frozen=True)
class DetectedFace:
    box: np.ndarray  # x, y, width, height
    landmarks: np.ndarray  # 5x2, image left first
    score: float

    @property
    def area(self) -> float:
        return float(self.box[2] * self.box[3])


def _session(path: Path, threads: int) -> ort.InferenceSession:
    if not path.is_file():
        raise FileNotFoundError(f"Thiếu model {path}, xem models/README.md")
    options = ort.SessionOptions()
    options.intra_op_num_threads = threads
    return ort.InferenceSession(str(path), options, providers=["CPUExecutionProvider"])


class FaceDetector:
    """YuNet. The OpenCV object keeps per-image state, hence the lock."""

    MAX_SIDE = 640

    def __init__(self, path: Path, min_score: float = 0.7):
        if not path.is_file():
            raise FileNotFoundError(f"Thiếu model {path}, xem models/README.md")
        self._net = cv2.FaceDetectorYN.create(str(path), "", (320, 320), min_score)
        self._lock = threading.Lock()

    def detect(self, image: np.ndarray) -> list[DetectedFace]:
        height, width = image.shape[:2]
        scale = min(1.0, self.MAX_SIDE / max(height, width))
        small = cv2.resize(image, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        with self._lock:
            self._net.setInputSize((small.shape[1], small.shape[0]))
            _, rows = self._net.detect(small)
        faces = [
            DetectedFace(r[:4] / scale, r[4:14].reshape(5, 2) / scale, float(r[14]))
            for r in (rows if rows is not None else [])
        ]
        return sorted(faces, key=lambda f: f.area, reverse=True)


class FaceRecognizer:
    """Any 112x112 RGB embedding model; passes landmarks when the model asks for them."""

    def __init__(self, path: Path, threads: int = 4):
        self._session = _session(path, threads)
        self._inputs = [i.name for i in self._session.get_inputs()]

    def embed(self, image: np.ndarray, face: DetectedFace) -> np.ndarray:
        crop, landmarks = align(image, face.landmarks)
        tensor = (crop[:, :, ::-1].astype(np.float32) / 127.5 - 1).transpose(2, 0, 1)[None]
        feed = {self._inputs[0]: tensor}
        if len(self._inputs) > 1:
            feed[self._inputs[1]] = (landmarks / FACE_SIZE).astype(np.float32)[None]
        vector = self._session.run(None, feed)[0][0]
        return (vector / np.linalg.norm(vector)).astype(np.float32)


class LivenessDetector:
    """Averages the two MiniFASNet models, as the original project does."""

    def __init__(self, v2_path: Path, v1se_path: Path, threads: int = 2):
        self._models = [(_session(v2_path, threads), 2.7), (_session(v1se_path, threads), 4.0)]

    def real_probability(self, image: np.ndarray, face: DetectedFace) -> float:
        total = 0.0
        for session, scale in self._models:
            crop = self._crop(image, face.box, scale).astype(np.float32)
            logits = session.run(
                None, {session.get_inputs()[0].name: crop.transpose(2, 0, 1)[None]}
            )
            exp = np.exp(logits[0][0] - logits[0][0].max())
            total += float(exp[1] / exp.sum())  # class 1 is a live face
        return total / len(self._models)

    @staticmethod
    def _crop(image: np.ndarray, box: np.ndarray, scale: float) -> np.ndarray:
        height, width = image.shape[:2]
        x, y, w, h = box
        scale = min((height - 1) / h, (width - 1) / w, scale)
        half_w, half_h = w * scale / 2, h * scale / 2
        # Shift the window back inside the image instead of shrinking it.
        cx = min(max(x + w / 2, half_w), width - 1 - half_w)
        cy = min(max(y + h / 2, half_h), height - 1 - half_h)
        x1, y1 = max(0, int(cx - half_w)), max(0, int(cy - half_h))
        return cv2.resize(image[y1 : int(cy + half_h) + 1, x1 : int(cx + half_w) + 1], (80, 80))
