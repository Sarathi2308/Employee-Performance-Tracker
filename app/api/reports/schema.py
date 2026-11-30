from typing import Any

from app.utils.common_utils import CustomModel


class OverviewReport(CustomModel):
    active_projects: int
    assigned_developers: int
    average_rating: float | None
    ratings_due: int
    completed_reviews: int
    priority_projects: list[dict[str, Any]]
    needs_attention: list[dict[str, Any]]
    recent_feedback: list[dict[str, Any]]
    rating_distribution: dict[str, int]


class PerformanceReport(CustomModel):
    total_reviews: int
    average_score: float | None
    flagged_reviews: int
    rating_distribution: dict[str, int]
    competency_averages: dict[str, float | None]
    average_by_project: list[dict[str, Any]]
    reviews: list[dict[str, Any]]


class PeopleRiskReport(CustomModel):
    people: list[dict[str, Any]]
