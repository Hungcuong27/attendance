from datetime import UTC, datetime

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from attendance.adapters.tables import CheckInRow, EmployeeRow, FaceTemplateRow
from attendance.domain.errors import EmployeeExistsError, EmployeeNotFoundError
from attendance.domain.rules import Templates
from attendance.services.ports import CheckIn, Employee


def _to_check_in(row: CheckInRow, code: str) -> CheckIn:
    at = row.occurred_at if row.occurred_at.tzinfo else row.occurred_at.replace(tzinfo=UTC)
    return CheckIn(row.id, code, at, row.score, row.liveness)


class SqlRepository:
    def __init__(self, session: Session):
        self._db = session

    def _row(self, employee_id: int) -> EmployeeRow:
        row = self._db.get(EmployeeRow, employee_id)
        if row is None:
            raise EmployeeNotFoundError("Không tìm thấy nhân viên")
        return row

    def add_employee(self, code: str, name: str, token_hash: str) -> Employee:
        row = EmployeeRow(code=code, name=name, token_hash=token_hash)
        self._db.add(row)
        try:
            self._db.flush()
        except IntegrityError as exc:
            raise EmployeeExistsError(f"Mã nhân viên {code} đã tồn tại") from exc
        return Employee(row.id, row.code, row.name)

    def get_employee(self, employee_id: int) -> Employee:
        row = self._row(employee_id)
        return Employee(row.id, row.code, row.name)

    def find_by_token_hash(self, token_hash: str) -> Employee | None:
        row = self._db.scalar(select(EmployeeRow).where(EmployeeRow.token_hash == token_hash))
        return Employee(row.id, row.code, row.name) if row else None

    def replace_templates(
        self, employee_id: int, templates: Templates, model: str, consent_at: datetime
    ) -> None:
        self.delete_templates(employee_id)
        self._row(employee_id).consent_at = consent_at
        self._db.add_all(
            FaceTemplateRow(
                employee_id=employee_id,
                model=model,
                plain=plain.astype("<f4").tobytes(),
                masked=masked.astype("<f4").tobytes(),
            )
            for plain, masked in zip(templates.plain, templates.masked, strict=True)
        )
        self._db.flush()

    def delete_templates(self, employee_id: int) -> None:
        self._row(employee_id).consent_at = None
        self._db.execute(delete(FaceTemplateRow).where(FaceTemplateRow.employee_id == employee_id))

    def get_templates(self, employee_id: int, model: str) -> Templates | None:
        rows = self._db.scalars(
            select(FaceTemplateRow).where(
                FaceTemplateRow.employee_id == employee_id, FaceTemplateRow.model == model
            )
        ).all()
        if not rows:
            return None
        return Templates(
            np.stack([np.frombuffer(r.plain, "<f4") for r in rows]),
            np.stack([np.frombuffer(r.masked, "<f4") for r in rows]),
        )

    def lock_employee(self, employee_id: int) -> None:
        self._db.execute(
            select(EmployeeRow.id).where(EmployeeRow.id == employee_id).with_for_update()
        )

    def last_check_in(self, employee_id: int) -> CheckIn | None:
        found = self._db.execute(
            select(CheckInRow, EmployeeRow.code)
            .join(EmployeeRow)
            .where(CheckInRow.employee_id == employee_id)
            .order_by(CheckInRow.occurred_at.desc())
            .limit(1)
        ).first()
        return _to_check_in(*found) if found else None

    def add_check_in(
        self,
        employee_id: int,
        occurred_at: datetime,
        latitude: float,
        longitude: float,
        score: float,
        liveness: float,
    ) -> CheckIn:
        row = CheckInRow(
            employee_id=employee_id,
            occurred_at=occurred_at,
            latitude=latitude,
            longitude=longitude,
            score=score,
            liveness=liveness,
        )
        self._db.add(row)
        self._db.flush()
        return _to_check_in(row, self._row(employee_id).code)

    def list_check_ins(
        self, start: datetime, end: datetime, employee_id: int | None = None
    ) -> list[CheckIn]:
        query = (
            select(CheckInRow, EmployeeRow.code)
            .join(EmployeeRow)
            .where(CheckInRow.occurred_at >= start, CheckInRow.occurred_at < end)
            .order_by(CheckInRow.occurred_at)
        )
        if employee_id is not None:
            query = query.where(CheckInRow.employee_id == employee_id)
        return [_to_check_in(row, code) for row, code in self._db.execute(query)]
