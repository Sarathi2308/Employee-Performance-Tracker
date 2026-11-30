from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.api.common import audit, validate_string_length
from app.api.projects.schema import MemberCreate, ProjectCreate, ProjectUpdate
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.user import User
from app.utils.common_utils import CommonDependencies


class ProjectsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_all(
        self, priority: str | None, search: str | None, offset: int, limit: int
    ) -> list[Project]:
        return Project.list_for_user(
            self.db, self.actor, priority, search, offset, limit
        )

    def get_by_id(self, project_id: int) -> Project:
        project = Project.get_by_id(self.db, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        self._ensure_access(project)
        return project

    def create(self, payload: ProjectCreate) -> Project:
        validate_string_length(payload.name, "name", 1, 255)
        validate_string_length(payload.client_name, "client_name", max_length=255)
        if payload.priority not in {"LOW", "MEDIUM", "HIGH"}:
            raise HTTPException(status_code=422, detail="Invalid project priority")
        if payload.end_date and payload.start_date and payload.end_date < payload.start_date:
            raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
        manager = User.get_by_id(self.db, payload.project_manager_id)
        if manager is None or manager.status != "ACTIVE":
            raise HTTPException(status_code=422, detail="Project manager must be an active user")
        if manager.role not in {"ADMIN", "MANAGER", "PROJECT_MANAGER"}:
            raise HTTPException(status_code=422, detail="Assigned user cannot manage projects")
        if self.actor.role == "PROJECT_MANAGER" and self.actor.id != manager.id:
            raise HTTPException(
                status_code=403,
                detail="Project managers can only create their own projects",
            )
        project = Project.create(self.db, **payload.model_dump())
        audit(self.db, self.actor.id, "project", project.id, "created")
        self.db.commit()
        self.db.refresh(project)
        return project

    def update(self, project_id: int, payload: ProjectUpdate) -> Project:
        project = self.get_by_id(project_id)
        if not self._can_manage(project):
            raise HTTPException(
                status_code=403,
                detail="Only the project manager can edit this project",
            )
        values = payload.model_dump(exclude_unset=True)
        for field_name, max_length in (("name", 255), ("client_name", 255)):
            if field_name in values:
                validate_string_length(
                    values[field_name],
                    field_name,
                    min_length=1 if field_name == "name" else 0,
                    max_length=max_length,
                )
        for key in ("name", "project_manager_id", "priority", "status"):
            if key in values and values[key] is None:
                raise HTTPException(status_code=422, detail=f"{key} cannot be null")
        if values.get("priority") is not None and values["priority"] not in {
            "LOW",
            "MEDIUM",
            "HIGH",
        }:
            raise HTTPException(status_code=422, detail="Invalid project priority")
        if values.get("status") is not None and values["status"] not in {
            "ACTIVE",
            "COMPLETED",
            "ON_HOLD",
            "ARCHIVED",
        }:
            raise HTTPException(status_code=422, detail="Invalid project status")
        start_date = values.get("start_date", project.start_date)
        end_date = values.get("end_date", project.end_date)
        if start_date and end_date and end_date < start_date:
            raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
        if values.get("project_manager_id") is not None:
            manager = User.get_by_id(self.db, values["project_manager_id"])
            if manager is None or manager.status != "ACTIVE" or manager.role not in {
                "ADMIN", "MANAGER", "PROJECT_MANAGER"
            }:
                raise HTTPException(status_code=422, detail="Project manager must be an active manager")
        for key, value in values.items():
            setattr(project, key, value)
        audit(self.db, self.actor.id, "project", project.id, "updated", values)
        self.db.commit()
        self.db.refresh(project)
        return project

    def get_members(self, project_id: int) -> list[ProjectMember]:
        project = self.get_by_id(project_id)
        return ProjectMember.list_for_project(self.db, project.id)

    def assign_member(self, project_id: int, payload: MemberCreate) -> ProjectMember:
        validate_string_length(payload.assigned_role, "assigned_role", max_length=100)
        project = self.get_by_id(project_id)
        if not self._can_manage(project):
            raise HTTPException(
                status_code=403,
                detail="Only the project manager can assign team members",
            )
        employee = User.get_by_id(self.db, payload.employee_id)
        if employee is None or employee.status != "ACTIVE":
            raise HTTPException(status_code=422, detail="Assigned employee must be active")
        if payload.end_date and payload.start_date and payload.end_date < payload.start_date:
            raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
        member = ProjectMember.get_by_project_employee(
            self.db, project.id, payload.employee_id
        )
        if member is not None and member.active:
            raise HTTPException(status_code=409, detail="Employee is already assigned to this project")
        try:
            if member is None:
                member = ProjectMember.create(
                    self.db, project_id=project.id, **payload.model_dump()
                )
            else:
                for key, value in payload.model_dump().items():
                    setattr(member, key, value)
                member.active = True
                self.db.flush()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409, detail="Employee is already assigned to this project"
            ) from exc
        audit(self.db, self.actor.id, "project_member", member.id, "assigned")
        self.db.commit()
        self.db.refresh(member)
        return member

    def remove_member(self, project_id: int, employee_id: int) -> None:
        project = self.get_by_id(project_id)
        if not self._can_manage(project):
            raise HTTPException(
                status_code=403,
                detail="Only the project manager can remove team members",
            )
        member = ProjectMember.get_by_project_employee(
            self.db, project.id, employee_id
        )
        if member is None:
            raise HTTPException(status_code=404, detail="Project assignment not found")
        member.active = False
        audit(self.db, self.actor.id, "project_member", member.id, "deactivated")
        self.db.commit()

    def _can_manage(self, project: Project) -> bool:
        return self.actor.role in {"ADMIN", "MANAGER"} or project.project_manager_id == self.actor.id

    def _ensure_access(self, project: Project) -> None:
        if self._can_manage(project):
            return
        if self.actor.role == "PROJECT_MANAGER" and project.project_manager_id == self.actor.id:
            return
        if not ProjectMember.has_active_assignment(
            self.db, project.id, self.actor.id
        ):
            raise HTTPException(
                status_code=403, detail="You are not assigned to this project"
            )
