from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from models import ResponseSignal
from routes import auth, base, businesses, catalog, customer_files, health, orders

app = FastAPI()
app.include_router(base.base_router)
app.include_router(customer_files.customer_files_router)
app.include_router(health.health_router)
app.include_router(auth.auth_router)
app.include_router(businesses.businesses_router)
app.include_router(catalog.catalog_router)
app.include_router(orders.orders_router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"signal": ResponseSignal.VALIDATION_FAILED.value},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    if isinstance(exc.detail, dict) and "signal" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
    signal = (
        ResponseSignal.ROUTE_NOT_FOUND
        if exc.status_code == status.HTTP_404_NOT_FOUND
        else ResponseSignal.INTERNAL_SERVER_ERROR
    )
    return JSONResponse(
        status_code=exc.status_code,
        content={"signal": signal.value},
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def internal_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"signal": ResponseSignal.INTERNAL_SERVER_ERROR.value},
    )
