from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    code: str
    message: str
    field: str | None = None


class APIResponse[T](BaseModel):
    success: bool = True
    message: str
    data: T | None = None
    errors: list[ErrorDetail] = Field(default_factory=list)


def success_response(
    message: str,
    data: Any = None,
) -> APIResponse:
    return APIResponse(
        message=message,
        data=data,
    )