import pytest
import asyncio
from datetime import datetime, timedelta, timezone
from src.services.cache_service import (
    CacheService,
    CacheConfig,
    CacheStrategy,
    CacheItem,
)


@pytest.mark.asyncio
async def test_get_returns_default_when_not_initialized():
    config = CacheConfig(strategy=CacheStrategy.MEMORY)
    cache = CacheService(config)
    result = await cache.get("missing_key", default="default_value")
    assert result == "default_value"


@pytest.mark.asyncio
async def test_get_returns_value_from_memory_cache():
    config = CacheConfig(strategy=CacheStrategy.MEMORY)
    cache = CacheService(config)
    await cache.initialize()
    key = "test_key"
    cache_key = cache._generate_key(key)
    item = CacheItem(
        value="cached_value",
        created_at=datetime.now(timezone.utc),
        expires_at=None,
        hits=0,
        tags={},
    )
    cache._memory_cache[cache_key] = item
    result = await cache.get(key)
    assert result == "cached_value"
    assert cache._memory_cache[cache_key].hits == 1


@pytest.mark.asyncio
async def test_get_returns_default_if_expired_in_memory_cache():
    config = CacheConfig(strategy=CacheStrategy.MEMORY)
    cache = CacheService(config)
    await cache.initialize()
    key = "expired_key"
    cache_key = cache._generate_key(key)
    item = CacheItem(
        value="expired_value",
        created_at=datetime.now(timezone.utc) - timedelta(hours=2),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
        hits=0,
        tags={},
    )
    cache._memory_cache[cache_key] = item
    result = await cache.get(key, default="default_value")
    assert result == "default_value"
    assert cache_key not in cache._memory_cache


@pytest.mark.asyncio
async def test_get_returns_value_from_redis(monkeypatch):
    config = CacheConfig(strategy=CacheStrategy.REDIS)
    cache = CacheService(config)
    await cache.initialize()
    key = "redis_key"
    cache_key = cache._generate_key(key)
    value = {"foo": "bar"}
    serialized = cache._serialize_value(value)

    class FakeRedisClient:
        async def get(self, k):
            assert k == cache_key
            return serialized

    cache._redis_client = FakeRedisClient()
    result = await cache.get(key)
    assert result == value


@pytest.mark.asyncio
async def test_get_returns_default_if_redis_returns_none(monkeypatch):
    config = CacheConfig(strategy=CacheStrategy.REDIS)
    cache = CacheService(config)
    await cache.initialize()
    key = "missing_redis_key"
    cache_key = cache._generate_key(key)

    class FakeRedisClient:
        async def get(self, k):
            assert k == cache_key
            return None

    cache._redis_client = FakeRedisClient()
    result = await cache.get(key, default="default_value")
    assert result == "default_value"


@pytest.mark.asyncio
async def test_get_tiered_strategy_populates_memory(monkeypatch):
    config = CacheConfig(strategy=CacheStrategy.TIERED)
    cache = CacheService(config)
    await cache.initialize()
    key = "tiered_key"
    cache_key = cache._generate_key(key)
    value = [1, 2, 3]
    serialized = cache._serialize_value(value)

    class FakeRedisClient:
        async def get(self, k):
            return serialized

    async def fake_set_memory(k, v):
        cache._memory_cache[k] = CacheItem(
            value=v,
            created_at=datetime.now(timezone.utc),
            expires_at=None,
            hits=1,
            tags={},
        )

    cache._redis_client = FakeRedisClient()
    cache._set_memory = fake_set_memory
    result = await cache.get(key)
    assert result == value
    assert cache_key in cache._memory_cache


@pytest.mark.asyncio
async def test_get_handles_exception_and_returns_default(monkeypatch):
    config = CacheConfig(strategy=CacheStrategy.REDIS)
    cache = CacheService(config)
    await cache.initialize()
    key = "error_key"
    cache_key = cache._generate_key(key)

    class FakeRedisClient:
        async def get(self, k):
            raise Exception("Redis error")

    cache._redis_client = FakeRedisClient()
    result = await cache.get(key, default="default_value")
    assert result == "default_value"
