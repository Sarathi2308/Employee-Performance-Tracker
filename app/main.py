from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.auth.router import router as auth_router
from app.api.goals.router import router as goals_router
from app.api.health.router import router as health_router
from app.api.notifications.router import router as notifications_router
from app.api.projects.router import router as projects_router
from app.api.reports.router import router as reports_router
from app.api.reviews.router import router as reviews_router
from app.api.settings.router import router as settings_router
from app.api.users.router import router as users_router
from app.config import get_settings
from app.database.main.mysql import get_engine
from app.exception import (
    AppException,
    app_exception_handler,
    http_exception_handler,
    request_validation_exception_handler,
)
from app.log import configure_logging
from app.models import Base

configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=get_engine())
    yield


app = FastAPI(
    title=settings.app_name,
    debug=settings.debug,
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(
    RequestValidationError, request_validation_exception_handler
)
for router in (
    health_router,
    auth_router,
    users_router,
    projects_router,
    reviews_router,
    goals_router,
    settings_router,
    reports_router,
    notifications_router,
):
    app.include_router(router, prefix="/api/v1")
