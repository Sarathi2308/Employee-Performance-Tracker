from fastapi import HTTPException
from app.api.common import audit
from app.api.settings.schema import WorkflowSettingsUpdate
from app.models.user import User
from app.models.workspace_settings import WorkspaceSettings
from app.utils.common_utils import CommonDependencies

SETTING_OPTIONS = {
    "review_cadence": {
        "QUARTERLY_AND_PROJECT_CLOSURE",
        "QUARTERLY",
        "MONTHLY",
        "PROJECT_CLOSURE",
    },
    "default_feedback_visibility": {
        "MANAGER_ONLY",
        "MANAGER_AND_EMPLOYEE",
    },
}


class SettingsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_workflow(self) -> WorkspaceSettings:
        settings = WorkspaceSettings.get_or_create_singleton(self.db)
        self.db.commit()
        self.db.refresh(settings)
        return settings

    def update_workflow(self, payload: WorkflowSettingsUpdate) -> WorkspaceSettings:
        settings = WorkspaceSettings.get_or_create_singleton(self.db)
        values = payload.model_dump(exclude_unset=True)
        for key, value in values.items():
            if value is not None:
                allowed_values = SETTING_OPTIONS.get(key)
                if allowed_values is not None and value not in allowed_values:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Invalid setting value for {key}",
                    )
                setattr(settings, key, value)
        audit(self.db, self.actor.id, "workspace_settings", settings.id, "updated", values)
        self.db.commit()
        self.db.refresh(settings)
        return settings
