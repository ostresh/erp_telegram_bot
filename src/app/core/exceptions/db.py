from typing import Any, List


class UniqueAlreadyExists(Exception):
    """Запись с таким значением уникального поля уже существует"""
    
    def __init__(self, model: str, field: str, value: Any):
        self.model = model
        self.field = field
        self.value = value
        super().__init__(f"{model} with {field}={value!r} already exists")
        
class UniqueAlreadyExistsMany(Exception):
    """Запись с таким значением уникального поля уже существует"""
    
    def __init__(self, model: str, field: str, values: List[Any]) -> None:
        self.model = model
        self.field = field
        self.value = values

        if len(values) > 1:
            formatted_values = ", ".join(repr(value) for value in values)
            detail = f"{model} already exists with {field}: {formatted_values}"
        
        elif len(values) == 1:
            detail = f"{model} with {field}={values[0]!r} already exists"
        
        else:
            detail = f"Unique {field} conflict in the {model}"
        
        super().__init__(detail)