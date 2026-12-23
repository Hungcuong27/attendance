"""Business rules. Pure functions, no I/O."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import asin, cos, radians, sin, sqrt

import numpy as np

from attendance.domain.errors import (
    EnrollmentError,
    FaceMismatchError,
    InaccurateLocationError,
    OutsideWorkplaceError,
    SpoofError,
)

EARTH_RADIUS_M = 6_371_000
MIN_ENROLL_PHOTOS = 3
MAX_ENROLL_PHOTOS = 10


@dataclass(frozen=True)
class Location:
    latitude: float
    longitude: float
    accuracy_m: float


@dataclass(frozen=True)
class Policy:
    workplace_latitude: float
    workplace_longitude: float
    workplace_radius_m: float
    max_gps_error_m: float
    match_threshold: float
    match_threshold_masked: float
    liveness_threshold: float
    duplicate_window: timedelta


@dataclass(frozen=True)
class Templates:
    """Unit-length face vectors of one employee, one row per photo."""

    plain: np.ndarray
    masked: np.ndarray


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance (haversine)."""
    p1, p2 = radians(lat1), radians(lat2)
    a = sin((p2 - p1) / 2) ** 2 + cos(p1) * cos(p2) * sin(radians(lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_M * asin(sqrt(a))


def check_location(location: Location, policy: Policy) -> None:
    """BR-1: GPS must be precise enough and inside the workplace radius."""
    if location.accuracy_m > policy.max_gps_error_m:
        raise InaccurateLocationError("GPS chưa đủ chính xác, hãy ra chỗ thoáng rồi thử lại")
    away = distance_m(
        location.latitude,
        location.longitude,
        policy.workplace_latitude,
        policy.workplace_longitude,
    )
    if away > policy.workplace_radius_m:
        raise OutsideWorkplaceError("Bạn đang ở ngoài khu vực chấm công")


def check_liveness(probability: float, policy: Policy) -> None:
    """BR-2: reject photos of a screen or a print."""
    if probability < policy.liveness_threshold:
        raise SpoofError("Ảnh không giống chụp trực tiếp, hãy chụp lại")


def match_face(probe: np.ndarray, templates: Templates, policy: Policy) -> float:
    """BR-3: accept when the best score of either template kind reaches its own threshold."""
    plain = float((templates.plain @ probe).max())
    masked = float((templates.masked @ probe).max())
    if plain < policy.match_threshold and masked < policy.match_threshold_masked:
        raise FaceMismatchError("Không khớp khuôn mặt đã đăng ký, hãy chụp lại")
    return max(plain, masked)


def is_duplicate(previous: datetime | None, now: datetime, policy: Policy) -> bool:
    """BR-4: check-ins closer than the window count once."""
    return previous is not None and now - previous < policy.duplicate_window


def check_enrollment(plain: np.ndarray, policy: Policy) -> None:
    """BR-5: enough photos, and every photo must match at least one other photo."""
    if not MIN_ENROLL_PHOTOS <= len(plain) <= MAX_ENROLL_PHOTOS:
        raise EnrollmentError(f"Cần từ {MIN_ENROLL_PHOTOS} đến {MAX_ENROLL_PHOTOS} ảnh")
    scores = plain @ plain.T
    np.fill_diagonal(scores, -1)
    strangers = np.flatnonzero(scores.max(axis=1) < policy.match_threshold)
    if len(strangers):
        numbers = ", ".join(str(i + 1) for i in strangers)
        raise EnrollmentError(f"Ảnh số {numbers} không giống các ảnh còn lại")
