import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request, Response

logger = logging.getLogger("insure_digitizer.requests")


def register_request_logging(app: FastAPI) -> None:
    """Attach PII-safe request logging and X-Request-ID tracing middleware."""

    @app.middleware("http")
    async def log_requests(request: Request, call_next) -> Response:
        request_id = str(uuid4())
        request.state.request_id = request_id
        start_time = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            latency_ms = (time.perf_counter() - start_time) * 1000
            # Never log request bodies, query strings, or holder/nominee fields.
            logger.info(
                "request_id=%s method=%s path=%s status_code=%d latency_ms=%.2f",
                request_id,
                request.method,
                request.url.path,
                status_code,
                latency_ms,
            )
