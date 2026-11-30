from datetime import date, datetime

from app.utils.common_utils import CustomModel


class ReviewPeriodCreate(CustomModel):
    name: str
    start_date: date
    end_date: date


class ReviewPeriodRead(CustomModel):
    id: int
    name: str
    start_date: date
    end_date: date
    active: bool


class ReviewCreate(CustomModel):
    project_id: int
    employee_id: int
    period_id: int
    review_type: str = "CHECKPOINT"


class ReviewDraftUpdate(CustomModel):
    ratings: dict[str, int] | None = None
    what_went_well: str | None = None
    improvement_areas: str | None = None
    delivery_flags: list[str] | None = None
    manager_comments: str | None = None
    evidence_reviewed: bool | None = None


class EmployeeResponse(CustomModel):
    employee_response: str


class ReviewRead(CustomModel):
    id: int
    project_id: int
    employee_id: int
    reviewer_id: int
    period_id: int
    review_type: str
    status: str
    ratings: dict[str, int]
    overall_score: float | None
    what_went_well: str | None
    improvement_areas: str | None
    delivery_flags: list[str]
    manager_comments: str | None
    employee_response: str | None
    discussed: bool
    hr_validated: bool
    evidence_reviewed: bool
    created_at: datetime
    updated_at: datetime
    finalized_at: datetime | None
    acknowledged_at: datetime | None


class GrowthActionCreate(CustomModel):
    action: str
    owner_id: int
    due_date: date | None = None


class GrowthActionUpdate(CustomModel):
    action: str | None = None
    due_date: date | None = None
    status: str | None = None


class GrowthActionRead(CustomModel):
    id: int
    review_id: int
    action: str
    owner_id: int
    due_date: date | None
    status: str
    created_at: datetime
