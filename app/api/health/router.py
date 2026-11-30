from fastapi import APIRouter

from app.utils.common_utils import (
    COMMON_DEPS_HALF,
    CustomModel,
    CustomResponse,
    success_response,
)

router = APIRouter(tags=["health"])


class HealthRead(CustomModel):
    status: str


@router.get("/health", response_model=CustomResponse[HealthRead])
def health(common_deps: COMMON_DEPS_HALF) -> CustomResponse[HealthRead]:
    return success_response({"status": "ok"})
