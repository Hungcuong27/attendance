from dataclasses import dataclass
from datetime import datetime

from attendance.domain.errors import FaceMismatchError, NotEnrolledError
from attendance.domain.learning import LearningPolicy
from attendance.domain.rules import (
    Location,
    Policy,
    check_liveness,
    check_location,
    is_duplicate,
    match_face,
)
from attendance.services.learning import observe
from attendance.services.ports import CheckIn, FaceAnalyzer, Repository


@dataclass(frozen=True)
class CheckInResult:
    check_in: CheckIn
    duplicate: bool


def check_in(
    employee_id: int,
    photo: bytes,
    location: Location,
    now: datetime,
    *,
    policy: Policy,
    learning: LearningPolicy | None,
    analyzer: FaceAnalyzer,
    repository: Repository,
) -> CheckInResult:
    """FR-3. `now` is server time; the phone clock is never trusted.

    `learning` is None when template learning is off.
    """
    check_location(location, policy)
    templates = repository.get_templates(employee_id, analyzer.model_name)
    if templates is None:
        raise NotEnrolledError("Bạn chưa đăng ký khuôn mặt")
    probe = analyzer.analyze_probe(photo)
    check_liveness(probe.liveness, policy)

    def record(accepted: bool) -> None:
        if learning:
            observe(
                employee_id,
                probe,
                templates,
                accepted,
                now,
                model=analyzer.model_name,
                policy=policy,
                learning=learning,
                repository=repository,
            )

    try:
        score = match_face(probe.embedding, templates, policy)
    except FaceMismatchError:
        record(accepted=False)
        repository.commit()  # the error below would otherwise roll the observation back
        raise

    repository.lock_employee(employee_id)  # two taps at once must not create two rows
    previous = repository.last_check_in(employee_id)
    if previous and is_duplicate(previous.occurred_at, now, policy):
        return CheckInResult(previous, duplicate=True)
    created = repository.add_check_in(
        employee_id, now, location.latitude, location.longitude, score, probe.liveness
    )
    record(accepted=True)
    return CheckInResult(created, duplicate=False)
