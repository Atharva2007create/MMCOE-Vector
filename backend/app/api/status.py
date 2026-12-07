from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.db.session import check_database
from app.schemas.status import Health, ProjectStatus, Readiness

router = APIRouter()
v1_router = APIRouter(prefix="/api/v1")


def database_ready(request: Request) -> bool:
    return check_database(request.app.state.engine)


DatabaseReady = Annotated[bool, Depends(database_ready)]


@router.get("/health")
def health() -> Health:
    return Health(status="ok")


@router.get("/ready", responses={503: {"model": Readiness}})
def ready(response: Response, ready_database: DatabaseReady) -> Readiness:
    if not ready_database:
        response.status_code = 503
    return Readiness(
        status="ready" if ready_database else "unavailable", database_ready=ready_database
    )


@v1_router.get("/status")
def status(request: Request, ready_database: DatabaseReady) -> ProjectStatus:
    settings = request.app.state.settings
    return ProjectStatus(
        name=settings.app_name,
        version=settings.app_version,
        environment=settings.app_env,
        phase=0,
        status="ready" if ready_database else "unavailable",
        database_ready=ready_database,
    )
