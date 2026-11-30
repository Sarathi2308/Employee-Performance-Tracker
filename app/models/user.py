from datetime import datetime
from contextlib import contextmanager
from collections.abc import Iterator

from sqlalchemy import DateTime, ForeignKey, Integer, String, func, or_, select, text, update
from sqlalchemy.orm import Session
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_class import Base
from app.models.utils import utc_now


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(30), default="EMPLOYEE", index=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE")
    employee_code: Mapped[str | None] = mapped_column(String(50), unique=True)
    department: Mapped[str | None] = mapped_column(String(100))
    job_title: Mapped[str | None] = mapped_column(String(100))
    manager_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    token_version: Mapped[int] = mapped_column(Integer, default=1)
    refresh_token_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    manager: Mapped["User | None"] = relationship("User", remote_side="User.id", back_populates="direct_reports")
    direct_reports: Mapped[list["User"]] = relationship("User", back_populates="manager")

    @classmethod
    def get_by_id(cls, db: Session, user_id: int) -> "User | None":
        return db.get(cls, user_id)

    @classmethod
    def get_by_email(cls, db: Session, email: str) -> "User | None":
        return db.scalar(select(cls).where(cls.email == email.lower()))

    @classmethod
    def get_by_ids(cls, db: Session, user_ids: set[int]) -> list["User"]:
        if not user_ids:
            return []
        return list(db.scalars(select(cls).where(cls.id.in_(user_ids))))

    @classmethod
    def count_all(cls, db: Session) -> int:
        return int(db.scalar(select(func.count()).select_from(cls)) or 0)

    @classmethod
    @contextmanager
    def initial_admin_setup_lock(cls, db: Session) -> Iterator[bool]:
        bind = db.get_bind()
        if bind.dialect.name != "mysql":
            yield True
            return

        connection = bind.connect()
        acquired = False
        try:
            acquired = (
                connection.scalar(
                    text("SELECT GET_LOCK(:lock_name, :timeout)"),
                    {"lock_name": "profeed_initial_admin_setup", "timeout": 10},
                )
                == 1
            )
            yield acquired
        finally:
            try:
                if acquired:
                    connection.scalar(
                        text("SELECT RELEASE_LOCK(:lock_name)"),
                        {"lock_name": "profeed_initial_admin_setup"},
                    )
            finally:
                connection.close()

    @classmethod
    def list_accessible(
        cls,
        db: Session,
        actor: "User",
        offset: int,
        limit: int,
        role: str | None = None,
        search: str | None = None,
    ) -> list["User"]:
        from app.models.project import Project
        from app.models.project_member import ProjectMember

        statement = select(cls).order_by(cls.full_name, cls.id)
        if actor.role == "MANAGER":
            statement = statement.where(or_(cls.id == actor.id, cls.manager_id == actor.id))
        elif actor.role == "PROJECT_MANAGER":
            assigned_users = (
                select(ProjectMember.employee_id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    Project.project_manager_id == actor.id,
                    ProjectMember.active.is_(True),
                )
            )
            statement = statement.where(or_(cls.id == actor.id, cls.id.in_(assigned_users)))
        if role:
            statement = statement.where(cls.role == role)
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                cls.full_name.ilike(pattern)
                | cls.email.ilike(pattern)
                | cls.department.ilike(pattern)
            )
        return list(db.scalars(statement.offset(offset).limit(limit)))

    @classmethod
    def list_active_employees_for_reports(
        cls,
        db: Session,
        manager_id: int | None = None,
        project_manager_id: int | None = None,
    ) -> list["User"]:
        from app.models.project import Project
        from app.models.project_member import ProjectMember

        statement = select(cls).where(cls.status == "ACTIVE", cls.role == "EMPLOYEE")
        if manager_id is not None:
            statement = statement.where(cls.manager_id == manager_id)
        elif project_manager_id is not None:
            assigned_users = (
                select(ProjectMember.employee_id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    Project.project_manager_id == project_manager_id,
                    ProjectMember.active.is_(True),
                )
            )
            statement = statement.where(cls.id.in_(assigned_users))
        return list(db.scalars(statement.order_by(cls.full_name, cls.id)))

    @classmethod
    def can_view_user(cls, db: Session, actor: "User", target: "User") -> bool:
        if actor.id == target.id or actor.role == "ADMIN":
            return True
        if actor.role == "MANAGER":
            return target.manager_id == actor.id
        if actor.role == "PROJECT_MANAGER":
            from app.models.project import Project
            from app.models.project_member import ProjectMember

            return db.scalar(
                select(ProjectMember.id)
                .join(Project, Project.id == ProjectMember.project_id)
                .where(
                    ProjectMember.employee_id == target.id,
                    ProjectMember.active.is_(True),
                    Project.project_manager_id == actor.id,
                )
            ) is not None
        return False

    @classmethod
    def is_active_manager(cls, db: Session, user_id: int) -> bool:
        manager = cls.get_by_id(db, user_id)
        return bool(
            manager
            and manager.status == "ACTIVE"
            and manager.role in {"ADMIN", "MANAGER", "PROJECT_MANAGER"}
        )

    @classmethod
    def update_refresh_token_hash(
        cls, db: Session, user_id: int, token_version: int, old_hash: str, new_hash: str
    ) -> bool:
        result = db.execute(
            update(cls)
            .where(
                cls.id == user_id,
                cls.token_version == token_version,
                cls.refresh_token_hash == old_hash,
            )
            .values(refresh_token_hash=new_hash)
        )
        return result.rowcount == 1

    @classmethod
    def create(cls, db: Session, **values: object) -> "User":
        user = cls(**values)
        db.add(user)
        db.flush()
        return user
