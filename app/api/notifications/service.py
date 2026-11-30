from fastapi import HTTPException
from app.models.notification import Notification
from app.models.user import User
from app.utils.common_utils import CommonDependencies


class NotificationsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_all(
        self, unread_only: bool, offset: int, limit: int
    ) -> list[Notification]:
        return Notification.list_for_user(
            self.db, self.actor.id, unread_only, offset, limit
        )

    def mark_read(self, notification_id: int) -> Notification:
        notification = Notification.get_for_user(
            self.db, notification_id, self.actor.id
        )
        if notification is None:
            raise HTTPException(status_code=404, detail="Notification not found")
        notification.read = True
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def mark_all_read(self) -> dict[str, str]:
        for notification in Notification.list_unread_for_user(self.db, self.actor.id):
            notification.read = True
        self.db.commit()
        return {"message": "All notifications marked as read"}
