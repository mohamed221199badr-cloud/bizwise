"""Small in-process rate limiter for auth endpoints.

State lives in this process only, so limits reset on restart and are not
shared between workers. The interface is intentionally tiny so it can be
swapped for Redis later without changing route code.
"""
import time
from collections import defaultdict, deque
from threading import Lock

_lock = Lock()
_events: dict[str, deque[float]] = defaultdict(deque)


def _prune(key: str, window_seconds: int, now: float) -> deque[float]:
    events = _events[key]
    while events and events[0] <= now - window_seconds:
        events.popleft()
    return events


def is_limited(key: str, max_events: int, window_seconds: int) -> bool:
    now = time.monotonic()
    with _lock:
        return len(_prune(key, window_seconds, now)) >= max_events


def record(key: str, window_seconds: int) -> None:
    now = time.monotonic()
    with _lock:
        _prune(key, window_seconds, now).append(now)


def clear(key: str) -> None:
    with _lock:
        _events.pop(key, None)


def reset_all() -> None:
    """Test helper: clear all in-process limiter state."""
    with _lock:
        _events.clear()
