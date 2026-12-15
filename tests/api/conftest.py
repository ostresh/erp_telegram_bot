import os
from collections import deque
from unittest.mock import AsyncMock

# Наша конфигурация безопасности (api_config) создаётся в момент импорта
# модуля config.py — это и есть механизм fail-closed. Значит, переменные
# окружения должны быть установлены РАНЬШЕ, чем тестовые модули импортируют
# приложение.

TEST_TOKEN = "test-api-token-" + "x" * 32

os.environ["ENVIRONMENT"] = "development"
os.environ["API_TOKEN"] = TEST_TOKEN
os.environ.pop("API_TOKEN_SHA256", None)

from httpx import ASGITransport, AsyncClient
import pytest
import pytest_asyncio
from sqlalchemy import inspect
from sqlalchemy.ext.asyncio import AsyncSession

from app.interfaces.api.dependencies.redis import get_redis
from app.interfaces.api.dependencies.db import get_uow
from app.interfaces.api.main import app

@pytest_asyncio.fixture
async def client():
    """Асинхронный HTTP клиент для тестов"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

@pytest.fixture
def auth_headers():
    """Headers с Authorization"""
    return {"Authorization": f"Bearer {TEST_TOKEN}"}


@pytest.fixture()
def mock_redis(monkeypatch):
    """
    Фикстура для подмены зависимости get_redis на фейковый клиент.
    
    Использование:
        def test_something(client, mock_redis):
            mock_redis.ping.return_value = True
            response = await client.get("/ready")
    """
    
    fake_redis = AsyncMock()
    fake_redis.eval.return_value = 1
    fake_redis.ping.return_value = True
    monkeypatch.setattr(
        "app.interfaces.api.dependencies.redis._redis_client",
        fake_redis,
    )
    return fake_redis

@pytest.fixture()
def mock_uow():
    """
    Фикстура для подмены зависимости get_uow на фейковый UnitOfWork.
    
    Поддерживает:
    - execute_side_effect: для симуляции ошибок БД
    - execute_return_value: для возврата успешных данных (SELECT)
    - queue_flush(*saved_objects): задаёт объекты для следующего flush()
    - queue_flush_error(error): задаёт исключение для следующего flush()
    
    Использование:
    
    async def test_success(client, auth_headers, mock_uow):
        mock_uow.execute_return_value = fake_result
        response = await client.get("/api/v1/games", headers=auth_headers)
    
    async def test_error(client, auth_headers, mock_uow):
        mock_uow.execute_side_effect = SQLAlchemyError("fail")
        response = await client.get("/api/v1/games", headers=auth_headers)

    async def test_create(client, auth_headers, mock_uow):
        from types import SimpleNamespace

        mock_uow.queue_flush(SimpleNamespace(id=1))
        response = await client.post(
            "/api/v1/games", headers=auth_headers, json={"name": "[PS5] (НОВЫЙ) Test"}
        )
        assert response.status_code == 201

    async def test_create_error(client, auth_headers, mock_uow):
        mock_uow.queue_flush_error(SQLAlchemyError("flush failed"))
        response = await client.post(
            "/api/v1/games", headers=auth_headers, json={"name": "[PS5] (НОВЫЙ) Test"}
        )
        assert response.status_code == 500
    """
    from contextlib import asynccontextmanager
    
    class FakeUnitOfWork:
        def __init__(self):
            self.execute_side_effect = None
            self.execute_return_value = None
            self.flush_results = deque()

        def queue_flush(self, *saved_objects: object) -> None:
            """Задаёт сохранённые объекты в порядке их добавления в сессию."""
            self.flush_results.append(saved_objects)

        def queue_flush_error(self, error: Exception) -> None:
            """Задаёт исключение для следующего вызова flush()."""
            self.flush_results.append(error)

        @asynccontextmanager
        async def __call__(self):
            session = AsyncMock(spec=AsyncSession)
            pending = []

            def flush() -> None:
                if self.flush_results:
                    saved_objects = self.flush_results.popleft()
                    if isinstance(saved_objects, Exception):
                        raise saved_objects

                    assert len(pending) == len(saved_objects), (
                        f"flush(): ожидалось объектов {len(saved_objects)}, "
                        f"получено {len(pending)}"
                    )

                    for item, saved in zip(pending, saved_objects, strict=True):
                        state = inspect(item)
                        saved_values = vars(saved)
                        for field in state.mapper.column_attrs.keys():
                            if field in saved_values and field not in state.dict:
                                setattr(item, field, saved_values[field])

                pending.clear()

            session.add.side_effect = pending.append
            session.add_all.side_effect = pending.extend
            session.flush.side_effect = flush
            if self.execute_side_effect is not None:
                session.execute.side_effect = self.execute_side_effect
            else:
                session.execute.return_value = self.execute_return_value
            yield session
    
    return FakeUnitOfWork()

@pytest.fixture
def override_infra(mock_redis, mock_uow):
    app.dependency_overrides[get_redis] = lambda: mock_redis
    app.dependency_overrides[get_uow] = lambda: mock_uow
    yield
    app.dependency_overrides.pop(get_redis, None)
    app.dependency_overrides.pop(get_uow, None)
    
@pytest.fixture
def api_config_override(monkeypatch):
    """
    Фикстура для подмены api_config
    
    Использование:
        async def test_something(client, api_config_override):
            # Создаем конфиг с нужными параметрами
            config = api_config_override(
                RATE_LIMIT_ENABLED=True,
                RATE_LIMIT_IP_LIMIT=10
            )
    """
    
    def _override(**kwargs):
        """Создам конфиг с переопределенными параметрами"""
        from app.interfaces.api.config import load_api_config
        new_config = load_api_config(**kwargs)
        
        monkeypatch.setattr(
            "app.interfaces.api.middleware.rate_limiting.middleware.api_config",
            new_config
        )
        
        return new_config
    
    return _override

@pytest.fixture
def rate_limit_enabled(api_config_override):
    """Фикстура с включенным rate limiting"""
    return api_config_override(RATE_LIMIT_ENABLED=True)

@pytest.fixture
def rate_limit_disabled(api_config_override):
    """Фикстура с выключенным rate limiting"""
    return api_config_override(RATE_LIMIT_ENABLED=False)  