from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import require_roles
from app.api.goals.schema import GoalCreate, GoalRead, GoalUpdate
from app.api.goals.service import GoalsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("", response_model=CustomResponse[list[GoalRead]])
def get_goals(
    common_deps: COMMON_DEPS,
    period: str | None = Query(default=None, max_length=50),
    employee_id: int | None = Query(default=None, ge=1),
) -> CustomResponse[list[GoalRead]]:
    goals = GoalsService(common_deps).get_goals(period, employee_id)
    return success_response(goals)


@router.post(
    "",
    response_model=CustomResponse[GoalRead],
    status_code=status.HTTP_201_CREATED,
)
def post_goal(
    payload: GoalCreate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GoalRead]:
    goal = GoalsService(common_deps).create_goal(payload)
    return success_response(goal, "Goal created successfully")


@router.put("/{goal_id}", response_model=CustomResponse[GoalRead])
def put_goal(
    goal_id: int,
    payload: GoalUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GoalRead]:
    goal = GoalsService(common_deps).update_goal(goal_id, payload)
    return success_response(goal, "Goal updated successfully")


@router.post(
    "/{goal_id}/approve",
    response_model=CustomResponse[GoalRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def approve_goal(
    goal_id: int,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GoalRead]:
    goal = GoalsService(common_deps).approve_goal(goal_id)
    return success_response(goal, "Goal approved")


@router.post(
    "/{goal_id}/request-changes",
    response_model=CustomResponse[GoalRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def request_goal_changes(
    goal_id: int,
    payload: GoalUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GoalRead]:
    goal = GoalsService(common_deps).request_changes(goal_id, payload)
    return success_response(goal, "Goal changes requested")


@router.post(
    "/{goal_id}/evaluate",
    response_model=CustomResponse[GoalRead],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def evaluate_goal(
    goal_id: int,
    payload: GoalUpdate,
    common_deps: COMMON_DEPS,
) -> CustomResponse[GoalRead]:
    goal = GoalsService(common_deps).evaluate_goal(goal_id, payload)
    return success_response(goal, "Goal evaluated")
