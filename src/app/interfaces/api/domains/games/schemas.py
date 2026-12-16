from typing import List

from pydantic import BaseModel, Field, field_validator

from app.core.exceptions.valitaion import InputFormatError, NullCharacterError

class GameResponse(BaseModel):
    """
    Ответ для списка игр
    
    Attributes:
        id (int): id игры
        name (str): название игры
    """
    
    id: int = Field(..., description="ID игры")
    name: str = Field(..., description="Название игры")
    

class GameCreate(BaseModel):
    """
    Схема создания списка игр
    
    Attributes:
        name (str): название игры, от 1 до 200 символов
        
    Validators:
        name: имя должно содержать одну платформу и одно состояние
    """
    
    name: str = Field(..., description="Название игры", min_length=1, max_length=200)
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, name: str) -> str:
        """Проверяет префикс и наличие названия после него."""
        if "\x00" in name:
            raise NullCharacterError()
        
        GAME_NAME_PREFIXES = (
            "[PS4] (Б/У) ",
            "[PS4] (НОВЫЙ) ",
            "[PS5] (Б/У) ",
            "[PS5] (НОВЫЙ) ",
        )
        
        for prefix in GAME_NAME_PREFIXES:
            if name.startswith(prefix):
                title = name[len(prefix):].strip()
                if title:
                    return f"{prefix}{title}"

        raise InputFormatError(name)


class ErrorResponse(BaseModel):
    """Сообщение об ошибке API."""

    detail: str


class ValidationIssue(BaseModel):
    """Стандартная ошибка валидации FastAPI."""

    loc: List[str | int]
    msg: str
    type: str


class BatchValidationErrorResponse(BaseModel):
    """Сообщение или список ошибок валидации пакета."""

    detail: str | List[ValidationIssue]
