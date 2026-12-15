from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.db.models import Game
from app.core.utils.logger import setup_logger
from app.core.db.unit_of_work import UnitOfWork
from app.core.service.game import GameService
from app.interfaces.api.config import api_config
from app.interfaces.api.dependencies.auth import get_current_identity
from app.interfaces.api.dependencies.db import get_uow
 
from .schemas import GamesListResponse, GameCreate

import logging
setup_logger()
logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["games"],
    dependencies=[Depends(get_current_identity)]
    )


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=List[GamesListResponse],
    summary="Полный список игр"
)
async def games_list(
    uow: UnitOfWork = Depends(get_uow)    
) -> List[GamesListResponse]:
    """Роутер, возвращаюший список игр"""
    async with uow() as session:
        service = GameService(session)
        games = await service.get_all()
        
    return [GamesListResponse.model_validate(game, from_attributes=True) for game in games]

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=GamesListResponse,
    summary="Создание одной игры"
)
async def add_game(
    data: GameCreate,
    uow: UnitOfWork = Depends(get_uow),
):
    """Роутер, добавляющий игру в список"""
    async with uow() as session:
        new_game = await GameService(session).create(Game(name=data.name))
    
    return GamesListResponse.model_validate(new_game, from_attributes=True)
        