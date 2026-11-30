from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.models.base_class import Base
from app.models.utils import utc_now


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    message: Mapped[str] = mapped_column(Text)
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    @classmethod
    def get_for_user(
        cls, db: Session, notification_id: int, user_id: int
    ) -> "Notification | None":
        return db.scalar(
            select(cls).where(cls.id == notification_id, cls.user_id == user_id)
        )

    @classmethod
    def list_for_user(
        cls, db: Session, user_id: int, unread_only: bool, offset: int, limit: int
    ) -> list["Notification"]:
        statement = select(cls).where(cls.user_id == user_id)
        if unread_only:
            statement = statement.where(cls.read.is_(False))
        return list(
            db.scalars(
                statement.order_by(cls.created_at.desc()).offset(offset).limit(limit)
            )
        )

    @classmethod
    def list_unread_for_user(cls, db: Session, user_id: int) -> list["Notification"]:
        return list(
            db.scalars(
                select(cls).where(cls.user_id == user_id, cls.read.is_(False))
            )
        )

    @classmethod
    def create(cls, db: Session, **values: object) -> "Notification":
        notification = cls(**values)
        db.add(notification)
        return notification
