from typing import Any
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from kivo_api.core.logging import correlation_id_var, logger


class KivoError(Exception):
    """Domain/API exception that always serializes to the KIVO error envelope."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        retryable: bool = False,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable
        self.details = details or {}


def error_response(
    *,
    code: str,
    message: str,
    status_code: int,
    retryable: bool = False,
    details: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> JSONResponse:
    cid = correlation_id or correlation_id_var.get() or str(uuid4())
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "correlation_id": cid,
                "retryable": retryable,
                "details": details or {},
            }
        },
        headers={"X-Request-ID": cid},
    )


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(KivoError)
    async def handle_kivo_error(_request: Request, exc: KivoError) -> JSONResponse:
        return error_response(
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            retryable=exc.retryable,
            details=exc.details,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(_request: Request, exc: HTTPException) -> JSONResponse:
        code_map = {
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            429: "RATE_LIMITED",
            501: "NOT_CONFIGURED",
            503: "SERVICE_UNAVAILABLE",
        }
        return error_response(
            code=code_map.get(exc.status_code, "HTTP_ERROR"),
            message=str(exc.detail),
            status_code=exc.status_code,
            retryable=exc.status_code in {429, 502, 503, 504},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        safe_errors = [
            {
                "loc": list(err.get("loc", [])),
                "msg": err.get("msg", "Invalid value"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return error_response(
            code="VALIDATION_ERROR",
            message="The request payload failed validation.",
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details={"fields": safe_errors},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        # Never return SQL traces, stack traces, secrets, or internal paths (KSS-043)
        cid = correlation_id_var.get() or str(uuid4())
        logger.error("unhandled_exception", error_type=type(exc).__name__, correlation_id=cid)
        return error_response(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred. Please try again.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            retryable=True,
            correlation_id=cid,
        )
