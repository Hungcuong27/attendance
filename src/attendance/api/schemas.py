from datetime import datetime

from pydantic import BaseModel, Field

from attendance.domain.learning import LearningOutcome


class EmployeeIn(BaseModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class EmployeeCreated(BaseModel):
    id: int
    code: str
    name: str
    token: str = Field(description="Chỉ trả về một lần")


class Enrolled(BaseModel):
    photos: int


class CheckInOut(BaseModel):
    id: int
    employee_code: str
    occurred_at: datetime
    score: float
    duplicate: bool = False


class ObservationOut(BaseModel):
    employee_code: str
    occurred_at: datetime
    outcome: LearningOutcome
    anchor_score: float
    learned_score: float | None


class LearningReport(BaseModel):
    counts: dict[LearningOutcome, int]
    learned: list[ObservationOut]
    newly_accepted: list[ObservationOut] = Field(
        description="Bị từ chối, nhưng sẽ được nhận nếu dùng các mẫu tự học"
    )
