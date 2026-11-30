from fastapi import HTTPException
from app.api.common import audit, validate_string_length
from app.api.goals.schema import GoalCreate, GoalUpdate
from app.models.goal import Goal
from app.models.user import User
from app.utils.common_utils import CommonDependencies


class GoalsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def get_goals(self, period: str | None, employee_id: int | None) -> list[Goal]:
        return Goal.list_for_user(self.db, self.actor, period, employee_id)

    def create_goal(self, payload: GoalCreate) -> Goal:
        validate_string_length(payload.title, "title", 1, 255)
        validate_string_length(payload.period, "period", 1, 50)
        goal = Goal.create(self.db, employee_id=self.actor.id, **payload.model_dump())
        audit(self.db, self.actor.id, "goal", goal.id, "submitted")
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def update_goal(self, goal_id: int, payload: GoalUpdate) -> Goal:
        goal = self._get_goal(goal_id)
        self._require_goal_access(goal)
        values = payload.model_dump(exclude_unset=True)
        if "title" in values:
            validate_string_length(values["title"], "title", 1, 255)
        if values.get("progress") is not None and not 0 <= values["progress"] <= 100:
            raise HTTPException(
                status_code=422, detail="progress must be between 0 and 100"
            )
        if any(values.get(key) is None for key in ("title", "progress") if key in values):
            raise HTTPException(status_code=422, detail="title and progress cannot be null")
        if self.actor.id == goal.employee_id and "reviewer_comment" in values:
            raise HTTPException(status_code=403, detail="Only a reviewer can change reviewer comments")
        if self.actor.id == goal.employee_id and goal.status not in {
            "SUBMITTED", "CHANGES_REQUESTED", "ACTIVE"
        }:
            raise HTTPException(status_code=409, detail="This goal can no longer be edited")
        if self.actor.id == goal.employee_id and goal.status == "ACTIVE" and any(
            key in values for key in ("title", "description")
        ):
            raise HTTPException(
                status_code=409,
                detail="Active goals can only have their progress updated",
            )
        for key, value in values.items():
            setattr(goal, key, value)
        if self.actor.id == goal.employee_id and goal.status == "CHANGES_REQUESTED":
            goal.status = "SUBMITTED"
            goal.reviewer_comment = None
        audit(self.db, self.actor.id, "goal", goal.id, "updated")
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def approve_goal(self, goal_id: int) -> Goal:
        goal = self._get_goal(goal_id)
        self._require_manager_access(goal)
        if goal.status != "SUBMITTED":
            raise HTTPException(status_code=409, detail="Only submitted goals can be approved")
        goal.status = "ACTIVE"
        goal.reviewer_id = self.actor.id
        audit(self.db, self.actor.id, "goal", goal.id, "approved")
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def request_changes(self, goal_id: int, payload: GoalUpdate) -> Goal:
        goal = self._get_goal(goal_id)
        self._require_manager_access(goal)
        if not payload.reviewer_comment:
            raise HTTPException(status_code=422, detail="A reviewer comment is required")
        goal.status = "CHANGES_REQUESTED"
        goal.reviewer_id = self.actor.id
        goal.reviewer_comment = payload.reviewer_comment
        audit(self.db, self.actor.id, "goal", goal.id, "changes_requested")
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def evaluate_goal(self, goal_id: int, payload: GoalUpdate) -> Goal:
        goal = self._get_goal(goal_id)
        self._require_manager_access(goal)
        if goal.status != "ACTIVE":
            raise HTTPException(status_code=409, detail="Only active goals can be evaluated")
        if payload.progress is not None and not 0 <= payload.progress <= 100:
            raise HTTPException(
                status_code=422, detail="progress must be between 0 and 100"
            )
        if payload.progress is not None:
            goal.progress = payload.progress
        goal.reviewer_comment = payload.reviewer_comment
        if goal.progress == 100:
            goal.status = "COMPLETED"
        audit(self.db, self.actor.id, "goal", goal.id, "evaluated")
        self.db.commit()
        self.db.refresh(goal)
        return goal

    def _get_goal(self, goal_id: int) -> Goal:
        goal = Goal.get_by_id(self.db, goal_id)
        if goal is None:
            raise HTTPException(status_code=404, detail="Goal not found")
        return goal

    def _require_goal_access(self, goal: Goal) -> None:
        if not Goal.is_managed_by(self.db, goal, self.actor):
            raise HTTPException(status_code=403, detail="Forbidden")
        if self.actor.id != goal.employee_id and self.actor.role not in {
            "ADMIN", "MANAGER", "PROJECT_MANAGER"
        }:
            raise HTTPException(status_code=403, detail="Forbidden")

    def _require_manager_access(self, goal: Goal) -> None:
        if self.actor.role not in {"ADMIN", "MANAGER", "PROJECT_MANAGER"}:
            raise HTTPException(status_code=403, detail="Only managers can review goals")
        if not Goal.is_managed_by(self.db, goal, self.actor):
            raise HTTPException(status_code=403, detail="You cannot manage this goal")
