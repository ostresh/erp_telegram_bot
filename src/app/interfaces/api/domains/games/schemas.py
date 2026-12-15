from pydantic import BaseModel, Field, field_validator

from app.core.exceptions.valitaion import InputFormatError

class GamesListResponse(BaseModel):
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
            raise InputFormatError("Game name must not contain a null character")
        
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

        raise InputFormatError("Invalid name, example: [PS5] (НОВЫЙ) Game")
    
    