from types import SimpleNamespace

import pytest
from asyncpg.exceptions import UniqueViolationError
from httpx import AsyncClient
from sqlalchemy.exc import IntegrityError
from unittest.mock import AsyncMock, MagicMock

from app.core.db.models import Game
from app.interfaces.api.domains.games.schemas import GameCreate

pytestmark = pytest.mark.usefixtures("override_infra")

ENDPOINT = "/api/v1/games"

async def test_without_token_returns_401(
    client: AsyncClient
):
    """Тестирование без токена"""
    response = await client.post(ENDPOINT)
    
    assert response.status_code == 401
    
async def test_success_create_returns_201(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    """Тестирование успешного создания"""

    saved_game = Game(id=1, name="[PS5] (НОВЫЙ) Test")
    mock_uow.queue_flush(saved_game)
    body = GameCreate.model_validate(saved_game, from_attributes=True).model_dump()

    response = await client.post(ENDPOINT, headers=auth_headers, json=body)

    assert response.status_code == 201
    assert response.json() == {"id": saved_game.id, "name": saved_game.name}

async def test_invalid_input_format_returns_422(
    client: AsyncClient,
    auth_headers,
):
    body = {"name" : "test"}
    
    response = await client.post(ENDPOINT, headers=auth_headers, json=body)
    
    assert response.status_code == 422
    assert response.json() == {"detail" : "Invalid name, example: [PS5] (НОВЫЙ) Game"}

async def test_null_character_in_name_returns_422(
    client: AsyncClient,
    auth_headers
):
    """Проверка на нулевой символ в конце строки"""
    body = {"name" : "[PS5] (НОВЫЙ) Game\x00"}
       
    response = await client.post(ENDPOINT, headers=auth_headers, json=body)

    assert response.status_code == 422
    assert response.json() == {"detail" : "Game name must not contain a null character"}
   
   
async def test_game_already_exists_returns_409(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    name = "[PS5] (НОВЫЙ) Test"
    violation = UniqueViolationError("duplicate key")
    violation.table_name = "games_list"
    violation.constraint_name = "ix_games_list_name"

    orig = Exception("duplicate key")
    orig.__cause__ = violation
    mock_uow.queue_flush_error(IntegrityError(statement=None, params=None, orig=orig))

    response = await client.post(ENDPOINT, headers=auth_headers, json={"name": name})

    assert response.status_code == 409
    assert response.json() == {"detail": f"Game with name={name!r} already exists"}
    
async def test_game_primary_key_conflict_returns_500(
    client: AsyncClient,
    auth_headers,
    mock_uow,
) -> None:
    violation = UniqueViolationError("duplicate key")
    violation.table_name = "games_list"
    violation.constraint_name = "games_list_pkey"

    orig = Exception("duplicate key")
    orig.__cause__ = violation
    mock_uow.queue_flush_error(
        IntegrityError(statement=None, params=None, orig=orig)
    )

    response = await client.post(
        ENDPOINT,
        headers=auth_headers,
        json={"name": "[PS5] (НОВЫЙ) Test"},
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
