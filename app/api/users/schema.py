from datetime import datetime

from pydantic import ConfigDict, EmailStr

from app.utils.common_utils import CustomModel

class UserCreate(CustomModel):
    email: EmailStr
    password: str
    full_name: str
    role: str = "EMPLOYEE"
    employee_code: str | None = None
    department: str | None = None
    job_title: str | None = None
    manager_id: int | None = None


class InitialAdminCreate(CustomModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str
    full_name: str


class UserUpdate(CustomModel):
    email: EmailStr | None = None
    full_name: str | None = None
    role: str | None = None
    status: str | None = None
    employee_code: str | None = None
    department: str | None = None
    job_title: str | None = None
    manager_id: int | None = None


class UserRead(CustomModel):
    id: int
    email: str
    full_name: str
    role: str
    status: str
    employee_code: str | None
    department: str | None
    job_title: str | None
    manager_id: int | None
    created_at: datetime


class PasswordChange(CustomModel):
    current_password: str
    new_password: str
