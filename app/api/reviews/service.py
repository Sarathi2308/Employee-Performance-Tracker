from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from app.api.common import audit, validate_string_length
from app.api.reviews.schema import (
    EmployeeResponse,
    GrowthActionCreate,
    GrowthActionUpdate,
    ReviewCreate,
    ReviewDraftUpdate,
    ReviewPeriodCreate,
)
from app.models.growth_action import GrowthAction
from app.models.notification import Notification
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.review import Review
from app.models.review_period import ReviewPeriod
from app.models.user import User
from app.models.workspace_settings import WorkspaceSettings
from app.utils.common_utils import CommonDependencies

RATING_KEYS = {"DELIVERY", "PROBLEM_SOLVING", "COLLABORATION", "IMPACT"}
DELIVERY_FLAGS = {
    "DEVIATION_FROM_PLAN",
    "ERRORS_IN_WORK",
    "MISCOMMUNICATION",
    "MISSED_CHECKLIST_OR_PROCESS",
}
GROWTH_ACTION_STATUSES = {"OPEN", "IN_PROGRESS", "COMPLETED", "CANCELLED"}


class ReviewsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_review(self, review_id: int) -> Review:
        review = Review.get_by_id(self.db, review_id)
        if review is None:
            raise HTTPException(status_code=404, detail="Review not found")
        return review

    def ensure_access(self, review: Review) -> None:
        if (
            self.actor.role in {"ADMIN", "MANAGER"}
            or self.actor.id in {review.employee_id, review.reviewer_id}
        ):
            return
        project = Project.get_by_id(self.db, review.project_id)
        if (
            self.actor.role == "PROJECT_MANAGER"
            and project is not None
            and project.project_manager_id == self.actor.id
        ):
            return
        raise HTTPException(status_code=403, detail="You cannot access this review")

    def get_accessible_review(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        self.ensure_access(review)
        return review

    def get_all(
        self, employee_id: int | None, review_status: str | None
    ) -> list[Review]:
        return Review.list_for_user(
            self.db, self.actor, employee_id, review_status
        )

    def get_periods(self) -> list[ReviewPeriod]:
        return ReviewPeriod.list_all(self.db)

    def create_period(self, payload: ReviewPeriodCreate) -> ReviewPeriod:
        validate_string_length(payload.name, "name", 1, 100)
        if payload.end_date < payload.start_date:
            raise HTTPException(status_code=422, detail="end_date must be on or after start_date")
        try:
            period = ReviewPeriod.create(self.db, **payload.model_dump())
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(status_code=409, detail="Review period name already exists") from exc
        audit(self.db, self.actor.id, "review_period", period.id, "created")
        self.db.commit()
        self.db.refresh(period)
        return period

    def create_review(self, payload: ReviewCreate) -> Review:
        validate_string_length(payload.review_type, "review_type", max_length=30)
        project = Project.get_by_id(self.db, payload.project_id)
        if project is None:
            raise HTTPException(status_code=404, detail="Project not found")
        if self.actor.role == "EMPLOYEE":
            raise HTTPException(status_code=403, detail="Employees cannot create reviews")
        if self.actor.role == "PROJECT_MANAGER" and project.project_manager_id != self.actor.id:
            raise HTTPException(status_code=403, detail="You do not manage this project")
        if not ProjectMember.has_active_assignment(
            self.db, project.id, payload.employee_id
        ):
            raise HTTPException(
                status_code=422,
                detail="Employee must be active and assigned to the project",
            )
        employee = User.get_by_id(self.db, payload.employee_id)
        period = ReviewPeriod.get_by_id(self.db, payload.period_id)
        if employee is None or employee.status != "ACTIVE":
            raise HTTPException(
                status_code=422,
                detail="Employee must be active and assigned to the project",
            )
        if period is None or not period.active:
            raise HTTPException(status_code=422, detail="Review period is missing or inactive")
        if self.actor.role == "MANAGER" and employee.manager_id != self.actor.id:
            raise HTTPException(status_code=403, detail="Managers can only review direct reports")
        try:
            review = Review.create(
                self.db,
                **payload.model_dump(),
                reviewer_id=self.actor.id,
                ratings={},
                delivery_flags=[],
                status="DRAFT",
            )
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=409,
                detail="A review already exists for this period and type",
            ) from exc
        audit(self.db, self.actor.id, "review", review.id, "draft_created")
        self.db.commit()
        self.db.refresh(review)
        return review

    def update_draft(self, review_id: int, payload: ReviewDraftUpdate) -> Review:
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the reviewer can edit this review")
        if review.status != "DRAFT":
            raise HTTPException(status_code=409, detail="Only draft reviews can be edited")
        values = payload.model_dump(exclude_unset=True)
        if values.get("ratings", {}) is None:
            raise HTTPException(status_code=422, detail="ratings cannot be null")
        if values.get("ratings") is not None:
            invalid_keys = set(values["ratings"]) - RATING_KEYS
            if invalid_keys:
                raise HTTPException(
                    status_code=422,
                    detail="Ratings contain an unknown competency",
                )
            if any(value < 1 or value > 5 for value in values["ratings"].values()):
                raise HTTPException(status_code=422, detail="Ratings must be between 1 and 5")
            review.ratings = {**(review.ratings or {}), **values.pop("ratings")}
        if values.get("delivery_flags") is not None:
            if set(values["delivery_flags"]) - DELIVERY_FLAGS:
                raise HTTPException(status_code=422, detail="Invalid delivery flag")
        if values.get("delivery_flags") is None and "delivery_flags" in values:
            values["delivery_flags"] = []
        if values.get("evidence_reviewed") is None and "evidence_reviewed" in values:
            raise HTTPException(status_code=422, detail="evidence_reviewed cannot be null")
        for key, value in values.items():
            setattr(review, key, value)
        audit(self.db, self.actor.id, "review", review.id, "draft_updated")
        self.db.commit()
        self.db.refresh(review)
        return review

    def submit(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the reviewer can submit this review")
        if review.status != "DRAFT":
            raise HTTPException(status_code=409, detail="Only draft reviews can be submitted")
        if set(review.ratings or {}) != RATING_KEYS:
            raise HTTPException(status_code=422, detail="Provide a 1-5 rating for all four competencies")
        if not review.what_went_well or len(review.what_went_well.strip()) < 12:
            raise HTTPException(status_code=422, detail="Add at least 12 characters describing specific work")
        settings = WorkspaceSettings.get_singleton(self.db)
        evidence_review_required = settings is None or settings.require_evidence_review
        if evidence_review_required and not review.evidence_reviewed:
            raise HTTPException(status_code=422, detail="Confirm that the original evidence was reviewed")
        review.overall_score = round(sum(review.ratings.values()) / len(RATING_KEYS), 2)
        review.status = "PENDING_EMPLOYEE"
        Notification.create(
            self.db,
            user_id=review.employee_id,
            title="Project feedback is ready",
            message=f"Your reviewer submitted feedback for review #{review.id}.",
        )
        audit(self.db, self.actor.id, "review", review.id, "submitted")
        self.db.commit()
        self.db.refresh(review)
        return review

    def respond(self, review_id: int, payload: EmployeeResponse) -> Review:
        validate_string_length(payload.employee_response, "employee_response", 1, 5000)
        review = self.get_review(review_id)
        if review.employee_id != self.actor.id:
            raise HTTPException(status_code=403, detail="Only the reviewed employee can respond")
        if review.status != "PENDING_EMPLOYEE":
            raise HTTPException(
                status_code=409,
                detail="This review is not awaiting an employee response",
            )
        review.employee_response = payload.employee_response
        review.status = "EMPLOYEE_RESPONDED"
        Notification.create(
            self.db,
            user_id=review.reviewer_id,
            title="Employee responded to feedback",
            message=f"The employee responded to review #{review.id}.",
        )
        audit(self.db, self.actor.id, "review", review.id, "employee_responded")
        self.db.commit()
        self.db.refresh(review)
        return review

    def mark_discussed(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the reviewer can record the discussion")
        if review.status != "EMPLOYEE_RESPONDED":
            raise HTTPException(
                status_code=409,
                detail="The employee must respond before discussion is recorded",
            )
        settings = WorkspaceSettings.get_singleton(self.db)
        hr_validation_required = settings is None or settings.hr_validation_required
        if hr_validation_required and not review.hr_validated:
            raise HTTPException(
                status_code=409,
                detail="An administrator must validate this review first",
            )
        review.discussed = True
        audit(self.db, self.actor.id, "review", review.id, "discussion_recorded")
        self.db.commit()
        self.db.refresh(review)
        return review

    def validate(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        if self.actor.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Only an administrator can validate a review")
        if review.status != "EMPLOYEE_RESPONDED":
            raise HTTPException(
                status_code=409,
                detail="The employee must respond before HR validation",
            )
        review.hr_validated = True
        audit(self.db, self.actor.id, "review", review.id, "hr_validated")
        self.db.commit()
        self.db.refresh(review)
        return review

    def acknowledge(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        if review.employee_id != self.actor.id:
            raise HTTPException(status_code=403, detail="Only the reviewed employee can acknowledge")
        if review.status != "EMPLOYEE_RESPONDED" or not review.discussed:
            raise HTTPException(
                status_code=409,
                detail="The discussion must be recorded before acknowledgement",
            )
        review.status = "ACKNOWLEDGED"
        review.acknowledged_at = datetime.now(UTC)
        audit(self.db, self.actor.id, "review", review.id, "acknowledged")
        self.db.commit()
        self.db.refresh(review)
        return review

    def finalize(self, review_id: int) -> Review:
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role != "ADMIN":
            raise HTTPException(status_code=403, detail="Only the reviewer can finalize this review")
        if review.status != "ACKNOWLEDGED":
            raise HTTPException(
                status_code=409,
                detail="The employee must acknowledge before finalization",
            )
        review.status = "FINALIZED"
        review.finalized_at = datetime.now(UTC)
        audit(self.db, self.actor.id, "review", review.id, "finalized")
        self.db.commit()
        self.db.refresh(review)
        return review

    def get_growth_actions(self, review_id: int) -> list[GrowthAction]:
        review = self.get_review(review_id)
        self.ensure_access(review)
        return GrowthAction.list_for_review(self.db, review_id)

    def create_growth_action(
        self, review_id: int, payload: GrowthActionCreate
    ) -> GrowthAction:
        validate_string_length(payload.action, "action", 1, 5000)
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role not in {"ADMIN", "MANAGER"}:
            raise HTTPException(status_code=403, detail="Only the reviewer can add growth actions")
        if review.status == "FINALIZED":
            raise HTTPException(status_code=409, detail="Finalized reviews cannot be changed")
        owner = User.get_by_id(self.db, payload.owner_id)
        if owner is None or owner.status != "ACTIVE":
            raise HTTPException(status_code=422, detail="Action owner must be an active user")
        action = GrowthAction.create(
            self.db, review_id=review.id, **payload.model_dump()
        )
        audit(self.db, self.actor.id, "growth_action", action.id, "created")
        self.db.commit()
        self.db.refresh(action)
        return action

    def update_growth_action(
        self, action_id: int, payload: GrowthActionUpdate
    ) -> GrowthAction:
        values = payload.model_dump(exclude_unset=True)
        if "action" in values:
            if values["action"] is None:
                raise HTTPException(status_code=422, detail="action cannot be null")
            validate_string_length(values["action"], "action", 1, 5000)
        if "status" in values and values["status"] is None:
            raise HTTPException(status_code=422, detail="status cannot be null")
        if values.get("status") is not None and values["status"] not in GROWTH_ACTION_STATUSES:
            raise HTTPException(status_code=422, detail="Invalid growth action status")
        action = GrowthAction.get_by_id(self.db, action_id)
        if action is None:
            raise HTTPException(status_code=404, detail="Growth action not found")
        review = self.get_review(action.review_id)
        self.ensure_access(review)
        if self.actor.role not in {"ADMIN", "MANAGER"} and action.owner_id != self.actor.id:
            raise HTTPException(
                status_code=403,
                detail="Only the action owner or a manager can update it",
            )
        for key, value in values.items():
            setattr(action, key, value)
        audit(self.db, self.actor.id, "growth_action", action.id, "updated")
        self.db.commit()
        self.db.refresh(action)
        return action

    def send_reminder(self, review_id: int) -> dict[str, str]:
        review = self.get_review(review_id)
        self.ensure_access(review)
        if review.reviewer_id != self.actor.id and self.actor.role not in {"ADMIN", "MANAGER"}:
            raise HTTPException(status_code=403, detail="Only the reviewer can send a reminder")
        Notification.create(
            self.db,
            user_id=review.employee_id,
            title="Project feedback reminder",
            message=f"Please review and respond to feedback #{review.id}.",
        )
        self.db.commit()
        return {"message": "Reminder sent"}
