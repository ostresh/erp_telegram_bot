from typing import Any


class InputFormatError(ValueError):
    """Входное значение не соответствует ожидаемому формату"""
    def __init__(self, value: Any):
        self.value = value
        super().__init__(f"Invalid format for: {value}")
        
class NullCharacterError(ValueError):
    """Не должно быть нулевого символа"""
    def __init__(self):
        super().__init__("String must not contain a null character")
            