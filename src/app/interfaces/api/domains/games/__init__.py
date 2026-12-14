from .router import router
from app.interfaces.api.common.schemas.router_config import RouterConfig

GAMES_ROUTERS = [
    RouterConfig(router=router, prefix="/games")
]

__all__ = [
    "GAMES_ROUTERS"
]