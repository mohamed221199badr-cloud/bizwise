from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from helpers.config import Settings, get_settings
from models import ResponseSignal

base_router = APIRouter(prefix="/api/v1", tags=["api_v1"])


@base_router.get("/")
async def welcome(app_settings: Settings = Depends(get_settings)):
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "signal": ResponseSignal.APP_WELCOME.value,
            "app_name": app_settings.APP_NAME,
            "app_version": app_settings.APP_VERSION,
        },
    )
