from collections import Counter
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from pydantic import AwareDatetime

from attendance.api.dependencies import (
    AnalyzerDep,
    PolicyDep,
    RepositoryDep,
    read_photo,
    require_admin,
)
from attendance.api.schemas import (
    CheckInOut,
    EmployeeCreated,
    EmployeeIn,
    Enrolled,
    LearningReport,
    ObservationOut,
)
from attendance.domain.errors import EnrollmentError
from attendance.domain.learning import LearningOutcome
from attendance.domain.rules import MAX_ENROLL_PHOTOS
from attendance.services.enrollment import create_employee, enroll_faces

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


@router.post("/employees", status_code=201)
def add_employee(body: EmployeeIn, repository: RepositoryDep) -> EmployeeCreated:
    employee, token = create_employee(body.code, body.name, repository=repository)
    return EmployeeCreated(id=employee.id, code=employee.code, name=employee.name, token=token)


@router.put("/employees/{employee_id}/faces")
def enroll(
    employee_id: int,
    photos: Annotated[list[UploadFile], File()],
    consent: Annotated[bool, Form()],
    policy: PolicyDep,
    analyzer: AnalyzerDep,
    repository: RepositoryDep,
) -> Enrolled:
    if len(photos) > MAX_ENROLL_PHOTOS:  # before spending CPU on each photo
        raise EnrollmentError(f"Tối đa {MAX_ENROLL_PHOTOS} ảnh")
    count = enroll_faces(
        employee_id,
        [read_photo(p) for p in photos],
        consent,
        datetime.now(UTC),
        policy=policy,
        analyzer=analyzer,
        repository=repository,
    )
    return Enrolled(photos=count)


@router.delete("/employees/{employee_id}/faces", status_code=204)
def forget_faces(employee_id: int, repository: RepositoryDep) -> None:
    repository.delete_templates(employee_id)


@router.get("/attendance")
def report(
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
    repository: RepositoryDep,
) -> list[CheckInOut]:
    return [
        CheckInOut(id=c.id, employee_code=c.employee_code, occurred_at=c.occurred_at, score=c.score)
        for c in repository.list_check_ins(start, end)
    ]


@router.get("/learning")
def learning_report(
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
    repository: RepositoryDep,
) -> LearningReport:
    rows = repository.list_observations(start, end)
    rejected, learn = LearningOutcome.REJECTED, LearningOutcome.LEARN
    return LearningReport(
        counts=Counter(r.outcome for r in rows),
        learned=[ObservationOut(**asdict(r)) for r in rows if r.outcome is learn],
        newly_accepted=[
            ObservationOut(**asdict(r)) for r in rows if r.outcome is rejected and r.would_accept
        ],
    )


@router.delete("/employees/{employee_id}/learned", status_code=204)
def forget_learned(employee_id: int, repository: RepositoryDep) -> None:
    repository.delete_learned(employee_id)
