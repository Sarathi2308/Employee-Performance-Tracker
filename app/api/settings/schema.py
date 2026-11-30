from datetime import datetime

from app.utils.common_utils import CustomModel


class WorkflowSettingsUpdate(CustomModel):
    review_cadence: str | None = None
    default_feedback_visibility: str | None = None
    require_evidence_review: bool | None = None
    automatic_checkpoint_reminders: bool | None = None
    hr_validation_required: bool | None = None


class WorkflowSettingsRead(CustomModel):
    review_cadence: str
    default_feedback_visibility: str
    require_evidence_review: bool
    automatic_checkpoint_reminders: bool
    hr_validation_required: bool
    updated_at: datetime
