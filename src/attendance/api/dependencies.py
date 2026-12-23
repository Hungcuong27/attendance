import secrets
from datetime import timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, UploadFile
from fastapi.security import APIKeyHeader, HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from attendance.adapters.db import get_session
from attendance.adapters.face_analyzer import OnnxFaceAnalyzer
from attendance.adapters.repository import SqlRepository
from attendance.config import get_settings
from attendance.domain.learning import LearningPolicy
from attendance.domain.rules import Policy
from attendance.services.enrollment import hash_token
from attendance.services.ports import Employee, FaceAnalyzer

MAX_PHOTO_BYTES = 8 * 1024 * 1024


# scope="function": commit before the response is sent, so a failed commit is not a "200 OK".
SessionDep = Annotated[Session, Depends(get_session, scope="function")]


def get_repository(session: SessionDep) -> SqlRepository:
    return SqlRepository(session)


@lru_cache
def get_analyzer() -> FaceAnalyzer:
    settings = get_settings()
    return OnnxFaceAnalyzer(settings.models_dir, settings.recognizer_file)


def get_policy() -> Policy:
    s = get_settings()
    return Policy(
        workplace_latitude=s.workplace_latitude,
        workplace_longitude=s.workplace_longitude,
        workplace_radius_m=s.workplace_radius_m,
        max_gps_error_m=s.max_gps_error_m,
        match_threshold=s.match_threshold,
        match_threshold_masked=s.match_threshold_masked,
        liveness_threshold=s.liveness_threshold,
        duplicate_window=timedelta(minutes=s.duplicate_minutes),
    )


def get_learning_policy() -> LearningPolicy | None:
    s = get_settings()
    if s.learning_mode == "off":
        return None
    return LearningPolicy(
        min_score=s.learning_min_score,
        min_liveness=s.learning_min_liveness,
        max_similarity=s.learning_max_similarity,
        max_templates=s.learning_max_templates,
    )


RepositoryDep = Annotated[SqlRepository, Depends(get_repository)]
AnalyzerDep = Annotated[FaceAnalyzer, Depends(get_analyzer)]
PolicyDep = Annotated[Policy, Depends(get_policy)]
LearningDep = Annotated[LearningPolicy | None, Depends(get_learning_policy)]


def require_admin(key: Annotated[str, Depends(APIKeyHeader(name="X-Admin-Key"))]) -> None:
    expected = get_settings().admin_api_key.get_secret_value()
    if not secrets.compare_digest(key.encode(), expected.encode()):
        raise HTTPException(401, "Sai khóa quản trị")


def current_employee(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    repository: RepositoryDep,
) -> Employee:
    employee = repository.find_by_token_hash(hash_token(credentials.credentials))
    if employee is None:
        raise HTTPException(401, "Token không hợp lệ")
    return employee


EmployeeDep = Annotated[Employee, Depends(current_employee)]


def read_photo(upload: UploadFile) -> bytes:
    data = upload.file.read(MAX_PHOTO_BYTES + 1)
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(413, "Ảnh vượt quá 8 MB")
    return data
