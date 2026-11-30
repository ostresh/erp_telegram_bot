from unittest.mock import AsyncMock, MagicMock
from httpx import AsyncClient
import pytest
from redis.exceptions import RedisError

from app.interfaces.api.config import ApiConfig
from app.interfaces.api.dependencies.redis import get_redis
from app.interfaces.api.main import app

PROTECTED_ENDPOINT = "/api/v1/users/profile"

async def test_request_passes_when_rate_limiting_enabled(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra, 
    rate_limit_enabled
):
    """Запрос делается при включенном RATE_LIMIT_ENABLED"""
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    

async def test_request_passes_when_rate_limiting_disabled(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra, 
    rate_limit_disabled
):
    """Запрос делается при выключенном RATE_LIMIT_ENABLED"""
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert "X-RateLimit-Limit" not in response.headers
    assert "X-RateLimit-Remaining" not in response.headers

async def test_request_passes_when_limits_not_exceeded(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra, 
    rate_limit_enabled
):
    """Запрос проходик, когда лимиты не превышены"""
    
    mock_redis.eval.return_value = 1
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    
async def test_request_passes_when_limits_exceeded_returns_429(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra, 
    api_config_override
):
    """Запрос проходик, когда лимиты превышены"""
    
    api_config: ApiConfig = api_config_override(
        RATE_LIMIT_ENABLED=True,
        RATE_LIMIT_IP_LIMIT=100
    )
    mock_redis.eval.return_value = api_config.rate_limit_ip_limit + 1
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 429
    assert response.json() == {"detail" : "Too Many Requests"}
    assert "Retry-After" in response.headers
    
async def test_request_without_token_in_headers_only_ip_limit(
    client: AsyncClient, 
    mock_redis, 
    override_infra, 
    rate_limit_enabled
):
    """Когда нет токена - проверяет по IP"""
    mock_redis.eval.return_value = 1
    
    response = await client.get(PROTECTED_ENDPOINT)
    
    assert response.status_code == 401
    assert response.json() == {"detail": "Unauthorized"}
    
async def test_only_ip_limit_limits_exceeded_returns_429(
    client: AsyncClient, 
    mock_redis, 
    override_infra, 
    rate_limit_enabled
):
    """Превышение лимита по IP"""
    mock_redis.eval.return_value = 105
    
    response = await client.get(PROTECTED_ENDPOINT)
        
    assert response.status_code == 429
    assert response.json() == {"detail": "Too Many Requests"}
    assert "Retry-After" in response.headers
    assert mock_redis.eval.call_count == 1
    
async def test_token_limit_exceed_returns_429(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra, 
    rate_limit_enabled
):
    """Превышение лимита по токену"""
    
    mock_redis.eval.side_effect = [5, 1500]
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 429
    assert response.json() == {"detail": "Too Many Requests"}
    assert "Retry-After" in response.headers
    assert mock_redis.eval.call_count == 2
    
async def test_redis_failure_returns_503_when_fail_closed(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra,
    rate_limit_enabled
):
    """При падении Redis возвращается 503 (fail-closed политика)"""
    mock_redis.eval.side_effect = RedisError("Connection lost")
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 503
    assert response.json() == {"detail": "Service Unavailable"}
    
async def test_redis_failure_returns_200_fail_open(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra,
    rate_limit_disabled
):
    """При падении Redis возвращается 503 (fail-closed политика)"""
    mock_redis.eval.side_effect = RedisError("Connection lost")
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert mock_redis.eval.call_count == 0
    
    
async def test_response_includes_rate_limit_headers(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra,
    rate_limit_enabled
):
    """Успешный ответ содержит rate limit заголовки"""
    mock_redis.eval.return_value = 5
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 200
    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    
    limit = int(response.headers["X-RateLimit-Limit"])
    remaining = int(response.headers["X-RateLimit-Remaining"])
    assert limit > 0
    assert remaining >= 0


async def test_429_response_includes_retry_after_header(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra,
    rate_limit_enabled
):
    """Ответ 429 содержит заголовок Retry-After"""
    mock_redis.eval.return_value = 150
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 429
    assert "Retry-After" in response.headers
    
    retry_after = int(response.headers["Retry-After"])
    assert retry_after > 0


async def test_429_response_does_not_expose_limit_details(
    client: AsyncClient, 
    auth_headers, 
    mock_redis, 
    override_infra,
    rate_limit_enabled
):
    """Ответ 429 не раскрывает детали лимита в теле"""
    mock_redis.eval.return_value = 150
    
    response = await client.get(PROTECTED_ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 429
    body = response.json()
    
    assert "detail" in body
    assert body["detail"] == "Too Many Requests"
    assert "current_count" not in body
    assert "limit" not in body
    assert "remaining" not in body