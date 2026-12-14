from dataclasses import dataclass
from typing import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse


@dataclass(frozen=True)
class ExceptionHandler:
    """
    Схема обработчиков исключений
    
    Attributes:
        handler (Callable): функция обработчик
        exc (Exception): исключение
    """
    
    exc: type[Exception]
    handler: Callable[[Request, Exception], Awaitable[JSONResponse]]