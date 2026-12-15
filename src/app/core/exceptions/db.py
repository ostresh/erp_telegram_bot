from typing import Any


class UniqueAlreadyExists(Exception):
    """Запись с таким значением уникального поля уже существует"""
    
    def __init__(self, model: str, field: str, value: Any):
        self.model = model
        self.field = field
        self.value = value
        super().__init__(f"{model} with {field}={value!r} already exists")