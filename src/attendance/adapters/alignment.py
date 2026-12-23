import cv2
import numpy as np

FACE_SIZE = 112

# Standard ArcFace five-point template: eyes, nose, mouth corners (image left first).
TEMPLATE = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


def alignment_matrix(landmarks: np.ndarray) -> np.ndarray:
    """Least-squares similarity transform (2x3) from image landmarks to the template."""
    x, y = landmarks[:, 0], landmarks[:, 1]
    ones, zeros = np.ones(5), np.zeros(5)
    # x' = a*x - b*y + tx ; y' = b*x + a*y + ty
    a = np.concatenate(
        [np.stack([x, -y, ones, zeros], axis=1), np.stack([y, x, zeros, ones], axis=1)]
    )
    b = np.concatenate([TEMPLATE[:, 0], TEMPLATE[:, 1]])
    (p, q, tx, ty), *_ = np.linalg.lstsq(a, b, rcond=None)
    return np.array([[p, -q, tx], [q, p, ty]], dtype=np.float64)


def align(image: np.ndarray, landmarks: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return the 112x112 crop and the landmarks inside it."""
    matrix = alignment_matrix(landmarks)
    crop = cv2.warpAffine(image, matrix, (FACE_SIZE, FACE_SIZE), flags=cv2.INTER_LINEAR)
    moved = cv2.transform(landmarks.reshape(1, 5, 2).astype(np.float64), matrix)[0]
    return crop, moved
