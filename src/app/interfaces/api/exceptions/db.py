from typing import List

from fastapi import Request, status
from fastapi.responses import JSONResponse

from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError, SQLAlchemyError, TimeoutError
from app.core.exceptions.db import UniqueAlreadyExists, UniqueAlreadyExistsMany

from .schemas import ExceptionHandler

async def handle_already_exists(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Возвращает 409 с полем и значением, вызвавшими конфликт"""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail" : str(exc)}
    )

async def handle_database_unavailable(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Обработчик ошибок доступности PostgreSQL и Redis."""
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail" : "Service unavailable"}
    )

async def handle_database_error(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Общий обработчик ошибок SQLAlchemy и Redis."""
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail" : "Internal server error"}
    )
    
DB_EXCEPTIONS: List[ExceptionHandler] = [
    ExceptionHandler(exc=TimeoutError, handler=handle_database_unavailable),
    ExceptionHandler(exc=OperationalError, handler=handle_database_unavailable),
    ExceptionHandler(exc=RedisConnectionError, handler=handle_database_unavailable),
    ExceptionHandler(exc=SQLAlchemyError, handler=handle_database_error),
    ExceptionHandler(exc=RedisError, handler=handle_database_error),
    ExceptionHandler(exc=UniqueAlreadyExists, handler=handle_already_exists),
    ExceptionHandler(exc=UniqueAlreadyExistsMany, handler=handle_already_exists)
]
