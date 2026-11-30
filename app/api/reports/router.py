from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response

from app.api.dependencies import require_roles
from app.api.reports.schema import (
    OverviewReport,
    PerformanceReport,
    PeopleRiskReport,
)
from app.api.reports.service import ReportsService
from app.utils.common_utils import COMMON_DEPS, CustomResponse, success_response

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/overview", response_model=CustomResponse[OverviewReport])
def get_overview(
    common_deps: COMMON_DEPS,
) -> CustomResponse[OverviewReport]:
    report = ReportsService(common_deps).overview()
    return success_response(report)


@router.get(
    "/performance",
    response_model=CustomResponse[PerformanceReport],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def get_performance_report(
    common_deps: COMMON_DEPS,
    project_id: int | None = Query(default=None, ge=1),
) -> CustomResponse[PerformanceReport]:
    report = ReportsService(common_deps).performance(project_id)
    return success_response(report)


@router.get(
    "/people-risk",
    response_model=CustomResponse[PeopleRiskReport],
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def get_people_risk(
    common_deps: COMMON_DEPS,
) -> CustomResponse[PeopleRiskReport]:
    report = ReportsService(common_deps).people_risk()
    return success_response(report)


@router.get(
    "/performance.csv",
    dependencies=[Depends(require_roles("ADMIN", "MANAGER", "PROJECT_MANAGER"))],
)
def export_performance_csv(
    common_deps: COMMON_DEPS,
) -> Response:
    return ReportsService(common_deps).performance_csv()


@router.get("/audit-log.csv", dependencies=[Depends(require_roles("ADMIN"))])
def export_audit_log(
    common_deps: COMMON_DEPS,
) -> Response:
    return ReportsService(common_deps).audit_log_csv()
