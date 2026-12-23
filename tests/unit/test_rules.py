from datetime import UTC, datetime, timedelta

import numpy as np
import pytest

from attendance.domain.errors import (
    EnrollmentError,
    FaceMismatchError,
    InaccurateLocationError,
    OutsideWorkplaceError,
    SpoofError,
)
from attendance.domain.rules import (
    Location,
    Policy,
    Templates,
    check_enrollment,
    check_liveness,
    check_location,
    distance_m,
    is_duplicate,
    match_face,
)

POLICY = Policy(21.0285, 105.8542, 150, 100, 0.3, 0.4, 0.5, timedelta(minutes=5))
NOW = datetime(2026, 1, 5, 1, 0, tzinfo=UTC)


def at_cosine(value: float) -> np.ndarray:
    return np.array([value, np.sqrt(1 - value**2)])


def templates(plain: float, masked: float) -> Templates:
    return Templates(at_cosine(plain)[None], at_cosine(masked)[None])


PROBE = np.array([1.0, 0.0])


def test_distance_of_one_thousandth_degree_latitude():
    assert distance_m(21.0, 105.0, 21.001, 105.0) == pytest.approx(111.2, abs=0.1)


def test_location_inside_radius_is_accepted():
    check_location(Location(21.0295, 105.8542, 20), POLICY)  # about 111 m away


def test_location_outside_radius_is_rejected():
    with pytest.raises(OutsideWorkplaceError):
        check_location(Location(21.0305, 105.8542, 20), POLICY)  # about 222 m away


def test_imprecise_gps_is_rejected():
    with pytest.raises(InaccurateLocationError):
        check_location(Location(21.0285, 105.8542, 101), POLICY)


def test_liveness_threshold():
    check_liveness(0.5, POLICY)
    with pytest.raises(SpoofError):
        check_liveness(0.49, POLICY)


@pytest.mark.parametrize(("plain", "masked"), [(0.31, 0.0), (0.0, 0.41)])
def test_match_through_either_template_kind(plain, masked):
    assert match_face(PROBE, templates(plain, masked), POLICY) == pytest.approx(max(plain, masked))


def test_masked_score_needs_its_own_higher_threshold():
    with pytest.raises(FaceMismatchError):
        match_face(PROBE, templates(0.29, 0.39), POLICY)


@pytest.mark.parametrize(("minutes", "expected"), [(4.9, True), (5, False)])
def test_duplicate_window(minutes, expected):
    assert is_duplicate(NOW - timedelta(minutes=minutes), NOW, POLICY) is expected


def test_first_check_in_is_never_duplicate():
    assert not is_duplicate(None, NOW, POLICY)


def test_enrollment_accepts_consistent_photos():
    check_enrollment(np.stack([at_cosine(c) for c in (1.0, 0.95, 0.9)]), POLICY)


def test_enrollment_names_the_photo_of_someone_else():
    with pytest.raises(EnrollmentError, match="Ảnh số 3"):
        check_enrollment(np.stack([PROBE, at_cosine(0.95), at_cosine(-0.5)]), POLICY)


@pytest.mark.parametrize("count", [0, 2, 11])
def test_enrollment_photo_count(count):
    with pytest.raises(EnrollmentError, match="từ 3 đến 10"):
        check_enrollment(np.tile(PROBE, (count, 1)), POLICY)
