from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.exc import SQLAlchemyError
from app.core.service.game import GameService

ENDPOINT = "/api/v1/games"

def make_mock_result(games: list | SimpleNamespace) -> MagicMock:
    """
    Создаёт фейковый результат SQLAlchemy execute() для SELECT.
    
    Для списка имитирует scalars().all(), для одной игры —
    scalar_one_or_none().
    """
    mock_result = MagicMock()
    if isinstance(games, list):
        mock_result.scalars.return_value.all.return_value = games
    else:
        mock_result.scalar_one_or_none.return_value = games
    return mock_result

async def test_games_list_required_auth_returns_401(client: AsyncClient):
    """Список игр без аутентификации"""
    response = await client.get(ENDPOINT)
    assert response.status_code == 401

async def test_games_list_rejects_invalid_token_returns_401(client: AsyncClient):
    """Неправильный токен возвращает 401"""
    headers = {"Authorization": "Bearer invalid-token"}
    
    response = await client.get(ENDPOINT, headers=headers)
    
    assert response.status_code == 401

async def test_games_list_returns_games(
    client: AsyncClient,
    auth_headers,
    mock_uow,
    override_infra
):
    """GET /games возвращает 200 и список игр"""
    
    fake_games = [
        SimpleNamespace(id=1, name="test1"),
        SimpleNamespace(id=2, name="test2")
    ]
    mock_uow.execute_return_value = make_mock_result(fake_games)
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json() == [
        {"id": fake.id, "name": fake.name}
        for fake in fake_games
    ]
    
async def test_games_list_returns_empty_list(
    client: AsyncClient,
    auth_headers,
    mock_uow,
    override_infra
):
    """Возвращает пустой список, если в БД нет игр"""
    
    mock_uow.execute_return_value = make_mock_result([])
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert response.json() == []

async def test_game_by_id_without_token_returns_401(
    client: AsyncClient,
):
    """Игра по ID без аутентификации"""
    response = await client.get(ENDPOINT + "/1")
    assert response.status_code == 401
    
async def test_game_by_id_returns_200(
   client: AsyncClient,
    auth_headers,
    mock_uow,
    override_infra 
):
    """Успешный ответ поиска по id"""
    mock_uow.execute_return_value = make_mock_result(
        SimpleNamespace(id=1, name="test")
    )
    
    response = await client.get(ENDPOINT + "/1", headers=auth_headers)
    
    assert response.status_code == 200
    assert response.json() == {"id" : 1, "name" : "test"}

async def test_game_by_id_passes_id_to_service(
    client: AsyncClient,
    auth_headers,
    override_infra,
):
    """Передаёт ID из адреса в сервис."""
    fake_game = SimpleNamespace(id=2, name="test")
    
    with patch.object(
        GameService,
        "get_by_id",
        new_callable=AsyncMock,
        return_value=fake_game
    ) as get_by_id:
       response = await client.get(ENDPOINT + "/2", headers=auth_headers)
       
    assert response.status_code == 200
    get_by_id.assert_awaited_once_with(2) 
   
async def test_game_by_id_returns_404(
   client: AsyncClient,
    auth_headers,
    mock_uow,
    override_infra 
):
    """Успешный ответ поиска по id"""
    mock_uow.execute_return_value = make_mock_result(None)
    
    response = await client.get(ENDPOINT + "/1", headers=auth_headers)
    
    assert response.status_code == 404
    assert response.json() == {"detail" : "Game with id=1 not found"}
    
