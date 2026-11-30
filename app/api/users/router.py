from fastapi import APIRouter, Depends, Query

from app.api.dependencies import require_roles
from app.api.users.schema import (
    InitialAdminCreate,
    PasswordChange,
    UserCreate,
    UserRead,
    UserUpdate,
)
from app.api.users.service import FirstUserService, UsersService
from app.utils.common_utils import (
    COMMON_DEPS,
    COMMON_DEPS_HALF,
    CustomResponse,
    success_response,
)

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "",
    response_model=CustomResponse[list[UserRead]],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def get_users(
    common_deps: COMMON_DEPS,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    role: str | None = Query(
        default=None,
        pattern="^(ADMIN|MANAGER|PROJECT_MANAGER|EMPLOYEE)$",
    ),
    search: str | None = Query(default=None, max_length=100),
) -> CustomResponse[list[UserRead]]:
    users = UsersService(common_deps).get_all(offset, limit, role, search)
    return success_response(users)


@router.post(
    "",
    response_model=CustomResponse[UserRead],
    status_code=201,
    dependencies=[Depends(require_roles("ADMIN"))],
)
def post_user(
    payload: UserCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[UserRead]:
    user = UsersService(common_deps).create(payload)
    return success_response(user, "User created successfully")


@router.post("/first-admin", response_model=CustomResponse[UserRead], status_code=201)
def post_first_admin(
    payload: InitialAdminCreate,
    common_deps: COMMON_DEPS_HALF,
) -> CustomResponse[UserRead]:
    user = FirstUserService(common_deps).create_initial_admin(payload)
    return success_response(user, "Initial administrator created successfully")


@router.get("/{user_id}", response_model=CustomResponse[UserRead])
def get_user_by_id(
    user_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[UserRead]:
    user = UsersService(common_deps).get_by_id(user_id)
    return success_response(user)


@router.put(
    "/{user_id}",
    response_model=CustomResponse[UserRead],
    dependencies=[Depends(require_roles("ADMIN"))],
)
def put_user(
    user_id: int,
    payload: UserUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[UserRead]:
    user = UsersService(common_deps).update(user_id, payload)
    return success_response(user, "User updated successfully")


@router.post("/me/password", response_model=CustomResponse[dict[str, str]])
def change_password(
    payload: PasswordChange,
    common_deps: COMMON_DEPS,
) -> CustomResponse[dict[str, str]]:
    result = UsersService(common_deps).change_password(payload)
    return success_response(result, "Password updated")
