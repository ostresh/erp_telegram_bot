from typing import List

from fastapi import FastAPI

from .schemas import ExceptionHandler
from .db import DB_EXCEPTIONS
from .valitaion import VALIDATION_EXCEPTIONS

EXCEPTIONS: List[ExceptionHandler] = [
    *DB_EXCEPTIONS,
    *VALIDATION_EXCEPTIONS
]

def register_exception_handlers(app: FastAPI) -> None:
    """Регистрирует обработчики исключений"""
    
    for exception in EXCEPTIONS:
        app.add_exception_handler(exception.exc, exception.handler)