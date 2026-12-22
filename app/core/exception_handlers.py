import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.core.exceptions import AppException
from app.core.responses import APIResponse, ErrorDetail

logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    message: str,
    errors: list[ErrorDetail],
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    response = APIResponse(
        success=False,
        message=message,
        errors=errors,
    )

    return JSONResponse(
        status_code=status_code,
        content=response.model_dump(mode="json"),
        headers=headers,
    )


async def app_exception_handler(
    request: Request,
    exc: AppException,
):
    return error_response(
        status_code=exc.status_code,
        message=exc.message,
        errors=[
            ErrorDetail(
                code=exc.code,
                message=exc.message,
                field=exc.field,
            )
        ],
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    errors = [
        ErrorDetail(
            code=error["type"].upper(),
            message=error["msg"],
            field=".".join(map(str, error["loc"])),
        )
        for error in exc.errors()
    ]

    return error_response(
        status_code=422,
        message="Validation failed",
        errors=errors,
    )


async def http_exception_handler(
    request: Request,
    exc: HTTPException,
):
    message = (
        exc.detail
        if isinstance(exc.detail, str)
        else "Request failed"
    )

    return error_response(
        status_code=exc.status_code,
        message=message,
        errors=[
            ErrorDetail(
                code=f"HTTP_{exc.status_code}",
                message=message,
            )
        ],
        headers=exc.headers,
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
):
    logger.error(
        "Unexpected application error",
        exc_info=exc,
    )

    return error_response(
        status_code=500,
        message="Internal server error",
        errors=[
            ErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected error occurred",
            )
        ],
    )


def register_exception_handlers(app: FastAPI):
    app.add_exception_handler(
        AppException, app_exception_handler
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )

    app.add_exception_handler(
        HTTPException, http_exception_handler
    )

    app.add_exception_handler(
        Exception, unexpected_exception_handler
    )