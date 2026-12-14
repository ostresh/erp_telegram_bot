from pydantic import BaseModel, Field

class GamesListResponse(BaseModel):
    """
    Ответ для списка игр
    
    Attributes:
        id (int): id игры
        name (str): название игры
    """
    
    id: int = Field(..., description="ID игры")
    name: str = Field(..., description="Название игры")
    