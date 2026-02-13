#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Redis缓存模块
提供数据缓存、会话存储、分布式锁功能
"""

import json
import pickle
import hashlib
from typing import Any, Optional, List, Dict
from datetime import datetime, timedelta
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

# 尝试导入Redis
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis未安装，缓存功能不可用")


class RedisCache:
    """
    Redis缓存管理器
    提供多种缓存策略
    """

    def __init__(self, redis_url: str = "redis://localhost:6379/0",
                 prefix: str = "cache"):
        """
        初始化Redis缓存

        Args:
            redis_url: Redis连接URL
            prefix: 键前缀
        """
        self.redis_url = redis_url
        self.prefix = prefix
        self.redis = None

        if REDIS_AVAILABLE:
            self._init_redis()
        else:
            logger.error("Redis不可用，缓存功能无法使用")

    def _init_redis(self):
        """初始化Redis连接"""
        try:
            self.redis = redis.from_url(self.redis_url, decode_responses=True)
            self.redis.ping()
            logger.info(f"Redis缓存连接成功")
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            self.redis = None

    def _make_key(self, key: str) -> str:
        """生成带前缀的键"""
        return f"{self.prefix}:{key}"

    def set(self, key: str, value: Any, expire: int = None) -> bool:
        """
        设置缓存

        Args:
            key: 键
            value: 值
            expire: 过期时间（秒）

        Returns:
            是否成功
        """
        if not self.redis:
            return False

        try:
            full_key = self._make_key(key)

            # 序列化值
            if isinstance(value, (dict, list)):
                serialized = json.dumps(value)
            else:
                serialized = str(value)

            if expire:
                self.redis.setex(full_key, expire, serialized)
            else:
                self.redis.set(full_key, serialized)

            return True
        except Exception as e:
            logger.error(f"设置缓存失败: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取缓存

        Args:
            key: 键
            default: 默认值

        Returns:
            缓存值
        """
        if not self.redis:
            return default

        try:
            full_key = self._make_key(key)
            value = self.redis.get(full_key)

            if value is None:
                return default

            # 尝试解析JSON
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value

        except Exception as e:
            logger.error(f"获取缓存失败: {e}")
            return default

    def delete(self, key: str) -> bool:
        """删除缓存"""
        if not self.redis:
            return False

        try:
            full_key = self._make_key(key)
            self.redis.delete(full_key)
            return True
        except Exception as e:
            logger.error(f"删除缓存失败: {e}")
            return False

    def exists(self, key: str) -> bool:
        """检查键是否存在"""
        if not self.redis:
            return False

        try:
            full_key = self._make_key(key)
            return bool(self.redis.exists(full_key))
        except Exception as e:
            logger.error(f"检查键失败: {e}")
            return False

    def expire(self, key: str, expire: int) -> bool:
        """设置键的过期时间"""
        if not self.redis:
            return False

        try:
            full_key = self._make_key(key)
            return self.redis.expire(full_key, expire)
        except Exception as e:
            logger.error(f"设置过期时间失败: {e}")
            return False

    def ttl(self, key: str) -> int:
        """获取键的剩余过期时间"""
        if not self.redis:
            return -1

        try:
            full_key = self._make_key(key)
            return self.redis.ttl(full_key)
        except Exception as e:
            logger.error(f"获取TTL失败: {e}")
            return -1

    def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """批量获取缓存"""
        if not self.redis:
            return {}

        try:
            full_keys = [self._make_key(k) for k in keys]
            values = self.redis.mget(full_keys)

            result = {}
            for key, value in zip(keys, values):
                if value:
                    try:
                        result[key] = json.loads(value)
                    except json.JSONDecodeError:
                        result[key] = value

            return result
        except Exception as e:
            logger.error(f"批量获取缓存失败: {e}")
            return {}

    def set_many(self, mapping: Dict[str, Any], expire: int = None) -> bool:
        """批量设置缓存"""
        if not self.redis:
            return False

        try:
            pipe = self.redis.pipeline()
            for key, value in mapping.items():
                full_key = self._make_key(key)
                if isinstance(value, (dict, list)):
                    serialized = json.dumps(value)
                else:
                    serialized = str(value)

                if expire:
                    pipe.setex(full_key, expire, serialized)
                else:
                    pipe.set(full_key, serialized)

            pipe.execute()
            return True
        except Exception as e:
            logger.error(f"批量设置缓存失败: {e}")
            return False

    def clear_pattern(self, pattern: str) -> int:
        """清除匹配模式的所有键"""
        if not self.redis:
            return 0

        try:
            full_pattern = self._make_key(pattern)
            keys = self.redis.keys(full_pattern)
            if keys:
                return self.redis.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"清除缓存失败: {e}")
            return 0

    def get_stats(self) -> Dict:
        """获取缓存统计"""
        if not self.redis:
            return {}

        info = self.redis.info("stats")
        memory = self.redis.info("memory")

        return {
            "total_connections": info.get("total_connections_received", 0),
            "total_commands": info.get("total_commands_processed", 0),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "used_memory": memory.get("used_memory_human", "0"),
            "connected": True
        }


