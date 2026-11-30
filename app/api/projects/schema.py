from datetime import date, datetime

from app.utils.common_utils import CustomModel


class ProjectCreate(CustomModel):
    name: str
    client_name: str | None = None
    description: str | None = None
    project_manager_id: int
    start_date: date | None = None
    end_date: date | None = None
    priority: str = "MEDIUM"


class ProjectUpdate(CustomModel):
    name: str | None = None
    client_name: str | None = None
    description: str | None = None
    project_manager_id: int | None = None
    start_date: date | None = None
    end_date: date | None = None
    priority: str | None = None
    status: str | None = None


class ProjectRead(CustomModel):
    id: int
    name: str
    client_name: str | None
    description: str | None
    project_manager_id: int
    start_date: date | None
    end_date: date | None
    priority: str
    status: str
    created_at: datetime


class MemberCreate(CustomModel):
    employee_id: int
    assigned_role: str | None = None
    start_date: date | None = None
    end_date: date | None = None


class MemberRead(CustomModel):
    id: int
    project_id: int
    employee_id: int
    assigned_role: str | None
    start_date: date | None
    end_date: date | None
    active: bool
