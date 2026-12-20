import json
import re
import time
import uuid

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from helpers.logging_config import business_id_var, get_logger, request_id_var, user_id_var
from models import ResponseSignal
from routes import auth, base, businesses, catalog, customer_files, customers, health, orders

app = FastAPI()
logger = get_logger("api")
SECURITY_STATUSES = {401, 403, 429}
SLOW_REQUEST_MS = 1000


def _route_template(request: Request) -> str:
    route = request.scope.get("route")
    return getattr(route, "path", None) or "unmatched"


@app.middleware("http")
async def log_every_response(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request_id_var.set(request_id)
    user_id_var.set("")
    # path_params is empty before routing; parse the business segment so
    # interior log lines carry business_id, not only the response line.
    match = re.search(r"/businesses/([^/]+)", request.url.path)
    business_id_var.set(match.group(1) if match else "")
    request.state.request_id = request_id
    request.state.started_at = time.perf_counter()
    started = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started) * 1000, 1)
    # Identity resolved once by the auth dependency, exposed on request.state.
    user_id_var.set(getattr(request.state, "user_id", "") or "")
    business_id_var.set(request.path_params.get("business_id", "") or business_id_var.get())
    signal = None
    body = getattr(response, "body", b"")
    if body:
        try:
            signal = json.loads(body).get("signal")
        except (ValueError, AttributeError):
            signal = None
    extra = {
        "method": request.method,
        "route": _route_template(request),
        "status": response.status_code,
        "duration_ms": duration_ms,
        "signal": signal,
    }
    if response.status_code >= 500:
        logger.error("response", extra=extra)
    elif response.status_code in SECURITY_STATUSES:
        logger.warning("response", extra={**extra, "security": True})
    else:
        logger.info("response", extra=extra)
    if duration_ms > SLOW_REQUEST_MS:
        logger.warning("slow_request", extra=extra)
    response.headers["X-Request-ID"] = request_id
    return response


app.include_router(base.base_router)
app.include_router(customer_files.customer_files_router)
app.include_router(health.health_router)
app.include_router(auth.auth_router)
app.include_router(businesses.businesses_router)
app.include_router(catalog.catalog_router)
app.include_router(orders.orders_router)
app.include_router(customers.customers_router)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Ordinary client error: info. The middleware logs the response itself.
    logger.info("validation_failed errors=%s", len(exc.errors()),
                extra={"method": request.method, "route": _route_template(request),
                       "status": 422, "signal": ResponseSignal.VALIDATION_FAILED.value})
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"signal": ResponseSignal.VALIDATION_FAILED.value},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    # No duplicate logging: the middleware records this response with its
    # severity (security warning for 401/403/429, info otherwise).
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
    # The one place unexpected errors are logged, with the stack trace.
    started = getattr(request.state, "started_at", None)
    logger.exception("unhandled_exception",
                     extra={"method": request.method, "route": _route_template(request),
                            "status": 500, "signal": ResponseSignal.INTERNAL_SERVER_ERROR.value,
                            "business_id": request.path_params.get("business_id", "") or business_id_var.get(),
                            "duration_ms": round((time.perf_counter() - started) * 1000, 1) if started else None})
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"signal": ResponseSignal.INTERNAL_SERVER_ERROR.value},
        headers={"X-Request-ID": request_id_var.get()},
    )
