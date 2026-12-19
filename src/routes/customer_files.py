import logging
import os

import aiofiles
from fastapi import APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse

from controllers.customer_file_intake import CustomerFileIntake
from db.session import get_db
from helpers.config import Settings, get_settings
from modules.identity import Membership, MembershipRole
from modules.security import get_current_user
from sqlalchemy import select
from sqlalchemy.orm import Session
from models import ResponseSignal

logger = logging.getLogger("uvicorn.error")

customer_files_router = APIRouter(
    prefix="/api/v1/customer-files",
    tags=["api_v1", "customer_files"],
)


@customer_files_router.post("/upload/{business_id}")
async def upload_customer_file(
    business_id: str,
    file: UploadFile,
    app_settings: Settings = Depends(get_settings),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    membership = db.scalar(select(Membership).where(
        Membership.user_id == current_user.id, Membership.business_id == business_id))
    if membership is None or membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return JSONResponse(status_code=status.HTTP_403_FORBIDDEN, content={"signal": ResponseSignal.FORBIDDEN.value})
    controller = CustomerFileIntake()
    is_valid, result_signal = controller.check_customer_file(file=file)

    if not is_valid:
        code = status.HTTP_413_REQUEST_ENTITY_TOO_LARGE if result_signal == ResponseSignal.FILE_SIZE_EXCEEDED.value else status.HTTP_400_BAD_REQUEST
        return JSONResponse(status_code=code, content={"signal": result_signal})

    try:
        file_path, file_id = controller.reserve_storage_path(
            orig_file_name=file.filename or "customers",
            business_id=business_id,
        )
    except ValueError:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.BUSINESS_ID_NOT_VALID.value},
        )

    max_bytes = app_settings.CUSTOMER_FILE_MAX_MB * 1048576
    total_bytes = 0
    try:
        async with aiofiles.open(file_path, "wb") as output:
            while chunk := await file.read(app_settings.UPLOAD_CHUNK_BYTES):
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    await output.close()
                    os.remove(file_path)
                    return JSONResponse(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, content={"signal": ResponseSignal.FILE_SIZE_EXCEEDED.value})
                await output.write(chunk)
    except Exception as exc:
        logger.error("Error while uploading file: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": ResponseSignal.FILE_UPLOAD_FAILED.value},
        )

    return JSONResponse(
        content={
            "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
            "file_id": file_id,
        }
    )