class SessionManager:
    """
    会话管理器
    使用Redis存储用户会话
    """

    def __init__(self, redis_url: str = "redis://localhost:6379/0",
                 prefix: str = "session", default_expire: int = 3600):
        """
        初始化会话管理器

        Args:
            redis_url: Redis连接URL
            prefix: 键前缀
            default_expire: 默认过期时间（秒）
        """
        self.redis_url = redis_url
        self.prefix = prefix
        self.default_expire = default_expire
        self.redis = None

        if REDIS_AVAILABLE:
            self._init_redis()

    def _init_redis(self):
        """初始化Redis"""
        try:
            self.redis = redis.from_url(self.redis_url, decode_responses=True)
            self.redis.ping()
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            self.redis = None

    def _make_key(self, session_id: str) -> str:
        """生成会话键"""
        return f"{self.prefix}:{session_id}"

    def create(self, session_id: str, data: Dict = None, expire: int = None) -> bool:
        """创建会话"""
        if not self.redis:
            return False

        try:
            key = self._make_key(session_id)
            session_data = {
                "created_at": datetime.now().isoformat(),
                "data": json.dumps(data or {})
            }

            expire = expire or self.default_expire
            self.redis.hmset(key, session_data)
            self.redis.expire(key, expire)

            return True
        except Exception as e:
            logger.error(f"创建会话失败: {e}")
            return False

    def get(self, session_id: str) -> Optional[Dict]:
        """获取会话"""
        if not self.redis:
            return None

        try:
            key = self._make_key(session_id)
            data = self.redis.hgetall(key)

            if not data:
                return None

            session_data = {
                "session_id": session_id,
                "created_at": data.get("created_at"),
                "data": json.loads(data.get("data", "{}"))
            }

            # 更新最后访问时间
            self.redis.expire(key, self.default_expire)

            return session_data
        except Exception as e:
            logger.error(f"获取会话失败: {e}")
            return None

    def set(self, session_id: str, key: str, value: Any) -> bool:
        """设置会话值"""
        if not self.redis:
            return False

        try:
            data_key = f"data:{key}"
            full_key = self._make_key(session_id)

            # 获取现有数据
            existing = self.redis.hget(full_key, "data")
            session_data = json.loads(existing) if existing else {}

            # 更新数据
            session_data[key] = value

            # 保存
            self.redis.hset(full_key, "data", json.dumps(session_data))
            self.redis.expire(full_key, self.default_expire)

            return True
        except Exception as e:
            logger.error(f"设置会话值失败: {e}")
            return False

    def get_value(self, session_id: str, key: str, default: Any = None) -> Any:
        """获取会话值"""
        session = self.get(session_id)
        if session:
            return session.get("data", {}).get(key, default)
        return default

    def delete(self, session_id: str) -> bool:
        """删除会话"""
        if not self.redis:
            return False

        try:
            key = self._make_key(session_id)
            self.redis.delete(key)
            return True
        except Exception as e:
            logger.error(f"删除会话失败: {e}")
            return False

    def refresh(self, session_id: str) -> bool:
        """刷新会话过期时间"""
        if not self.redis:
            return False

        try:
            key = self._make_key(session_id)
            return self.redis.expire(key, self.default_expire)
        except Exception as e:
            logger.error(f"刷新会话失败: {e}")
            return False


