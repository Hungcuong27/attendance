"""What the use cases need from the outside world."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

import numpy as np

from attendance.domain.rules import Templates


@dataclass(frozen=True)
class Employee:
    id: int
    code: str
    name: str


@dataclass(frozen=True)
class CheckIn:
    id: int
    employee_code: str
    occurred_at: datetime
    score: float
    liveness: float


@dataclass(frozen=True)
class Probe:
    embedding: np.ndarray
    liveness: float


@dataclass(frozen=True)
class EnrollmentPhoto:
    plain: np.ndarray
    masked: np.ndarray


class FaceAnalyzer(Protocol):
    model_name: str

    def analyze_probe(self, photo: bytes) -> Probe: ...

    def analyze_enrollment(self, photo: bytes) -> EnrollmentPhoto: ...


class Repository(Protocol):
    def add_employee(self, code: str, name: str, token_hash: str) -> Employee: ...

    def get_employee(self, employee_id: int) -> Employee: ...

    def replace_templates(
        self, employee_id: int, templates: Templates, model: str, consent_at: datetime
    ) -> None: ...

    def delete_templates(self, employee_id: int) -> None: ...

    def get_templates(self, employee_id: int, model: str) -> Templates | None: ...

    def lock_employee(self, employee_id: int) -> None: ...

    def last_check_in(self, employee_id: int) -> CheckIn | None: ...

    def add_check_in(
        self,
        employee_id: int,
        occurred_at: datetime,
        latitude: float,
        longitude: float,
        score: float,
        liveness: float,
    ) -> CheckIn: ...

    def list_check_ins(
        self, start: datetime, end: datetime, employee_id: int | None = None
    ) -> list[CheckIn]: ...
