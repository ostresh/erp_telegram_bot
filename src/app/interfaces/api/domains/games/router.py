from typing import List

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.db.models import Game
from app.core.dto.update import FieldChangeDTO, ItemUpdateDTO, UpdateManyDTO
from app.core.utils.logger import setup_logger
from app.core.db.unit_of_work import UnitOfWork
from app.core.service.game import GameService
from app.interfaces.api.common.schemas.body import NonEmptyBodyList
from app.interfaces.api.config import api_config
from app.interfaces.api.dependencies.auth import get_current_identity
from app.interfaces.api.dependencies.db import get_uow
 
from .schemas import BatchValidationErrorResponse, ErrorResponse, GameResponse, GameCreate, GameUpdateRequest, GameUpdateResponse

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

@router.patch(
    "/batch",
    status_code=status.HTTP_200_OK,
    response_model=List[GameUpdateResponse],
    summary="Батчевое обновление игр"
)
async def batch_update_games(
    data: NonEmptyBodyList[GameUpdateRequest],
    uow: UnitOfWork = Depends(get_uow),
):
    """Батчевое обновление игр"""
    
    old_names = [item.old_name for item in data]
    if len(set(old_names)) != len(old_names):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Old game names must be unique within the batch",
        )

    async with uow() as session:
        service = GameService(session)
        found_games = await service.get_by_names(old_names, for_update=True)
        game_ids_by_name = {game.name: game.id for game in found_games}

        missing_names = [name for name in old_names if name not in game_ids_by_name]
        if missing_names:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Not found games: {', '.join(map(repr, missing_names))}",
            )
        
        new_games = await service.update_many(
            UpdateManyDTO(items=[
                ItemUpdateDTO(
                    item_id=game_ids_by_name[item.old_name],
                    changes=[FieldChangeDTO(name="name", value=item.new_name)],
                )
                for item in data
            ])
        )

        lost_games = [
            old_name
            for old_name, game_id in game_ids_by_name.items()
            if game_id not in new_games
        ]
        if lost_games:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Lost games: {', '.join(map(repr, lost_games))}",
            )
        
    return [
        GameUpdateResponse(
            id=game_ids_by_name[item.old_name],
            old_name=item.old_name,
            new_name=new_games[game_ids_by_name[item.old_name]].name,
        )
        for item in data
    ]
        
