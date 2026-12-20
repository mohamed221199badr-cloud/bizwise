"""Central structured logging: one JSON object per line to stdout.

Every response returned to the user is recorded. Severity: ordinary client
errors (400, 404, 422) at info; 401/403/429 at warning with security=true;
5xx at error. Never log passwords, tokens, cookies, authorization headers,
request bodies, or full phone numbers.
"""
import contextvars
import json
import logging
import sys
from datetime import datetime, timezone

request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="")
user_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("user_id", default="")
business_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("business_id", default="")

_FIELDS = ("method", "route", "status", "duration_ms", "signal", "security")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "") or request_id_var.get(),
            "user_id": getattr(record, "user_id", "") or user_id_var.get(),
            "business_id": getattr(record, "business_id", "") or business_id_var.get(),
        }
        for field in _FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info and record.exc_info[0] is not None:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


class ContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if not getattr(record, "request_id", ""):
            record.request_id = request_id_var.get()
        if not getattr(record, "user_id", ""):
            record.user_id = user_id_var.get()
        if not getattr(record, "business_id", ""):
            record.business_id = business_id_var.get()
        return True


_configured = False


def get_logger(name: str) -> logging.Logger:
    global _configured
    if not _configured:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        handler.addFilter(ContextFilter())
        root = logging.getLogger("bizwise")
        root.handlers = [handler]
        root.setLevel(logging.INFO)
        root.propagate = True
        _configured = True
    return logging.getLogger(f"bizwise.{name}")
