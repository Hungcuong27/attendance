from datetime import datetime

from pydantic import BaseModel, Field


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
