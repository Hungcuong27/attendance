import hashlib
import secrets
from datetime import datetime

import numpy as np

from attendance.domain.errors import ConsentRequiredError
from attendance.domain.rules import Policy, Templates, check_enrollment
from attendance.services.ports import Employee, FaceAnalyzer, Repository


def hash_token(token: str) -> str:
    """Tokens are 256-bit random values, so a plain SHA-256 is enough."""
    return hashlib.sha256(token.encode()).hexdigest()


def create_employee(code: str, name: str, *, repository: Repository) -> tuple[Employee, str]:
    """FR-1. The token is returned once; only its hash is stored."""
    token = secrets.token_urlsafe(32)
    return repository.add_employee(code, name, hash_token(token)), token


def enroll_faces(
    employee_id: int,
    photos: list[bytes],
    consent: bool,
    now: datetime,
    *,
    policy: Policy,
    analyzer: FaceAnalyzer,
    repository: Repository,
) -> int:
    """FR-2. Replaces any previous enrolment. Photos are not kept, only vectors."""
    if not consent:
        raise ConsentRequiredError("Cần nhân viên đồng ý xử lý dữ liệu khuôn mặt")
    repository.get_employee(employee_id)
    analyzed = [analyzer.analyze_enrollment(p) for p in photos]
    plain = np.array([a.plain for a in analyzed])
    check_enrollment(plain, policy)
    templates = Templates(plain, np.array([a.masked for a in analyzed]))
    repository.replace_templates(employee_id, templates, analyzer.model_name, now)
    return len(photos)
