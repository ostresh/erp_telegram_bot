from typing import List, cast

from fastapi import Request, status
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.exceptions.valitaion import InputFormatError, NullCharacterError

from .schemas import ExceptionHandler

async def handle_validation(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Собирает ошибки формата ввода в одно сообщение."""
    validation_error = cast(RequestValidationError, exc)
    invalid_values: List[str] = []
    other_messages: List[str] = []
    
    for error in validation_error.errors():
        original_error = error.get("ctx", {}).get("error")
        
        if isinstance(original_error, InputFormatError):
            invalid_values.append(repr(original_error.value))
        
        elif isinstance(original_error, NullCharacterError):
            return JSONResponse(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                content={"detail": str(original_error)},
            )
        
        else:
            location = ".".join(map(str, error["loc"]))
            other_messages.append(f"{location}: {error['msg']}")

    if not invalid_values:
        return await request_validation_exception_handler(request, validation_error)

    messages = [f"Invalid format for: {', '.join(invalid_values)}"]
    messages.extend(other_messages)

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={"detail": "; ".join(messages)},
    )


VALIDATION_EXCEPTIONS: List[ExceptionHandler] = [
    ExceptionHandler(exc=RequestValidationError, handler=handle_validation),
]
