from .system import SYSTEM_ROUTERS
from .games import GAMES_ROUTERS

ROUTERS = [
    *SYSTEM_ROUTERS,
    *GAMES_ROUTERS
]

__all__ = [
    'ROUTERS'
]