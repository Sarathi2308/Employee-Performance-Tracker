import csv
from datetime import date
from io import StringIO

from fastapi.responses import Response
from app.models.audit_log import AuditLog
from app.models.project import Project
from app.models.project_member import ProjectMember
from app.models.review import Review
from app.models.review_period import ReviewPeriod
from app.models.user import User
from app.utils.common_utils import CommonDependencies


class ReportsService:
    def __init__(self, common_deps: CommonDependencies) -> None:
        self.db = common_deps.db
        self.actor = common_deps.actor

    def overview(self) -> dict[str, object]:
        projects = Project.list_active_for_user(self.db, self.actor)
        project_ids = {project.id for project in projects}
        assignments = ProjectMember.list_active_for_projects(self.db, project_ids)
        if self.actor.role == "EMPLOYEE":
            assignments = [
                member for member in assignments if member.employee_id == self.actor.id
            ]
        reviews = Review.list_for_projects(
            self.db,
            project_ids,
            statuses=("FINALIZED", "ACKNOWLEDGED"),
            employee_id=self.actor.id if self.actor.role == "EMPLOYEE" else None,
            require_score=True,
        )
        active_period = ReviewPeriod.get_active(self.db)
        active_period_reviews = (
            Review.list_for_projects(
                self.db,
                project_ids,
                employee_id=self.actor.id if self.actor.role == "EMPLOYEE" else None,
                period_id=active_period.id,
            )
            if active_period
            else []
        )
        rated_keys = {
            (review.project_id, review.employee_id)
            for review in active_period_reviews
            if review.status != "DRAFT"
        }
        project_by_id = {project.id: project for project in projects}
        user_ids = {member.employee_id for member in assignments}
        user_ids.update(review.employee_id for review in reviews)
        users = {user.id: user for user in User.get_by_ids(self.db, user_ids)}
        pending_assignments = [
            {
                "employee_id": member.employee_id,
                "employee_name": users[member.employee_id].full_name,
                "project_id": member.project_id,
                "project_name": project_by_id[member.project_id].name,
            }
            for member in assignments
            if (member.project_id, member.employee_id) not in rated_keys
        ]
        priority_order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        priority_projects = sorted(
            projects,
            key=lambda project: (
                priority_order.get(project.priority, 3),
                project.end_date or project.start_date or date.max,
            ),
        )[:2]
        score_distribution = {str(score): 0 for score in range(1, 6)}
        for review in reviews:
            score_distribution[
                str(min(5, max(1, round(review.overall_score))))
            ] += 1
        recent_reviews = sorted(
            reviews,
            key=lambda review: review.finalized_at or review.created_at,
            reverse=True,
        )[:5]
        return {
            "active_projects": len(projects),
            "assigned_developers": len({member.employee_id for member in assignments}),
            "average_rating": round(
                sum(review.overall_score for review in reviews) / len(reviews), 2
            )
            if reviews
            else None,
            "ratings_due": len(pending_assignments),
            "completed_reviews": len(reviews),
            "priority_projects": [
                {
                    "id": project.id,
                    "name": project.name,
                    "client_name": project.client_name,
                    "priority": project.priority,
                    "end_date": project.end_date,
                }
                for project in priority_projects
            ],
            "needs_attention": pending_assignments,
            "recent_feedback": [
                {
                    "review_id": review.id,
                    "project_name": project_by_id[review.project_id].name,
                    "employee_name": users[review.employee_id].full_name,
                    "overall_score": review.overall_score,
                    "finalized_at": review.finalized_at,
                }
                for review in recent_reviews
            ],
            "rating_distribution": score_distribution,
        }

    def performance(self, project_id: int | None = None) -> dict[str, object]:
        reviews = Review.list_for_performance_report(
            self.db,
            project_manager_id=(
                self.actor.id if self.actor.role == "PROJECT_MANAGER" else None
            ),
            project_id=project_id,
        )
        distribution = {str(score): 0 for score in range(1, 6)}
        competency_totals: dict[str, list[int]] = {
            key: [] for key in ("DELIVERY", "PROBLEM_SOLVING", "COLLABORATION", "IMPACT")
        }
        project_scores: dict[int, list[float]] = {}
        for review in reviews:
            if review.overall_score is not None:
                distribution[
                    str(min(5, max(1, round(review.overall_score))))
                ] += 1
                project_scores.setdefault(review.project_id, []).append(
                    review.overall_score
                )
            for key in competency_totals:
                if key in (review.ratings or {}):
                    competency_totals[key].append(review.ratings[key])
        projects = {
            project.id: project
            for project in Project.get_by_ids(self.db, set(project_scores))
        }
        scored_reviews = [
            review for review in reviews if review.overall_score is not None
        ]
        return {
            "total_reviews": len(reviews),
            "average_score": round(
                sum(review.overall_score for review in scored_reviews)
                / max(1, len(scored_reviews)),
                2,
            )
            if reviews
            else None,
            "flagged_reviews": sum(bool(review.delivery_flags) for review in reviews),
            "rating_distribution": distribution,
            "competency_averages": {
                key: round(sum(scores) / len(scores), 2) if scores else None
                for key, scores in competency_totals.items()
            },
            "average_by_project": [
                {
                    "project_id": project_id,
                    "project_name": projects[project_id].name,
                    "average_score": round(sum(scores) / len(scores), 2),
                    "review_count": len(scores),
                }
                for project_id, scores in project_scores.items()
            ],
            "reviews": [
                {
                    "id": item.id,
                    "project_id": item.project_id,
                    "employee_id": item.employee_id,
                    "reviewer_id": item.reviewer_id,
                    "period_id": item.period_id,
                    "overall_score": item.overall_score,
                    "delivery_flags": item.delivery_flags,
                    "finalized_at": item.finalized_at,
                }
                for item in reviews
            ],
        }

    def people_risk(self) -> dict[str, object]:
        employees = User.list_active_employees_for_reports(
            self.db,
            manager_id=self.actor.id if self.actor.role == "MANAGER" else None,
            project_manager_id=(
                self.actor.id if self.actor.role == "PROJECT_MANAGER" else None
            ),
        )
        people = []
        for employee in employees:
            reviews = Review.list_for_employee_reports(
                self.db,
                employee.id,
                project_manager_id=(
                    self.actor.id if self.actor.role == "PROJECT_MANAGER" else None
                ),
            )
            scores = [
                review.overall_score
                for review in reviews
                if review.overall_score is not None
            ]
            flags = sum(len(review.delivery_flags or []) for review in reviews)
            average = round(sum(scores) / len(scores), 2) if scores else None
            risk = (
                "HIGH"
                if flags >= 2 or (average is not None and average < 3 and flags > 0)
                else "WATCH"
                if flags or (average is not None and average < 3)
                else "LOW"
            )
            assignments = ProjectMember.list_active_for_employee(
                self.db,
                employee.id,
                project_manager_id=(
                    self.actor.id if self.actor.role == "PROJECT_MANAGER" else None
                ),
            )
            people.append(
                {
                    "employee_id": employee.id,
                    "name": employee.full_name,
                    "job_title": employee.job_title,
                    "project_count": len({assignment.project_id for assignment in assignments}),
                    "average_rating": average,
                    "flag_incidents": flags,
                    "risk_level": risk,
                }
            )
        return {"people": people}

    def performance_csv(self) -> Response:
        report = self.performance()
        stream = StringIO()
        writer = csv.writer(stream)
        writer.writerow(
            [
                "review_id",
                "project_id",
                "employee_id",
                "reviewer_id",
                "period_id",
                "score",
                "flags",
            ]
        )
        for item in report["reviews"]:
            writer.writerow(
                [
                    item["id"],
                    item["project_id"],
                    item["employee_id"],
                    item["reviewer_id"],
                    item["period_id"],
                    item["overall_score"],
                    "|".join(item["delivery_flags"] or []),
                ]
            )
        return Response(
            stream.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="performance-report.csv"'},
        )

    def audit_log_csv(self) -> Response:
        entries = AuditLog.list_latest(self.db)
        stream = StringIO()
        writer = csv.writer(stream)
        writer.writerow(
            ["id", "actor_id", "entity_type", "entity_id", "action", "created_at"]
        )
        for item in entries:
            writer.writerow(
                [
                    item.id,
                    item.actor_id,
                    item.entity_type,
                    item.entity_id,
                    item.action,
                    item.created_at,
                ]
            )
        return Response(
            stream.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="audit-log.csv"'},
        )
