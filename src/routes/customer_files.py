import logging

import aiofiles
from fastapi import APIRouter, Depends, UploadFile, status
from fastapi.responses import JSONResponse

from controllers.customer_file_intake import CustomerFileIntake
from helpers.config import Settings, get_settings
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
):
    controller = CustomerFileIntake()
    is_valid, result_signal = controller.check_customer_file(file=file)

    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"signal": result_signal},
        )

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

    try:
        async with aiofiles.open(file_path, "wb") as output:
            while chunk := await file.read(app_settings.UPLOAD_CHUNK_BYTES):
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
