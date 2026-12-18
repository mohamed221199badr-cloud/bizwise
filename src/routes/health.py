from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from db.session import get_db
from models import ResponseSignal

health_router = APIRouter(prefix="/api/v1", tags=["api_v1", "health"])


@health_router.get("/health/database")
def database_health(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"signal": ResponseSignal.DATABASE_CONNECTION_FAILED.value},
        )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"signal": ResponseSignal.DATABASE_CONNECTION_SUCCESS.value},
    )
