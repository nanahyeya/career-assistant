"""Bounded thread offloading and safe results for the existing MCP tools."""
import logging
import threading
from functools import wraps, partial

import anyio

LOGGER = logging.getLogger("career-assistant.stability")
# This deployment uses one process / one instance. Not a distributed lock.
_SLOTS = anyio.CapacityLimiter(8)
_WRITE_LOCK = threading.Lock()
_WRITE_TOOLS = {
    "save_my_profile", "save_job", "add_application", "update_my_application",
    "save_email_log", "create_calendar_event",
}


def _error(name, code, message):
    return {"status": "error", "tool": name, "error_code": code, "message": message}


def _invoke(func, args, kwargs):
    name = func.__name__
    is_write = name in _WRITE_TOOLS
    locked = False
    if is_write:
        locked = _WRITE_LOCK.acquire(timeout=2)
        if not locked:
            return _error(name, "SERVER_BUSY", "다른 저장 작업을 처리 중입니다. 이번 요청은 실행하지 않았습니다.")
    try:
        return func(*args, **kwargs)
    except Exception as error:
        # Do not log exception messages, URLs, request bodies, or credentials.
        LOGGER.warning("tool_failed name=%s type=%s", name, type(error).__name__)
        if is_write:
            return _error(name, "WRITE_OUTCOME_UNKNOWN", "저장 결과를 확인하지 못했습니다. 기존 데이터를 조회해 반영 여부를 확인하고 자동 재시도하지 마세요.")
        if isinstance(error, ValueError):
            return _error(name, "INVALID_INPUT", "조회 조건 또는 입력값을 확인해 주세요.")
        if isinstance(error, TimeoutError):
            return _error(name, "UPSTREAM_TIMEOUT", "외부 서비스 응답 시간이 초과되었습니다. 이번 조회를 완료하지 못했습니다.")
        return _error(name, "UPSTREAM_OR_INTERNAL_ERROR", "외부 서비스 또는 서버 처리 문제로 이번 조회를 완료하지 못했습니다.")
    finally:
        if locked:
            _WRITE_LOCK.release()


def safe_tool(func):
    """Retain name, signature and annotations for FastMCP's schema generation."""
    @wraps(func)
    async def wrapped(*args, **kwargs):
        acquired = False
        try:
            with anyio.move_on_after(2):
                await _SLOTS.acquire()
                acquired = True
            if not acquired:
                return _error(func.__name__, "SERVER_BUSY", "동시 요청이 많아 이번 작업을 시작하지 못했습니다.")
            # Wait for the worker to finish; don't abandon a running write or
            # release the concurrency slot while its underlying I/O continues.
            return await anyio.to_thread.run_sync(partial(_invoke, func, args, kwargs))
        finally:
            if acquired:
                _SLOTS.release()
    return wrapped
