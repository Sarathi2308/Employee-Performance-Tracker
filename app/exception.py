from typing import Any

from fastapi import Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.utils.common_utils import CustomHTTPException, CustomResponse, ErrorType


class AppException(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail


def _error_code(status_code: int) -> str:
    return {
        400: ErrorType.REQ_400_INVALID_REQUEST,
        401: ErrorType.AUTH_401_UNAUTHORIZED,
        403: ErrorType.ACC_403_PERMISSION_DENIED,
        404: ErrorType.NF_404_NO_RECORDS_FOUND,
        409: ErrorType.CON_409_DATA_EXISTS,
        422: ErrorType.BR_422_VALIDATION_FAILED,
    }.get(status_code, ErrorType.SYS_500_INTERNAL_SERVER_ERROR)


def _error_response(
    status_code: int,
    message: str,
    data: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = CustomResponse[dict[str, Any]](
        status="-1",
        message=message,
        data=data,
    )
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(body.model_dump(by_alias=True)),
        headers=headers,
    )


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    if isinstance(exc, CustomHTTPException):
        data = {"code": exc.code, **(exc.data or {})}
        message = exc.message
    else:
        message = exc.detail if isinstance(exc.detail, str) else "Request failed"
        data = {"code": _error_code(exc.status_code)}
        if not isinstance(exc.detail, str):
            data["details"] = exc.detail
    return _error_response(exc.status_code, message, data, exc.headers)


async def request_validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [
        {
            "location": error["loc"],
            "message": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    return _error_response(
        422,
        "Invalid request data",
        {"code": ErrorType.BR_422_VALIDATION_FAILED, "errors": errors},
    )


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return _error_response(
        exc.status_code,
        exc.detail,
        {"code": _error_code(exc.status_code)},
    )
