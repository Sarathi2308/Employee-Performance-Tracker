from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import require_roles
from app.api.reviews.schema import (
    EmployeeResponse,
    GrowthActionCreate,
    GrowthActionRead,
    GrowthActionUpdate,
    ReviewCreate,
    ReviewDraftUpdate,
    ReviewPeriodCreate,
    ReviewPeriodRead,
    ReviewRead,
)
from app.api.reviews.service import ReviewsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/reviews", tags=["project feedback"])


@router.get("/periods", response_model=CustomResponse[list[ReviewPeriodRead]])
def get_review_periods(
    common_deps: COMMON_DEPS,
) -> CustomResponse[list[ReviewPeriodRead]]:
    periods = ReviewsService(common_deps).get_periods()
    return success_response(periods)


@router.post(
    "/periods",
    response_model=CustomResponse[ReviewPeriodRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN"))],
)
def post_review_period(
    payload: ReviewPeriodCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewPeriodRead]:
    period = ReviewsService(common_deps).create_period(payload)
    return success_response(period, "Review period created")


@router.get("", response_model=CustomResponse[list[ReviewRead]])
def get_reviews(
    common_deps: COMMON_DEPS,
    employee_id: int | None = Query(default=None, ge=1),
    review_status: str | None = Query(default=None, alias="status"),
) -> CustomResponse[list[ReviewRead]]:
    reviews = ReviewsService(common_deps).get_all(employee_id, review_status)
    return success_response(reviews)


@router.post(
    "",
    response_model=CustomResponse[ReviewRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def post_review(
    payload: ReviewCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).create_review(payload)
    return success_response(review, "Review created")


@router.get("/{review_id}", response_model=CustomResponse[ReviewRead])
def get_review(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).get_accessible_review(review_id)
    return success_response(review)


@router.put(
    "/{review_id}",
    response_model=CustomResponse[ReviewRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def put_review_draft(
    review_id: int,
    payload: ReviewDraftUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).update_draft(review_id, payload)
    return success_response(review, "Review draft updated")


@router.post(
    "/{review_id}/submit",
    response_model=CustomResponse[ReviewRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def submit_review(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).submit(review_id)
    return success_response(review, "Review submitted")


@router.post("/{review_id}/response", response_model=CustomResponse[ReviewRead])
def respond_to_review(
    review_id: int,
    payload: EmployeeResponse,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).respond(review_id, payload)
    return success_response(review, "Response submitted")


@router.post(
    "/{review_id}/discussion",
    response_model=CustomResponse[ReviewRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def record_discussion(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).mark_discussed(review_id)
    return success_response(review, "Discussion recorded")


@router.post(
    "/{review_id}/hr-validation",
    response_model=CustomResponse[ReviewRead],
    dependencies=[Depends(require_roles("ADMIN"))],
)
def validate_review(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).validate(review_id)
    return success_response(review, "Review validated")


@router.post("/{review_id}/acknowledge", response_model=CustomResponse[ReviewRead])
def acknowledge_review(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).acknowledge(review_id)
    return success_response(review, "Review acknowledged")


@router.post(
    "/{review_id}/finalize",
    response_model=CustomResponse[ReviewRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def finalize_review(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ReviewRead]:
    review = ReviewsService(common_deps).finalize(review_id)
    return success_response(review, "Review finalized")


@router.get(
    "/{review_id}/growth-actions",
    response_model=CustomResponse[list[GrowthActionRead]],
)
def get_growth_actions(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[list[GrowthActionRead]]:
    actions = ReviewsService(common_deps).get_growth_actions(review_id)
    return success_response(actions)


@router.post(
    "/{review_id}/growth-actions",
    response_model=CustomResponse[GrowthActionRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def post_growth_action(
    review_id: int,
    payload: GrowthActionCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GrowthActionRead]:
    action = ReviewsService(common_deps).create_growth_action(review_id, payload)
    return success_response(action, "Growth action created")


@router.put(
    "/growth-actions/{action_id}",
    response_model=CustomResponse[GrowthActionRead],
)
def put_growth_action(
    action_id: int,
    payload: GrowthActionUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GrowthActionRead]:
    action = ReviewsService(common_deps).update_growth_action(action_id, payload)
    return success_response(action, "Growth action updated")


@router.post(
    "/{review_id}/reminder",
    response_model=CustomResponse[dict[str, str]],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def send_review_reminder(
    review_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[dict[str, str]]:
    result = ReviewsService(common_deps).send_reminder(review_id)
    return success_response(result, "Reminder sent")
