# src/services/cache_service.py
"""Caching service for LLM responses and frequently accessed data."""

import asyncio
import hashlib
import json
import logging
import pickle
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, Optional

import redis.asyncio as redis
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class CacheStrategy(Enum):
    """Cache strategy types."""

    MEMORY = "memory"
    REDIS = "redis"
    TIERED = "tiered"  # Memory + Redis


@dataclass
class CacheConfig:
    """Cache configuration."""

    strategy: CacheStrategy = CacheStrategy.MEMORY
    redis_url: str = "redis://localhost:6379"
    memory_max_size: int = 1000
    default_ttl: int = 3600  # 1 hour in seconds
    namespace: str = "aero_turbine"


class CacheItem(BaseModel):
    """Cache item with metadata."""

    value: Any
    created_at: datetime
    expires_at: Optional[datetime] = None
    hits: int = 0
    tags: Dict[str, str] = None


class CacheService:
    """Caching service with multiple strategies."""

    def __init__(self, config: CacheConfig):
        self.config = config
        self._memory_cache: Dict[str, CacheItem] = {}
        self._redis_client: Optional[redis.Redis] = None
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the cache service."""
        try:
            if self.config.strategy in [CacheStrategy.REDIS, CacheStrategy.TIERED]:
                self._redis_client = await redis.from_url(
                    self.config.redis_url,
                    encoding="utf-8",
                    decode_responses=False,  # We'll handle serialization ourselves
                )
                # Test connection; if Redis is unavailable, fall back to memory-only
                try:
                    await self._redis_client.ping()
                    logger.info(f"Redis cache connected: {self.config.redis_url}")
                except Exception as e:
                    logger.warning(f"Redis unavailable ({e}); continuing without Redis")
                    # Disable redis client for this instance but keep strategy
                    self._redis_client = None

            self._initialized = True
            logger.info(
                f"Cache service initialized with strategy: {self.config.strategy}"
            )

        except Exception as e:
            logger.error(f"Failed to initialize cache service: {e}")
            if self.config.strategy == CacheStrategy.MEMORY:
                # Fallback to memory-only
                self.config.strategy = CacheStrategy.MEMORY
                self._initialized = True
                logger.warning("Falling back to memory-only cache")
            else:
                raise

    def _generate_key(self, key: str) -> str:
        """Generate a namespaced cache key."""
        return f"{self.config.namespace}:{key}"

    def _serialize_value(self, value: Any) -> bytes:
        """Serialize a value for caching."""
        try:
            # Try JSON first for readability
            if isinstance(value, (dict, list, str, int, float, bool, type(None))):
                return json.dumps(value).encode("utf-8")
            # Fallback to pickle
            return pickle.dumps(value)
        except Exception:
            # Final fallback to pickle
            return pickle.dumps(value)

    def _deserialize_value(self, data: bytes) -> Any:
        """Deserialize a cached value."""
        try:
            # Try JSON first
            return json.loads(data.decode("utf-8"))
        except Exception:
            # Fallback to pickle
            return pickle.loads(data)

    async def get(self, key: str, default: Any = None) -> Any:
        """Get a value from cache."""
        if not self._initialized:
            return default

        cache_key = self._generate_key(key)

        try:
            from datetime import timezone

            # Try memory cache first for tiered strategy
            if self.config.strategy in [CacheStrategy.MEMORY, CacheStrategy.TIERED]:
                if cache_key in self._memory_cache:
                    item = self._memory_cache[cache_key]
                    # Check expiration
                    now_utc = datetime.now(timezone.utc)
                    if item.expires_at and now_utc > item.expires_at:
                        await self.delete(key)
                        return default
                    # Update hit count
                    item.hits += 1
                    return item.value

            # Try Redis if a client is present (allow tests to inject a fake client)
            if self._redis_client:
                data = await self._redis_client.get(cache_key)
                if data:
                    value = self._deserialize_value(data)

                    # Also store in memory for tiered strategy
                    if self.config.strategy == CacheStrategy.TIERED:
                        await self._set_memory(cache_key, value)

                    return value

            return default

        except Exception as e:
            logger.error(f"Failed to get cache key {key}: {e}")
            return default

    async def _set_memory(
        self, key: str, value: Any, ttl: Optional[int] = None
    ) -> None:
        """Set a value in memory cache."""
        from datetime import timezone

        expires_at = None
        if ttl:
            expires_at = datetime.now(timezone.utc) + timedelta(seconds=ttl)
        item = CacheItem(
            value=value,
            created_at=datetime.now(timezone.utc),
            expires_at=expires_at,
            hits=1,
            tags={},
        )
        self._memory_cache[key] = item

        # Manage memory cache size
        if len(self._memory_cache) > self.config.memory_max_size:
            # Remove least recently used items
            sorted_items = sorted(self._memory_cache.items(), key=lambda x: x[1].hits)
            for remove_key, _ in sorted_items[
                : len(self._memory_cache) - self.config.memory_max_size
            ]:
                del self._memory_cache[remove_key]

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set a value in cache."""
        if not self._initialized:
            return False

        cache_key = self._generate_key(key)
        actual_ttl = ttl or self.config.default_ttl

        try:
            # Store in memory for memory or tiered strategies
            if self.config.strategy in [CacheStrategy.MEMORY, CacheStrategy.TIERED]:
                await self._set_memory(cache_key, value, actual_ttl)

            # Store in Redis if a client is present (allows test injection)
            if self._redis_client:
                data = self._serialize_value(value)
                await self._redis_client.setex(cache_key, actual_ttl, data)

            logger.debug(f"Cached key: {key} with TTL: {actual_ttl}")
            return True

        except Exception as e:
            logger.error(f"Failed to set cache key {key}: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """Delete a value from cache."""
        if not self._initialized:
            return False

        cache_key = self._generate_key(key)

        try:
            # Delete from memory
            if cache_key in self._memory_cache:
                del self._memory_cache[cache_key]

            # Delete from Redis (if a client is present)
            if self._redis_client:
                await self._redis_client.delete(cache_key)

            return True

        except Exception as e:
            logger.error(f"Failed to delete cache key {key}: {e}")
            return False

    async def clear(self, pattern: str = "*") -> int:
        """Clear cache entries matching a pattern."""
        if not self._initialized:
            return 0

        try:
            deleted_count = 0

            # Clear memory cache
            if pattern == "*":
                self._memory_cache.clear()
                deleted_count = len(self._memory_cache)
            else:
                keys_to_delete = [k for k in self._memory_cache.keys() if pattern in k]
                for key in keys_to_delete:
                    del self._memory_cache[key]
                deleted_count = len(keys_to_delete)

            # Clear Redis cache if a client is present
            if self._redis_client:
                redis_pattern = self._generate_key(pattern)
                keys = await self._redis_client.keys(redis_pattern)
                if keys:
                    await self._redis_client.delete(*keys)
                    deleted_count += len(keys)

            logger.info(
                f"Cleared {deleted_count} cache entries with pattern: {pattern}"
            )
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to clear cache with pattern {pattern}: {e}")
            return 0

    async def get_or_set(
        self, key: str, factory: Callable, ttl: Optional[int] = None, **factory_kwargs
    ) -> Any:
        """Get value from cache or set it using a factory function."""
        # Try to get from cache
        cached_value = await self.get(key)
        if cached_value is not None:
            return cached_value

        # Generate value using factory
        if asyncio.iscoroutinefunction(factory):
            value = await factory(**factory_kwargs)
        else:
            value = factory(**factory_kwargs)

        # Store in cache
        if value is not None:
            await self.set(key, value, ttl)

        return value

    def generate_hash_key(self, *args, **kwargs) -> str:
        """Generate a deterministic cache key from arguments."""
        # Create a string representation of all arguments
        parts = []

        for arg in args:
            if isinstance(arg, (dict, list)):
                parts.append(json.dumps(arg, sort_keys=True))
            else:
                parts.append(str(arg))

        for key, value in sorted(kwargs.items()):
            if isinstance(value, (dict, list)):
                parts.append(f"{key}:{json.dumps(value, sort_keys=True)}")
            else:
                parts.append(f"{key}:{str(value)}")

        combined = ":".join(parts)

        # Generate hash
        return hashlib.sha256(combined.encode()).hexdigest()[:32]

    async def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        stats = {
            "strategy": self.config.strategy.value,
            "memory_cache_size": len(self._memory_cache),
            "initialized": self._initialized,
        }

        if self._redis_client:
            try:
                redis_info = await self._redis_client.info()
                stats["redis_connected"] = True
                stats["redis_used_memory"] = redis_info.get("used_memory_human", "N/A")
                stats["redis_keys"] = await self._redis_client.dbsize()
            except Exception as e:
                stats["redis_connected"] = False
                stats["redis_error"] = str(e)

        return stats

    async def cleanup(self) -> None:
        """Clean up cache connections."""
        if self._redis_client:
            await self._redis_client.close()
            logger.info("Redis cache connection closed")
