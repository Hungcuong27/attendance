import logging
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, File, Form, Query, UploadFile
from pydantic import AwareDatetime

from attendance.api.dependencies import (
    AnalyzerDep,
    EmployeeDep,
    LearningDep,
    PolicyDep,
    RepositoryDep,
    read_photo,
)
from attendance.api.schemas import CheckInOut
from attendance.domain.errors import DomainError
from attendance.domain.rules import Location
from attendance.services.check_in import check_in

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/me", tags=["me"])


@router.post("/attendance")
def create(
    employee: EmployeeDep,
    photo: Annotated[UploadFile, File()],
    latitude: Annotated[float, Form(ge=-90, le=90)],
    longitude: Annotated[float, Form(ge=-180, le=180)],
    accuracy_m: Annotated[float, Form(ge=0, allow_inf_nan=False)],
    policy: PolicyDep,
    learning: LearningDep,
    analyzer: AnalyzerDep,
    repository: RepositoryDep,
) -> CheckInOut:
    try:
        result = check_in(
            employee.id,
            read_photo(photo),
            Location(latitude, longitude, accuracy_m),
            datetime.now(UTC),
            policy=policy,
            learning=learning,
            analyzer=analyzer,
            repository=repository,
        )
    except DomainError as exc:
        logger.warning("check-in rejected employee_id=%s code=%s", employee.id, exc.code)
        raise
    c = result.check_in
    return CheckInOut(
        id=c.id,
        employee_code=c.employee_code,
        occurred_at=c.occurred_at,
        score=c.score,
        duplicate=result.duplicate,
    )


@router.get("/attendance")
def history(
    employee: EmployeeDep,
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
    repository: RepositoryDep,
) -> list[CheckInOut]:
    return [
        CheckInOut(id=c.id, employee_code=c.employee_code, occurred_at=c.occurred_at, score=c.score)
        for c in repository.list_check_ins(start, end, employee.id)
    ]
