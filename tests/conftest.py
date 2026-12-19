import os
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-for-tests-only")


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    try:
        from modules import rate_limit
        rate_limit.reset_all()
    except Exception:
        pass
    yield
