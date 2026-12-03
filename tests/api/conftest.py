import os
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
    
    Использование:
    
    def test_success(client, mock_uow):
        mock_uow.execute_return_value = fake_result
        response = await client.get("/games")
    
    def test_error(client, mock_uow):
        mock_uow.execute_side_effect = SQLAlchemyError("fail")
        response = await client.get("/games")
    """
    from contextlib import asynccontextmanager
    
    class FakeUnitOfWork:
        def __init__(self):
            self.execute_side_effect = None
            self.execute_return_value = None
            
        @asynccontextmanager
        async def __call__(self):
            session = AsyncMock()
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