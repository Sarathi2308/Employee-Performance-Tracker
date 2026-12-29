from enum import IntEnum
from typing import Annotated, Any, Generic, TypeVar

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.database.main.mysql import get_db
from app.models.user import User

DataT = TypeVar("DataT")


class RoleID(IntEnum):
    ADMIN = 1
    MANAGER = 2
    PROJECT_MANAGER = 3
    EMPLOYEE = 4


def set_user_role(role: RoleID | str | None = None) -> str:
    if role is None:
        return RoleID.EMPLOYEE.name
    if isinstance(role, str):
        try:
            role = RoleID[role]
        except KeyError as exc:
            raise ValueError(f"Unknown user role: {role}") from exc
    return role.name


class CustomModel(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        alias_generator=to_camel,
        coerce_numbers_to_str=True,
    )


class CustomResponse(CustomModel, Generic[DataT]):
    status: str = Field(..., examples=["1", "-1"])
    message: str = Field(..., examples=["Message", "User already exists"])
    data: DataT | None = None


class CommonDependencies:
    """Dependencies shared by authenticated API endpoints."""

    def __init__(
        self,
        db: Annotated[Session, Depends(get_db)],
        actor: Annotated[User, Depends(get_current_user)],
    ) -> None:
        self.db = db
        self.actor = actor


COMMON_DEPS = Annotated[CommonDependencies, Depends()]


class CommonDependenciesHalf:
    """Database dependency for public API endpoints."""

    def __init__(self, db: Annotated[Session, Depends(get_db)]) -> None:
        self.db = db


COMMON_DEPS_HALF = Annotated[CommonDependenciesHalf, Depends()]


class GetCustomResponse(CustomModel, Generic[DataT]):
    status: str = Field(..., examples=["1", "-1"])
    message: str = Field(..., examples=["Message", "User already exists"])
    total_count: int
    data: DataT | None = None


class ErrorType:
    SUC_200_SUCCESS = "SUCCESS"
    AUTH_401_INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    AUTH_401_UNAUTHORIZED = "UNAUTHORIZED"
    ACC_403_PERMISSION_DENIED = "PERMISSION_DENIED"
    REQ_400_INVALID_REQUEST = "INVALID_REQUEST"
    CON_409_DATA_EXISTS = "DATA_EXISTS"
    NF_404_NO_RECORDS_FOUND = "NO_RECORDS_FOUND"
    BR_422_VALIDATION_FAILED = "VALIDATION_FAILED"
    SYS_500_INTERNAL_SERVER_ERROR = "INTERNAL_SERVER_ERROR"


class CustomHTTPException(HTTPException):
    def __init__(
        self,
        *,
        status: str,
        status_code: int,
        message: str,
        code: str,
        data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status = status
        self.code = code
        self.message = message
        self.data = data
        super().__init__(status_code=status_code, detail=message, headers=headers)


def success_response(
    data: DataT, message: str = "Success"
) -> CustomResponse[DataT]:
    return CustomResponse[DataT](status="1", message=message, data=data)
