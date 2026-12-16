from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.db.models import Game
from app.core.utils.logger import setup_logger
from app.core.db.unit_of_work import UnitOfWork
from app.core.service.game import GameService
from app.interfaces.api.common.schemas.body import NonEmptyBodyList
from app.interfaces.api.config import api_config
from app.interfaces.api.dependencies.auth import get_current_identity
from app.interfaces.api.dependencies.db import get_uow
 
from .schemas import BatchValidationErrorResponse, ErrorResponse, GameResponse, GameCreate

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
    response_model=List[GameResponse],
    summary="Полный список игр"
)
async def games_list(
    uow: UnitOfWork = Depends(get_uow)    
) -> List[GameResponse]:
    """Роутер, возвращаюший список игр"""
    async with uow() as session:
        service = GameService(session)
        games = await service.get_all()
        
    return [GameResponse.model_validate(game, from_attributes=True) for game in games]

@router.get(
    "/{id}",
    status_code=status.HTTP_200_OK,
    response_model=GameResponse,
    summary="Выгрузка одной игры по ID"
)
async def game_by_id(
    id: int,
    uow: UnitOfWork = Depends(get_uow)
):
    async with uow() as session:
        game = await GameService(session).get_by_id(id)
    
    if game is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game with id={id} not found"
        )
        
    return GameResponse.model_validate(game, from_attributes=True)

@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=GameResponse,
    summary="Создание одной игры"
)
async def add_game(
    data: GameCreate,
    uow: UnitOfWork = Depends(get_uow),
):
    """Роутер, добавляющий игру в список"""
    async with uow() as session:
        new_game = await GameService(session).create(Game(name=data.name))
    
    return GameResponse.model_validate(new_game, from_attributes=True)

@router.post(
    "/batch",
    status_code=status.HTTP_201_CREATED,
    response_model=List[GameResponse],
    summary="Создание нескольких игр",
    responses={
        status.HTTP_409_CONFLICT: {
            "model": ErrorResponse,
            "description": "Конфликт уникальности названий игр",
        },
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "model": BatchValidationErrorResponse,
            "description": "Ошибка валидации пакета",
        },
    },
)
async def add_many_games(
    data: NonEmptyBodyList[GameCreate],
    uow: UnitOfWork = Depends(get_uow),
):
    """Роутер, добавляющий несколько игр в список"""
    async with uow() as session:
        new_games = await GameService(session).create_many(
            [Game(name=item.name) for item in data]
        )
        
    return [GameResponse.model_validate(game, from_attributes=True) for game in new_games]
        
