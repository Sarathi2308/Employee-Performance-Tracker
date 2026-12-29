from fastapi import HTTPException
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError

from app.api.common import audit, validate_string_length
from app.api.users.schema import (
    InitialAdminCreate,
    PasswordChange,
    UserCreate,
    UserUpdate,
)
from app.models.user import User
from app.utils.common_utils import (
    CommonDependencies,
    CommonDependenciesHalf,
    RoleID,
    set_user_role,
)

password_hash = PasswordHash.recommended()
USER_ROLES = {role.name for role in RoleID}
USER_STATUSES = {"ACTIVE", "INACTIVE"}


class UsersService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_all(
        self,
        offset: int,
        limit: int,
        role: str | None = None,
        search: str | None = None,
    ) -> list[User]:
        return User.list_accessible(self.db, self.actor, offset, limit, role, search)

    def get_by_id(self, user_id: int) -> User:
        user = self._get_user(user_id)
        if not User.can_view_user(self.db, self.actor, user):
            raise HTTPException(status_code=403, detail="Forbidden")
        return user

    def create(self, payload: UserCreate) -> User:
        validate_string_length(payload.password, "password", 4, 128)
        validate_string_length(payload.full_name, "full_name", 1, 255)
        validate_string_length(payload.employee_code, "employee_code", max_length=50)
        validate_string_length(payload.department, "department", max_length=100)
        validate_string_length(payload.job_title, "job_title", max_length=100)
        if payload.role not in USER_ROLES:
            raise HTTPException(status_code=422, detail="Invalid user role")
        if payload.manager_id is not None:
            self._validate_reporting_manager(payload.manager_id)
        try:
            user = User.create(
                self.db,
                email=payload.email.lower(),
                password_hash=password_hash.hash(payload.password),
                full_name=payload.full_name,
                role=set_user_role(payload.role),
                employee_code=payload.employee_code,
                department=payload.department,
                job_title=payload.job_title,
                manager_id=payload.manager_id,
            )
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409, detail="Email or employee code already exists"
            ) from exc
        audit(self.db, self.actor.id, "user", user.id, "created")
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user_id: int, payload: UserUpdate) -> User:
        user = self._get_user(user_id)
        values = payload.model_dump(exclude_unset=True)
        for field_name, max_length in (
            ("full_name", 255),
            ("employee_code", 50),
            ("department", 100),
            ("job_title", 100),
        ):
            if field_name in values:
                validate_string_length(
                    values[field_name],
                    field_name,
                    min_length=1 if field_name == "full_name" else 0,
                    max_length=max_length,
                )
        for key in ("email", "full_name", "role", "status"):
            if values.get(key) is None:
                values.pop(key, None)
        if values.get("role") is not None and values["role"] not in USER_ROLES:
            raise HTTPException(status_code=422, detail="Invalid user role")
        if values.get("role") is not None:
            values["role"] = set_user_role(values["role"])
        if values.get("status") is not None and values["status"] not in USER_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid user status")
        manager_id = values.get("manager_id")
        if manager_id == user_id:
            raise HTTPException(status_code=422, detail="A user cannot manage themselves")
        if manager_id is not None:
            self._validate_reporting_manager(manager_id)
        if values.get("email") is not None:
            values["email"] = values["email"].lower()
        if "role" in values and values["role"] != user.role:
            user.token_version += 1
            user.refresh_token_hash = None
        if values.get("status") == "INACTIVE":
            user.token_version += 1
            user.refresh_token_hash = None
        for key, value in values.items():
            setattr(user, key, value)
        try:
            self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409, detail="Email or employee code already exists"
            ) from exc
        audit(self.db, self.actor.id, "user", user.id, "updated", values)
        self.db.commit()
        self.db.refresh(user)
        return user

    def change_password(self, payload: PasswordChange) -> dict[str, str]:
        validate_string_length(payload.new_password, "new_password", 12, 128)
        if not password_hash.verify(payload.current_password, self.actor.password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect")
        self.actor.password_hash = password_hash.hash(payload.new_password)
        self.actor.token_version += 1
        self.actor.refresh_token_hash = None
        self.db.commit()
        return {"message": "Password changed. Please sign in again."}

    def _get_user(self, user_id: int) -> User:
        user = User.get_by_id(self.db, user_id)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")
        return user

    def _validate_reporting_manager(self, manager_id: int) -> None:
        manager = User.get_by_id(self.db, manager_id)
        if manager is None:
            raise HTTPException(status_code=404, detail="User not found")
        if not User.is_active_manager(self.db, manager_id):
            raise HTTPException(
                status_code=422,
                detail="Reports-to user must be an active manager",
            )


class FirstUserService:
    def __init__(self, common_deps: CommonDependenciesHalf) -> None:
        self.db = common_deps.db

    def create_initial_admin(self, payload: InitialAdminCreate) -> User:
        validate_string_length(payload.password, "password", 4, 128)
        validate_string_length(payload.full_name, "full_name", 1, 255)
        with User.initial_admin_setup_lock(self.db) as acquired:
            if not acquired:
                raise HTTPException(
                    status_code=503,
                    detail="Initial administrator setup is busy; try again",
                )
            if User.count_all(self.db) != 0:
                raise HTTPException(
                    status_code=409,
                    detail="Initial administrator has already been created",
                )
            try:
                user = User.create(
                    self.db,
                    email=str(payload.email).lower(),
                    password_hash=password_hash.hash(payload.password),
                    full_name=payload.full_name,
                    role=set_user_role(RoleID.ADMIN),
                    status="ACTIVE",
                )
            except IntegrityError as exc:
                self.db.rollback()
                raise HTTPException(
                    status_code=409,
                    detail="Initial administrator has already been created",
                ) from exc
            audit(self.db, user.id, "user", user.id, "initial_admin_created")
            self.db.commit()
            self.db.refresh(user)
            return user
