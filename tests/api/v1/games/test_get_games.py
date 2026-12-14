from types import SimpleNamespace

import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock
from sqlalchemy.exc import SQLAlchemyError

ENDPOINT = "/api/v1/games"

def make_mock_result(games: list) -> AsyncMock:
    """
    Создаёт фейковый результат SQLAlchemy execute() для SELECT.
    
    Имитирует цепочку:
        result = await session.execute(select(Game))
        games = result.scalars().all()
    """
    mock_result = MagicMock()
    mock_result.scalars.return_value.all.return_value = games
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
