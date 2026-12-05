from fastapi import APIRouter
from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    db_dialect = settings.database_url.split("://")[0].split("+")[0]
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "engine_version": settings.engine_version,
        "db_dialect": db_dialect,
    }