class RateLimiter:
    """
    速率限制器
    使用Redis实现分布式限流
    """

    def __init__(self, redis_url: str = "redis://localhost:6379/0",
                 prefix: str = "ratelimit"):
        self.redis_url = redis_url
        self.prefix = prefix
        self.redis = None

        if REDIS_AVAILABLE:
            self._init_redis()

    def _init_redis(self):
        try:
            self.redis = redis.from_url(self.redis_url, decode_responses=True)
            self.redis.ping()
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")

    def _make_key(self, key: str) -> str:
        return f"{self.prefix}:{key}"

    def is_allowed(self, key: str, limit: int, window: int) -> bool:
        """
        检查请求是否允许

        Args:
            key: 限流键
            limit: 限制次数
            window: 时间窗口（秒）

        Returns:
            是否允许
        """
        if not self.redis:
            return True  # Redis不可用时放行

        try:
            full_key = self._make_key(key)
            now = datetime.now().timestamp()

            # 使用滑动窗口
            self.redis.zremrangebyscore(full_key, 0, now - window)

            count = self.redis.zcard(full_key)

            if count >= limit:
                return False

            # 添加新请求
            self.redis.zadd(full_key, {str(now): now})
            self.redis.expire(full_key, window)

            return True

        except Exception as e:
            logger.error(f"限流检查失败: {e}")
            return True

    def get_remaining(self, key: str, limit: int, window: int) -> int:
        """获取剩余可用次数"""
        if not self.redis:
            return limit

        try:
            full_key = self._make_key(key)
            now = datetime.now().timestamp()
            self.redis.zremrangebyscore(full_key, 0, now - window)

            count = self.redis.zcard(full_key)
            return max(0, limit - count)

        except Exception as e:
            logger.error(f"获取剩余次数失败: {e}")
            return limit


class DistributedCounter:
    """
    分布式计数器
    """

    def __init__(self, redis_url: str = "redis://localhost:6379/0",
                 prefix: str = "counter"):
        self.redis_url = redis_url
        self.prefix = prefix
        self.redis = None

        if REDIS_AVAILABLE:
            self._init_redis()

    def _init_redis(self):
        try:
            self.redis = redis.from_url(self.redis_url, decode_responses=True)
            self.redis.ping()
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")

    def _make_key(self, key: str) -> str:
        return f"{self.prefix}:{key}"

    def incr(self, key: str, amount: int = 1) -> int:
        """增加计数"""
        if not self.redis:
            return 0

        try:
            full_key = self._make_key(key)
            return self.redis.incrby(full_key, amount)
        except Exception as e:
            logger.error(f"计数增加失败: {e}")
            return 0

    def decr(self, key: str, amount: int = 1) -> int:
        """减少计数"""
        if not self.redis:
            return 0

        try:
            full_key = self._make_key(key)
            return self.redis.decrby(full_key, amount)
        except Exception as e:
            logger.error(f"计数减少失败: {e}")
            return 0

    def get(self, key: str) -> int:
        """获取计数"""
        if not self.redis:
            return 0

        try:
            full_key = self._make_key(key)
            value = self.redis.get(full_key)
            return int(value) if value else 0
        except Exception as e:
            logger.error(f"获取计数失败: {e}")
            return 0

    def reset(self, key: str) -> bool:
        """重置计数"""
        if not self.redis:
            return False

        try:
            full_key = self._make_key(key)
            self.redis.delete(full_key)
            return True
        except Exception as e:
            logger.error(f"重置计数失败: {e}")
            return False


# 便捷函数
def create_cache(redis_url: str = "redis://localhost:6379/0",
               prefix: str = "cache") -> RedisCache:
    """创建缓存管理器"""
    return RedisCache(redis_url, prefix)


def create_session_manager(redis_url: str = "redis://localhost:6379/0") -> SessionManager:
    """创建会话管理器"""
    return SessionManager(redis_url)


def create_rate_limiter(redis_url: str = "redis://localhost:6379/0") -> RateLimiter:
    """创建速率限制器"""
    return RateLimiter(redis_url)


if __name__ == "__main__":
    if not REDIS_AVAILABLE:
        print("Redis未安装")
        exit(1)

    # 测试
    cache = create_cache()

    # 设置缓存
    cache.set("test_key", {"name": "test", "value": 123}, expire=60)

    # 获取缓存
    value = cache.get("test_key")
    print(f"缓存值: {value}")

    # 限流测试
    limiter = create_rate_limiter()
    for i in range(15):
        allowed = limiter.is_allowed("api_request", limit=10, window=60)
        print(f"请求 {i+1}: {'允许' if allowed else '拒绝'}")
