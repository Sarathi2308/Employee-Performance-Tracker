from fastapi import APIRouter

from app.api.auth.schema import (
    LoginRead,
    LoginRequest,
    RefreshTokenRequest,
    TokenPairRead,
)
from app.api.auth.service import AuthService
from app.api.users.schema import UserRead
from app.utils.common_utils import (
    COMMON_DEPS,
    COMMON_DEPS_HALF,
    CustomResponse,
    success_response,
)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/login", response_model=CustomResponse[LoginRead])
def login(
    payload: LoginRequest,
    common_deps: COMMON_DEPS_HALF,
) -> CustomResponse[LoginRead]:
    return success_response(
        AuthService(common_deps).login(payload),
        "Login successful",
    )


@router.post("/refresh", response_model=CustomResponse[TokenPairRead])
def refresh(
    payload: RefreshTokenRequest,
    common_deps: COMMON_DEPS_HALF,
) -> CustomResponse[TokenPairRead]:
    return success_response(AuthService(common_deps).refresh(payload.refresh_token))


@router.post("/logout", response_model=CustomResponse[dict[str, str]])
def logout(
    common_deps: COMMON_DEPS,
) -> CustomResponse[dict[str, str]]:
    return success_response(
        AuthService(common_deps).logout(common_deps.actor),
        "Logged out successfully",
    )


@router.get("/me", response_model=CustomResponse[UserRead])
def me(
    common_deps: COMMON_DEPS,
) -> CustomResponse[UserRead]:
    return success_response(common_deps.actor)
