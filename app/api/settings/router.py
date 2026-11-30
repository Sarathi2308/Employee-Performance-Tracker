from fastapi import APIRouter, Depends

from app.api.dependencies import require_roles
from app.api.settings.schema import WorkflowSettingsRead, WorkflowSettingsUpdate
from app.api.settings.service import SettingsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=CustomResponse[WorkflowSettingsRead])
def get_settings(
    common_deps: COMMON_DEPS,
) -> CustomResponse[WorkflowSettingsRead]:
    settings = SettingsService(common_deps).get_workflow()
    return success_response(settings)


@router.put(
    "/workflow",
    response_model=CustomResponse[WorkflowSettingsRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER"))],
)
def update_workflow_settings(
    payload: WorkflowSettingsUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[WorkflowSettingsRead]:
    settings = SettingsService(common_deps).update_workflow(payload)
    return success_response(settings, "Workflow settings updated")
