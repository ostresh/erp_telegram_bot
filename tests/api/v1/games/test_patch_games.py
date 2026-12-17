from types import SimpleNamespace

from asyncpg import UniqueViolationError
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.dialects.postgresql.asyncpg import PGDialect_asyncpg
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.core.service.game import GameService

pytestmark = pytest.mark.usefixtures("override_infra")

ENDPOINT = "/api/v1/games"
ENDPOINT_BATCH = ENDPOINT + "/batch"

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

async def test_batch_games_list_required_auth_returns_401(client: AsyncClient):
    """Список игр без аутентификации"""
    response = await client.patch(ENDPOINT_BATCH)
    assert response.status_code == 401
    
async def test_batch_change_games_returns_200(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    """Успешное изменение"""
    
    name1 = "[PS5] (НОВЫЙ) Test1"
    name2 = "[PS5] (НОВЫЙ) Test2"
    
    found = make_mock_result([
        SimpleNamespace(id=1, name=name1),
        SimpleNamespace(id=2, name=name2),
    ])

    body = [
        {
            "old_name" : name2,
            "new_name" : "[PS5] (НОВЫЙ) Test22"
        },
        {
            "old_name" : name1,
            "new_name" : "[PS5] (НОВЫЙ) Test11"
        }
    ]
    
    updated = MagicMock()
    updated.scalars.return_value = [
        SimpleNamespace(id=1, name=body[1]["new_name"]),
        SimpleNamespace(id=2, name=body[0]["new_name"]),
    ]

    execute = MagicMock(side_effect=[found, updated])
    mock_uow.execute_side_effect = execute

    response = await client.patch(ENDPOINT_BATCH, headers=auth_headers, json=body)
    
    assert response.status_code == 200
    assert response.json() == [
        {"id": 2, **body[0]},
        {"id": 1, **body[1]},
    ]

    assert execute.call_count == 2
    update_stmt = execute.call_args_list[1].args[0]
    assert update_stmt.is_update
    compiled = update_stmt.compile(dialect=PGDialect_asyncpg())
    *case_params, target_ids = [compiled.params[key] for key in compiled.positiontup]
    assert dict(zip(case_params[::2], case_params[1::2], strict=True)) == {
        1: body[1]["new_name"],
        2: body[0]["new_name"],
    }
    assert set(target_ids) == {1, 2}
    
async def test_batch_not_found_returns_404(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    """Объект не найден в базе"""
    
    name1 = "[PS5] (НОВЫЙ) Test1"
    name2 = "[PS5] (НОВЫЙ) Test2"
    
    found = make_mock_result([
        SimpleNamespace(id=1, name="[PS5] (НОВЫЙ) Not Found"),
        SimpleNamespace(id=2, name=name2),
    ])

    mock_uow.execute_return_value = found
    
    body = [
        {
            "old_name" : name1,
            "new_name" : "[PS5] (НОВЫЙ) Test11"
        },
        {
            "old_name" : name2,
            "new_name" : "[PS5] (НОВЫЙ) Test22"
        }
    ]    

    response = await client.patch(ENDPOINT_BATCH, headers=auth_headers, json=body)
    
    assert response.status_code == 404
    assert response.json() == {"detail" : f"Not found games: '[PS5] (НОВЫЙ) Test1'"}
    
async def test_batch_invalid_format_returns_422(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    """Невалидный ввод"""
    
    name1 = "[PS5] (НОВЫЙ) Test1"
    name2 = "[PS5] (НОВЫЙ) Test2"
    
    body = [
        {
            "old_name" : name1,
            "new_name" : "[PS5] (НОВЫЙ) Test11"
        },
        {
            "old_name" : name2,
            "new_name" : "[PS5] (НОВЫЙ Test22"
        }
    ]    

    response = await client.patch(ENDPOINT_BATCH, headers=auth_headers, json=body)
    
    assert response.status_code == 422
    assert response.json() == {"detail" : f"Invalid format for: '[PS5] (НОВЫЙ Test22'"}
    
async def test_batch_unique_games_returns_409(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    """Ошибка уникального значения"""
    
    name1 = "[PS5] (НОВЫЙ) Test1"
    name2 = "[PS5] (НОВЫЙ) Test2"
    name3 = "[PS5] (НОВЫЙ) Test3"
    
    found = make_mock_result([
        SimpleNamespace(id=1, name=name1),
        SimpleNamespace(id=2, name=name2),
        SimpleNamespace(id=3, name=name3),
    ])
    
    violation = UniqueViolationError("duplicate key")
    violation.table_name = "games_list"
    violation.constraint_name = "ix_games_list_name"

    orig = Exception("duplicate key")
    orig.__cause__ = violation
    mock_uow.queue_flush_error(IntegrityError(statement=None, params=None, orig=orig))
    
    mock_uow.execute_side_effect = [
        found,
        IntegrityError(statement=None, params=None, orig=orig),
    ]
    
    body = [
        {
            "old_name" : name1,
            "new_name" : "[PS5] (НОВЫЙ) Test11"
        },
        {
            "old_name" : name2,
            "new_name" : name3
        }
    ]

    response = await client.patch(ENDPOINT_BATCH, headers=auth_headers, json=body)
    
    assert response.status_code == 409
