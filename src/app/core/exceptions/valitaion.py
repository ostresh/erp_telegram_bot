from typing import Optional


class InputFormatError(ValueError):
    """Входное значение не соответствует ожидаемому формату"""
    def __init__(self, title: str):
        super().__init__(f"{title}")
            