from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import require_roles
from app.api.projects.schema import (
    MemberCreate,
    MemberRead,
    ProjectCreate,
    ProjectRead,
    ProjectUpdate,
)
from app.api.projects.service import ProjectsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=CustomResponse[list[ProjectRead]])
def get_projects(
    common_deps: COMMON_DEPS,
    priority: str | None = Query(
        default=None,
        pattern="^(LOW|MEDIUM|HIGH)$",
    ),
    search: str | None = Query(default=None, max_length=100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
) -> CustomResponse[list[ProjectRead]]:
    projects = ProjectsService(common_deps).get_all(priority, search, offset, limit)
    return success_response(projects)


@router.post(
    "",
    response_model=CustomResponse[ProjectRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def post_project(
    payload: ProjectCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ProjectRead]:
    project = ProjectsService(common_deps).create(payload)
    return success_response(project, "Project created successfully")


@router.get("/{project_id}", response_model=CustomResponse[ProjectRead])
def get_project(
    project_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ProjectRead]:
    project = ProjectsService(common_deps).get_by_id(project_id)
    return success_response(project)


@router.put(
    "/{project_id}",
    response_model=CustomResponse[ProjectRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def put_project(
    project_id: int,
    payload: ProjectUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[ProjectRead]:
    project = ProjectsService(common_deps).update(project_id, payload)
    return success_response(project, "Project updated successfully")


@router.get(
    "/{project_id}/members",
    response_model=CustomResponse[list[MemberRead]],
)
def get_project_members(
    project_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[list[MemberRead]]:
    members = ProjectsService(common_deps).get_members(project_id)
    return success_response(members)


@router.post(
    "/{project_id}/members",
    response_model=CustomResponse[MemberRead],
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def post_project_member(
    project_id: int,
    payload: MemberCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[MemberRead]:
    member = ProjectsService(common_deps).assign_member(project_id, payload)
    return success_response(member, "Project member assigned")


@router.delete(
    "/{project_id}/members/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def delete_project_member(
    project_id: int,
    employee_id: int,
    common_deps: COMMON_DEPS,
) -> None:
    ProjectsService(common_deps).remove_member(project_id, employee_id)
