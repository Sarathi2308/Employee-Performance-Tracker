from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, UniqueConstraint, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship

from app.models.base_class import Base


class ProjectMember(Base):
    __tablename__ = "project_members"
    __table_args__ = (
        UniqueConstraint("project_id", "employee_id", name="uq_project_employee"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    assigned_role: Mapped[str | None] = mapped_column(String(100))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    project: Mapped["Project"] = relationship("Project", back_populates="members")
    employee: Mapped["User"] = relationship("User")

    @classmethod
    def get_by_id(cls, db: Session, assignment_id: int) -> "ProjectMember | None":
        return db.get(cls, assignment_id)

    @classmethod
    def get_by_project_employee(
        cls, db: Session, project_id: int, employee_id: int
    ) -> "ProjectMember | None":
        return db.scalar(
            select(cls).where(cls.project_id == project_id, cls.employee_id == employee_id)
        )

    @classmethod
    def has_active_assignment(cls, db: Session, project_id: int, employee_id: int) -> bool:
        return db.scalar(
            select(cls.id).where(
                cls.project_id == project_id,
                cls.employee_id == employee_id,
                cls.active.is_(True),
            )
        ) is not None

    @classmethod
    def list_for_project(cls, db: Session, project_id: int) -> list["ProjectMember"]:
        return list(
            db.scalars(
                select(cls).where(cls.project_id == project_id).order_by(cls.id)
            )
        )

    @classmethod
    def list_active_for_projects(
        cls, db: Session, project_ids: set[int]
    ) -> list["ProjectMember"]:
        if not project_ids:
            return []
        return list(
            db.scalars(
                select(cls).where(
                    cls.project_id.in_(project_ids),
                    cls.active.is_(True),
                )
            )
        )

    @classmethod
    def list_active_for_employee(
        cls, db: Session, employee_id: int, project_manager_id: int | None = None
    ) -> list["ProjectMember"]:
        from app.models.project import Project

        statement = select(cls).join(Project, Project.id == cls.project_id).where(
            cls.employee_id == employee_id,
            cls.active.is_(True),
        )
        if project_manager_id is not None:
            statement = statement.where(Project.project_manager_id == project_manager_id)
        return list(db.scalars(statement))

    @classmethod
    def list_active_for_project_manager(
        cls, db: Session, project_manager_id: int
    ) -> list["ProjectMember"]:
        from app.models.project import Project

        return list(
            db.scalars(
                select(cls)
                .join(Project, Project.id == cls.project_id)
                .where(Project.project_manager_id == project_manager_id, cls.active.is_(True))
            )
        )

    @classmethod
    def create(cls, db: Session, **values: object) -> "ProjectMember":
        member = cls(**values)
        db.add(member)
        db.flush()
        return member
