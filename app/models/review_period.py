from datetime import date

from sqlalchemy import Date, Boolean, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.models.base_class import Base


class ReviewPeriod(Base):
    __tablename__ = "review_periods"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    @classmethod
    def get_by_id(cls, db: Session, period_id: int) -> "ReviewPeriod | None":
        return db.get(cls, period_id)

    @classmethod
    def list_all(cls, db: Session) -> list["ReviewPeriod"]:
        return list(db.scalars(select(cls).order_by(cls.start_date.desc())))

    @classmethod
    def get_active(cls, db: Session) -> "ReviewPeriod | None":
        return db.scalar(
            select(cls)
            .where(cls.active.is_(True))
            .order_by(cls.start_date.desc())
        )

    @classmethod
    def create(cls, db: Session, **values: object) -> "ReviewPeriod":
        period = cls(**values)
        db.add(period)
        db.flush()
        return period
