from datetime import datetime

from app.utils.common_utils import CustomModel


class NotificationRead(CustomModel):
    id: int
    title: str
    message: str
    read: bool
    created_at: datetime
