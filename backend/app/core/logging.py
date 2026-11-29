# ===== Yeh file kya karti hai =====
# Logging: har request ki ek JSON line print hoti hai.
# Dhyan do: request body, resume ya password kabhi log nahi hote.

"""Structured JSON logging. Request bodies, resumes and secrets are never logged."""

import json
import logging
import sys
import time
import uuid

from fastapi import FastAPI, Request

_RESERVED = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime", "taskName"}


# Log message ko JSON text me badalta hai.
class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


# Program start hote hi logging setup karta hai.
def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    # httpx logs full URLs at INFO; keep it quiet.
    logging.getLogger("httpx").setLevel(logging.WARNING)


# Middleware: har request se pehle/baad chalta hai aur time napta hai.
def add_request_logging(app: FastAPI) -> None:
    logger = logging.getLogger("prepforge.request")

    @app.middleware("http")
    async def _log_requests(request: Request, call_next):
        # Har request ka ek unique id - debugging me kaam aata hai.
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        start = time.perf_counter()
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        logger.info(
            "request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            },
        )
        return response
