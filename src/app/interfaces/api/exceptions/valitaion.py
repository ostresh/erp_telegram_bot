from typing import List, cast

from fastapi import Request, status
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions.valitaion import InputFormatError

from .schemas import ExceptionHandler

async def handle_validation(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Возвращает сообщение для одиночной ошибки формата ввода."""
    validation_error = cast(RequestValidationError, exc)
    errors = validation_error.errors()
    if len(errors) == 1:
        original_error = errors[0].get("ctx", {}).get("error")
        if isinstance(original_error, InputFormatError):
            return JSONResponse(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                content={"detail": str(original_error)},
            )

    return await request_validation_exception_handler(request, validation_error)


VALIDATION_EXCEPTIONS: List[ExceptionHandler] = [
    ExceptionHandler(exc=RequestValidationError, handler=handle_validation),
]
