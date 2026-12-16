from typing import Annotated, List, TypeVar

from fastapi import Body

T = TypeVar("T")
NonEmptyBodyList = Annotated[List[T], Body(min_length=1)]
