import logging
from collections.abc import Sequence
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("insure_digitizer.errors")

REQUEST_LOCATIONS = {"body", "query", "path", "header", "cookie"}
VALUE_ERROR_PREFIX = "Value error, "


def _get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    if not request_id:
        request_id = str(uuid4())
        request.state.request_id = request_id
    return request_id


def _format_field(loc: Sequence[str | int]) -> str:
    parts = [str(part) for part in loc]
    if parts and parts[0] in REQUEST_LOCATIONS:
        parts = parts[1:]
    return ".".join(parts) if parts else "body"


def _format_message(message: str) -> str:
    return message.removeprefix(VALUE_ERROR_PREFIX)


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Return a clean, consistent 422 envelope without raw input payloads."""
    request_id = _get_request_id(request)
    details = [
        {
            "field": _format_field(err.get("loc", ())),
            "message": _format_message(str(err.get("msg", "Invalid value"))),
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "request_id": request_id,
            "details": details,
        },
        headers={"X-Request-ID": request_id},
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Hide internal tracebacks and secrets while logging the real error server-side."""
    request_id = _get_request_id(request)
    logger.error(
        "Unhandled exception request_id=%s method=%s path=%s",
        request_id,
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_server_error",
            "request_id": request_id,
            "message": "An unexpected error occurred.",
        },
        headers={"X-Request-ID": request_id},
    )


def register_error_handlers(app: FastAPI) -> None:
    """Register application-wide exception handlers on the FastAPI instance."""
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
