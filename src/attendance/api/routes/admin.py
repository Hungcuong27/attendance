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
from attendance.api.schemas import CheckInOut, EmployeeCreated, EmployeeIn, Enrolled
from attendance.domain.errors import EnrollmentError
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
