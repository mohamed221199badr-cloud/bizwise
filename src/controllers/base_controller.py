import random
import string

from fastapi.responses import JSONResponse

from helpers.config import get_settings
from models import ResponseSignal


class BaseController:
    """Shared foundation every controller inherits.

    One place for settings access, ResponseSignal replies, and small
    reusable helpers, so each feature controller only writes its own logic.
    """

    def __init__(self):
        self.app_settings = get_settings()

    def signal_response(self, signal: ResponseSignal, status_code: int = 200, **payload) -> JSONResponse:
        return JSONResponse(status_code=status_code, content={"signal": signal.value, **payload})

    def random_token(self, length: int = 12) -> str:
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))
