from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, JSON, String, Text, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.models.base_class import Base
from app.models.utils import utc_now


class Review(Base):
    __tablename__ = "performance_reviews"
    __table_args__ = (
        UniqueConstraint(
            "project_id",
            "employee_id",
            "period_id",
            "review_type",
            name="uq_review_project_employee_period_type",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    period_id: Mapped[int] = mapped_column(ForeignKey("review_periods.id"))
    review_type: Mapped[str] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), default="DRAFT", index=True)
    ratings: Mapped[dict[str, int]] = mapped_column(JSON, default=dict)
    overall_score: Mapped[float | None]
    what_went_well: Mapped[str | None] = mapped_column(Text)
    improvement_areas: Mapped[str | None] = mapped_column(Text)
    delivery_flags: Mapped[list[str]] = mapped_column(JSON, default=list)
    manager_comments: Mapped[str | None] = mapped_column(Text)
    employee_response: Mapped[str | None] = mapped_column(Text)
    discussed: Mapped[bool] = mapped_column(default=False)
    hr_validated: Mapped[bool] = mapped_column(default=False)
    evidence_reviewed: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    project: Mapped["Project"] = relationship("Project")
    employee: Mapped["User"] = relationship("User", foreign_keys=[employee_id])
    reviewer: Mapped["User"] = relationship("User", foreign_keys=[reviewer_id])
    period: Mapped["ReviewPeriod"] = relationship("ReviewPeriod")
    growth_actions: Mapped[list["GrowthAction"]] = relationship(
        "GrowthAction", back_populates="review", cascade="all, delete-orphan"
    )

    @classmethod
    def get_by_id(cls, db: Session, review_id: int) -> "Review | None":
        return db.get(cls, review_id)

    @classmethod
    def list_for_user(
        cls,
        db: Session,
        user: "User",
        employee_id: int | None = None,
        review_status: str | None = None,
    ) -> list["Review"]:
        from app.models.project import Project

        statement = select(cls).order_by(cls.created_at.desc(), cls.id.desc())
        if user.role == "EMPLOYEE":
            statement = statement.where(cls.employee_id == user.id)
        elif user.role == "PROJECT_MANAGER":
            statement = statement.join(Project, Project.id == cls.project_id).where(
                Project.project_manager_id == user.id
            )
        if employee_id is not None:
            statement = statement.where(cls.employee_id == employee_id)
        if review_status:
            statement = statement.where(cls.status == review_status)
        return list(db.scalars(statement))

    @classmethod
    def list_for_projects(
        cls,
        db: Session,
        project_ids: set[int],
        statuses: tuple[str, ...] | None = None,
        employee_id: int | None = None,
        period_id: int | None = None,
        require_score: bool = False,
    ) -> list["Review"]:
        if not project_ids:
            return []
        statement = select(cls).where(cls.project_id.in_(project_ids))
        if statuses:
            statement = statement.where(cls.status.in_(statuses))
        if employee_id is not None:
            statement = statement.where(cls.employee_id == employee_id)
        if period_id is not None:
            statement = statement.where(cls.period_id == period_id)
        if require_score:
            statement = statement.where(cls.overall_score.is_not(None))
        return list(db.scalars(statement))

    @classmethod
    def list_for_employee_reports(
        cls, db: Session, employee_id: int, project_manager_id: int | None = None
    ) -> list["Review"]:
        from app.models.project import Project

        statement = select(cls).where(
            cls.employee_id == employee_id,
            cls.status.in_(("FINALIZED", "ACKNOWLEDGED")),
        )
        if project_manager_id is not None:
            statement = statement.join(Project, Project.id == cls.project_id).where(
                Project.project_manager_id == project_manager_id
            )
        return list(db.scalars(statement))

    @classmethod
    def list_for_performance_report(
        cls,
        db: Session,
        project_manager_id: int | None = None,
        project_id: int | None = None,
    ) -> list["Review"]:
        from app.models.project import Project

        statement = select(cls).where(
            cls.status.in_(("FINALIZED", "ACKNOWLEDGED"))
        )
        if project_manager_id is not None:
            statement = statement.join(Project, Project.id == cls.project_id).where(
                Project.project_manager_id == project_manager_id
            )
        if project_id is not None:
            statement = statement.where(cls.project_id == project_id)
        return list(db.scalars(statement))

    @classmethod
    def create(cls, db: Session, **values: object) -> "Review":
        review = cls(**values)
        db.add(review)
        db.flush()
        return review
