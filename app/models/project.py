from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, String, Text, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.models.base_class import Base
from app.models.utils import utc_now


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    client_name: Mapped[str | None] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    project_manager_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    priority: Mapped[str] = mapped_column(String(20), default="MEDIUM")
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    project_manager: Mapped["User"] = relationship("User")
    members: Mapped[list["ProjectMember"]] = relationship(
        "ProjectMember", back_populates="project", cascade="all, delete-orphan"
    )

    @classmethod
    def get_by_id(cls, db: Session, project_id: int) -> "Project | None":
        return db.get(cls, project_id)

    @classmethod
    def get_by_ids(cls, db: Session, project_ids: set[int]) -> list["Project"]:
        if not project_ids:
            return []
        return list(db.scalars(select(cls).where(cls.id.in_(project_ids))))

    @classmethod
    def list_for_user(
        cls,
        db: Session,
        user: "User",
        priority: str | None,
        search: str | None,
        offset: int,
        limit: int,
    ) -> list["Project"]:
        from app.models.project_member import ProjectMember

        statement = select(cls).order_by(cls.created_at.desc(), cls.id.desc())
        if user.role == "PROJECT_MANAGER":
            statement = statement.where(cls.project_manager_id == user.id)
        elif user.role == "EMPLOYEE":
            statement = statement.join(ProjectMember).where(
                ProjectMember.employee_id == user.id,
                ProjectMember.active.is_(True),
            )
        if priority:
            statement = statement.where(cls.priority == priority)
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(cls.name.ilike(pattern) | cls.client_name.ilike(pattern))
        return list(db.scalars(statement.offset(offset).limit(limit)).unique())

    @classmethod
    def list_active_for_user(cls, db: Session, user: "User") -> list["Project"]:
        from app.models.project_member import ProjectMember

        statement = select(cls).where(cls.status == "ACTIVE")
        if user.role == "PROJECT_MANAGER":
            statement = statement.where(cls.project_manager_id == user.id)
        elif user.role == "EMPLOYEE":
            statement = statement.join(ProjectMember).where(
                ProjectMember.employee_id == user.id,
                ProjectMember.active.is_(True),
            )
        return list(db.scalars(statement).unique())

    @classmethod
    def create(cls, db: Session, **values: object) -> "Project":
        project = cls(**values)
        db.add(project)
        db.flush()
        return project
