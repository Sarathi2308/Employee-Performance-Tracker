from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.models.base_class import Base
from app.models.utils import utc_now


class WorkspaceSettings(Base):
    __tablename__ = "workspace_settings"

    id: Mapped[int] = mapped_column(primary_key=True, default=1)
    review_cadence: Mapped[str] = mapped_column(
        String(50), default="QUARTERLY_AND_PROJECT_CLOSURE"
    )
    default_feedback_visibility: Mapped[str] = mapped_column(
        String(30), default="MANAGER_AND_EMPLOYEE"
    )
    require_evidence_review: Mapped[bool] = mapped_column(Boolean, default=True)
    automatic_checkpoint_reminders: Mapped[bool] = mapped_column(Boolean, default=True)
    hr_validation_required: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    @classmethod
    def get_singleton(cls, db: Session) -> "WorkspaceSettings | None":
        return db.get(cls, 1)

    @classmethod
    def get_or_create_singleton(cls, db: Session) -> "WorkspaceSettings":
        settings = cls.get_singleton(db)
        if settings is None:
            settings = cls(id=1)
            db.add(settings)
            db.flush()
        return settings
