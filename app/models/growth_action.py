from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.models.base_class import Base
from app.models.utils import utc_now


class GrowthAction(Base):
    __tablename__ = "growth_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("performance_reviews.id"), index=True)
    action: Mapped[str] = mapped_column(Text)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    due_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="OPEN")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    review: Mapped["Review"] = relationship("Review", back_populates="growth_actions")
    owner: Mapped["User"] = relationship("User")

    @classmethod
    def get_by_id(cls, db: Session, action_id: int) -> "GrowthAction | None":
        return db.get(cls, action_id)

    @classmethod
    def list_for_review(cls, db: Session, review_id: int) -> list["GrowthAction"]:
        return list(
            db.scalars(
                select(cls).where(cls.review_id == review_id).order_by(cls.id)
            )
        )

    @classmethod
    def create(cls, db: Session, **values: object) -> "GrowthAction":
        action = cls(**values)
        db.add(action)
        db.flush()
        return action
