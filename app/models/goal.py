from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.models.base_class import Base
from app.models.utils import utc_now


class Goal(Base):
    __tablename__ = "goals"

    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    reviewer_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    period: Mapped[str] = mapped_column(String(50), index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="SUBMITTED", index=True)
    reviewer_comment: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )

    @classmethod
    def get_by_id(cls, db: Session, goal_id: int) -> "Goal | None":
        return db.get(cls, goal_id)

    @classmethod
    def list_for_user(
        cls,
        db: Session,
        user: "User",
        period: str | None = None,
        employee_id: int | None = None,
    ) -> list["Goal"]:
        from app.models.project import Project
        from app.models.project_member import ProjectMember
        from app.models.user import User

        statement = select(cls).order_by(cls.created_at.desc())
        if user.role == "EMPLOYEE":
            statement = statement.where(cls.employee_id == user.id)
        elif user.role == "MANAGER":
            statement = statement.join(User, User.id == cls.employee_id).where(
                User.manager_id == user.id
            )
        elif user.role == "PROJECT_MANAGER":
            managed_employees = (
                select(ProjectMember.employee_id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    Project.project_manager_id == user.id,
                    ProjectMember.active.is_(True),
                )
            )
            statement = statement.where(cls.employee_id.in_(managed_employees))
        if employee_id is not None:
            statement = statement.where(cls.employee_id == employee_id)
        if period:
            statement = statement.where(cls.period == period)
        return list(db.scalars(statement))

    @classmethod
    def is_managed_by(cls, db: Session, goal: "Goal", user: "User") -> bool:
        from app.models.project_member import ProjectMember
        from app.models.user import User

        if goal.employee_id == user.id:
            return True
        if user.role == "ADMIN":
            return True
        employee = User.get_by_id(db, goal.employee_id)
        if employee is None:
            return False
        if user.role == "MANAGER":
            return employee.manager_id == user.id
        if user.role == "PROJECT_MANAGER":
            assignments = ProjectMember.list_active_for_employee(
                db, employee.id, project_manager_id=user.id
            )
            return bool(assignments)
        return employee.id == user.id

    @classmethod
    def create(cls, db: Session, **values: object) -> "Goal":
        goal = cls(**values)
        db.add(goal)
        db.flush()
        return goal
