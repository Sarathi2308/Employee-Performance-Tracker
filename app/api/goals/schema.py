from datetime import datetime

from app.utils.common_utils import CustomModel


class GoalCreate(CustomModel):
    title: str
    description: str | None = None
    period: str


class GoalUpdate(CustomModel):
    title: str | None = None
    description: str | None = None
    progress: int | None = None
    reviewer_comment: str | None = None


class GoalRead(CustomModel):
    id: int
    employee_id: int
    reviewer_id: int | None
    title: str
    description: str | None
    period: str
    progress: int
    status: str
    reviewer_comment: str | None
    created_at: datetime
    updated_at: datetime
