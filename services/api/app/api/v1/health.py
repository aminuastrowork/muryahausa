from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_db
from app.core.storage import StorageBackend, get_storage
from app.schemas.v1 import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    session: AsyncSession = Depends(get_db),
    storage: StorageBackend = Depends(get_storage),
) -> HealthResponse:
    db_status = "ok"
    try:
        await session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        db_status = "error"

    storage_status = "ok" if storage.check_health() else "degraded"
    overall = "ok" if db_status == "ok" else "error"
    return HealthResponse(status=overall, database=db_status, storage=storage_status)
