import pytest
from httpx import AsyncClient
from redis.exceptions import ConnectionError as RedisConnectionError
from redis import RedisError
from sqlalchemy.exc import OperationalError, SQLAlchemyError, TimeoutError

pytestmark = pytest.mark.usefixtures("override_infra")

ENDPOINT = "/api/v1/health/ready"

async def test_postgres_timeout_error_returns_503(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    mock_uow.execute_side_effect = TimeoutError("Connection pool exhausted")
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 503
    assert response.json() == {"detail" : "Service unavailable"}
    
async def test_when_postgres_unavailable_returns_503(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    mock_uow.execute_side_effect = OperationalError(None, None, ConnectionRefusedError("PostgreSQL connection failed"))
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 503
    assert response.json() == {"detail" : "Service unavailable"}
    
async def test_when_redis_unavailable_returns_503(
    client: AsyncClient,
    auth_headers,
    mock_redis
):
    mock_redis.ping.side_effect = RedisConnectionError("Redis Connection Error")
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 503
    assert response.json() == {"detail" : "Service unavailable"}
    
async def test_postgres_raise_sqlalchemyerror_returns_500(
    client: AsyncClient,
    auth_headers,
    mock_uow
):
    mock_uow.execute_side_effect = SQLAlchemyError("Connection failed")
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 500
    assert response.json() == {"detail" : "Internal server error"}
    
async def test_redis_raise_rediserror_returns_500(
    client: AsyncClient,
    auth_headers,
    mock_redis
):
    mock_redis.ping.side_effect = RedisError("Connection failed")
    
    response = await client.get(ENDPOINT, headers=auth_headers)
    
    assert response.status_code == 500
    assert response.json() == {"detail" : "Internal server error"}

