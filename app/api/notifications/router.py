from fastapi import APIRouter, Query

from app.api.notifications.schema import NotificationRead
from app.api.notifications.service import NotificationsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("", response_model=CustomResponse[list[NotificationRead]])
def get_notifications(
    common_deps: COMMON_DEPS,
    unread_only: bool = False,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> CustomResponse[list[NotificationRead]]:
    notifications = NotificationsService(common_deps).get_all(
        unread_only,
        offset,
        limit,
    )
    return success_response(notifications)


@router.post(
    "/{notification_id}/read",
    response_model=CustomResponse[NotificationRead],
)
def mark_notification_read(
    notification_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[NotificationRead]:
    notification = NotificationsService(common_deps).mark_read(notification_id)
    return success_response(notification, "Notification marked as read")


@router.post("/read-all", response_model=CustomResponse[dict[str, str]])
def mark_all_read(
    common_deps: COMMON_DEPS,
) -> CustomResponse[dict[str, str]]:
    result = NotificationsService(common_deps).mark_all_read()
    return success_response(result, "Notifications marked as read")
