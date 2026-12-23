"""Draws synthetic masks and glasses on a face, positioned by the five landmarks.

Used in production to derive a masked template from every enrolment photo, and by the
evaluation to build test conditions. Synthetic masks are easier than real ones.
"""

import cv2
import numpy as np

from attendance.adapters.alignment import alignment_matrix

Color = tuple[int, int, int]

SURGICAL_BLUE: Color = (214, 178, 142)


def _draw(image: np.ndarray, landmarks: np.ndarray, polygon: np.ndarray, color: Color) -> None:
    """Fill a polygon given in aligned 112x112 coordinates, in place."""
    to_image = cv2.invertAffineTransform(alignment_matrix(landmarks))
    points = cv2.transform(polygon.reshape(1, -1, 2).astype(np.float32), to_image)
    cv2.fillPoly(image, [np.round(points).astype(np.int32)], color, cv2.LINE_AA)


def add_mask(
    image: np.ndarray, landmarks: np.ndarray, color: Color = SURGICAL_BLUE, top: float = 60
) -> np.ndarray:
    """`top` is the nose-bridge height in aligned coordinates (eyes are at 52, nose at 72)."""
    out = image.copy()
    polygon = np.array(
        [[56, top], [78, top + 8], [102, top + 6], [100, 92], [80, 114], [56, 120]]
        + [[32, 114], [12, 92], [10, top + 6], [34, top + 8]]
    )
    _draw(out, landmarks, polygon, color)
    return out


def add_glasses(image: np.ndarray, landmarks: np.ndarray, dark: bool) -> np.ndarray:
    out = image.copy()
    frame: Color = (25, 25, 25)
    for cx in (38.3, 73.5):
        outer = cv2.ellipse2Poly((round(cx), 53), (16, 12), 0, 0, 360, 10)
        if dark:
            _draw(out, landmarks, outer, frame)
            continue
        lens = image.copy()
        ring = image.copy()
        _draw(ring, landmarks, outer, frame)
        _draw(
            lens, landmarks, cv2.ellipse2Poly((round(cx), 53), (14, 10), 0, 0, 360, 10), (0, 0, 0)
        )
        inside = (lens == 0).all(axis=2) & ~(image == 0).all(axis=2)
        ring[inside] = image[inside]
        changed = (ring != image).any(axis=2)
        out[changed] = ring[changed]
    _draw(out, landmarks, np.array([[53, 50], [59, 50], [59, 53], [53, 53]]), frame)
    return out
