#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分布式爬虫模块
支持多节点协同爬取、任务分发、结果汇总
"""

import json
import uuid
import time
import hashlib
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime
from enum import Enum
import logging
import threading

logger = logging.getLogger(__name__)

# 尝试导入Redis
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis未安装，分布式功能不可用")


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class DistributedCrawler:
    """
    分布式爬虫管理器
    使用Redis作为消息队列和数据存储
    """

    def __init__(self, redis_url: str = "redis://localhost:6379/0",
                 crawler_id: str = None, master: bool = True):
        """
        初始化分布式爬虫

        Args:
            redis_url: Redis连接URL
            crawler_id: 爬虫节点ID
            master: 是否为主节点（负责任务分发）
        """
        self.redis_url = redis_url
        self.crawler_id = crawler_id or f"crawler_{uuid.uuid4().hex[:8]}"
        self.master = master
        self.redis = None

        if REDIS_AVAILABLE:
            self._init_redis()
        else:
            logger.error("Redis不可用，分布式功能无法使用")

        # 回调函数
        self.task_handlers = {}

    def _init_redis(self):
        """初始化Redis连接"""
        try:
            self.redis = redis.from_url(self.redis_url, decode_responses=True)
            self.redis.ping()
            logger.info(f"Redis连接成功: {self.crawler_id}")
        except Exception as e:
            logger.error(f"Redis连接失败: {e}")
            self.redis = None

    def _get_queue_name(self, task_type: str) -> str:
        """获取任务队列名称"""
        return f"crawler:queue:{task_type}"

    def _get_result_name(self, task_id: str) -> str:
        """获取结果存储键名"""
        return f"crawler:result:{task_id}"

    def _get_lock_name(self, resource: str) -> str:
        """获取分布式锁键名"""
        return f"crawler:lock:{resource}"

    def _get_stats_key(self) -> str:
        """获取统计信息键名"""
        return "crawler:stats"

    def register_task_handler(self, task_type: str, handler: Callable):
        """
        注册任务处理器

        Args:
            task_type: 任务类型
            handler: 处理函数
        """
        self.task_handlers[task_type] = handler
        logger.info(f"注册任务处理器: {task_type}")

    def submit_task(self, task_type: str, task_data: Dict,
                   priority: int = 0) -> str:
        """
        提交任务到队列

        Args:
            task_type: 任务类型
            task_data: 任务数据
            priority: 优先级（数值越大优先级越高）

        Returns:
            任务ID
        """
        if not self.redis:
            logger.error("Redis未连接，无法提交任务")
            return None

        task_id = f"{task_type}_{uuid.uuid4().hex[:12]}"
        task = {
            "task_id": task_id,
            "task_type": task_type,
            "data": task_data,
            "priority": priority,
            "submitted_at": datetime.now().isoformat(),
            "submitted_by": self.crawler_id
        }

        # 使用有序集合实现优先级队列
        queue_name = self._get_queue_name(task_type)
        self.redis.zadd(queue_name, {json.dumps(task): priority})

        # 更新统计
        self._incr_stat("tasks_submitted")

        logger.info(f"提交任务: {task_id}, 类型: {task_type}")
        return task_id

    def submit_batch(self, task_type: str, tasks_data: List[Dict],
                    priority: int = 0) -> List[str]:
        """
        批量提交任务

        Args:
            task_type: 任务类型
            tasks_data: 任务数据列表
            priority: 优先级

        Returns:
            任务ID列表
        """
        task_ids = []
        for data in tasks_data:
            task_id = self.submit_task(task_type, data, priority)
            if task_id:
                task_ids.append(task_id)
        return task_ids

    def get_task(self, task_type: str, timeout: int = 5) -> Optional[Dict]:
        """
        从队列获取任务（阻塞）

        Args:
            task_type: 任务类型
            timeout: 超时时间（秒）

        Returns:
            任务数据
        """
        if not self.redis:
            return None

        queue_name = self._get_queue_name(task_type)

        # 使用有序集合获取最高优先级的任务
        result = self.redis.bzpopmax(queue_name, timeout=timeout)

        if result:
            _, task_json = result
            task = json.loads(task_json)

            # 标记任务为运行中
            task["status"] = TaskStatus.RUNNING.value
            task["started_at"] = datetime.now().isoformat()
            task["worker_id"] = self.crawler_id

            # 存储任务状态
            self.redis.hset(f"crawler:task:{task['task_id']}", mapping={
                "status": TaskStatus.RUNNING.value,
                "worker_id": self.crawler_id,
                "started_at": task["started_at"]
            })

            # 设置任务过期时间（24小时）
            self.redis.expire(f"crawler:task:{task['task_id']}", 86400)

            self._incr_stat("tasks_started")
            logger.info(f"获取任务: {task['task_id']}")
            return task

        return None

    def complete_task(self, task_id: str, result: Any = None):
        """
        完成任务

        Args:
            task_id: 任务ID
            result: 任务结果
        """
        if not self.redis:
            return

        # 存储结果
        result_data = {
            "task_id": task_id,
            "status": TaskStatus.COMPLETED.value,
            "completed_at": datetime.now().isoformat(),
            "worker_id": self.crawler_id,
            "result": json.dumps(result) if result else None
        }

        self.redis.hset(f"crawler:result:{task_id}", mapping=result_data)
        self.redis.expire(f"crawler:result:{task_id}", 86400)

        # 更新任务状态
        self.redis.hset(f"crawler:task:{task_id}", "status", TaskStatus.COMPLETED.value)

        self._incr_stat("tasks_completed")
        logger.info(f"任务完成: {task_id}")

    def fail_task(self, task_id: str, error: str):
        """
        标记任务失败

        Args:
            task_id: 任务ID
            error: 错误信息
        """
        if not self.redis:
            return

        # 更新任务状态
        self.redis.hset(f"crawler:task:{task_id}", mapping={
            "status": TaskStatus.FAILED.value,
            "error": error,
            "failed_at": datetime.now().isoformat()
        })

        self._incr_stat("tasks_failed")
        logger.error(f"任务失败: {task_id}, 错误: {error}")

    def get_task_result(self, task_id: str, timeout: int = 30) -> Optional[Dict]:
        """
        获取任务结果

        Args:
            task_id: 任务ID
            timeout: 超时时间

        Returns:
            任务结果
        """
        if not self.redis:
            return None

        start_time = time.time()
        while time.time() - start_time < timeout:
            result = self.redis.hgetall(f"crawler:result:{task_id}")
            if result and result.get("status") == TaskStatus.COMPLETED.value:
                return result
            elif result and result.get("status") == TaskStatus.FAILED.value:
                return result

            time.sleep(0.5)

        return None

    def acquire_lock(self, resource: str, timeout: int = 10) -> bool:
        """
        获取分布式锁

        Args:
            resource: 资源名称
            timeout: 锁超时时间

        Returns:
            是否获取成功
        """
        if not self.redis:
            return False

        lock_name = self._get_lock_name(resource)
        lock_value = f"{self.crawler_id}:{time.time()}"

        # 使用SET NX EX实现分布式锁
        acquired = self.redis.set(lock_name, lock_value, nx=True, ex=timeout)

        if acquired:
            logger.debug(f"获取锁: {resource}")
        else:
            logger.debug(f"获取锁失败: {resource}")

        return bool(acquired)

    def release_lock(self, resource: str):
        """释放分布式锁"""
        if not self.redis:
            return

        lock_name = self._get_lock_name(resource)
        self.redis.delete(lock_name)
        logger.debug(f"释放锁: {resource}")

    def _incr_stat(self, stat_name: str, value: int = 1):
        """增加统计计数"""
        if not self.redis:
            return

        stats_key = self._get_stats_key()
        self.redis.hincrby(stats_key, stat_name, value)
        self.redis.hincrby(stats_key, f"{stat_name}_at", int(time.time()))

    def get_stats(self) -> Dict:
        """获取统计信息"""
        if not self.redis:
            return {}

        stats_key = self._get_stats_key()
        stats = self.redis.hgetall(stats_key)

        # 获取活跃worker数
        workers = self.redis.smembers("crawler:workers")

        # 获取队列长度
        queues = {}
        for task_type in ["financial", "ecommerce", "social", "generic"]:
            queue_name = self._get_queue_name(task_type)
            queues[task_type] = self.redis.zcard(queue_name)

        return {
            "stats": stats,
            "active_workers": len(workers),
            "queues": queues
        }

    def register_worker(self):
        """注册工作节点"""
        if not self.redis:
            return

        self.redis.sadd("crawler:workers", self.crawler_id)
        self.redis.expire("crawler:workers", 300)  # 5分钟心跳

    def unregister_worker(self):
        """注销工作节点"""
        if not self.redis:
            return

        self.redis.srem("crawler:workers", self.crawler_id)

    def start_worker(self, task_types: List[str]):
        """
        启动工作节点

        Args:
            task_types: 监听的任务类型列表
        """
        if not self.redis:
            logger.error("Redis未连接")
            return

        self.register_worker()
        logger.info(f"工作节点启动: {self.crawler_id}, 监听: {task_types}")

        while True:
            for task_type in task_types:
                task = self.get_task(task_type, timeout=1)
                if task:
                    self._process_task(task)

            # 定期发送心跳
            self.register_worker()

    def _process_task(self, task: Dict):
        """处理任务"""
        task_type = task.get("task_type")
        task_id = task.get("task_id")

        handler = self.task_handlers.get(task_type)
        if handler:
            try:
                result = handler(task.get("data", {}))
                self.complete_task(task_id, result)
            except Exception as e:
                self.fail_task(task_id, str(e))
        else:
            self.fail_task(task_id, f"未找到处理器: {task_type}")


class DistributedLock:
    """分布式锁上下文管理器"""

    def __init__(self, crawler: DistributedCrawler, resource: str, timeout: int = 10):
        self.crawler = crawler
        self.resource = resource
        self.timeout = timeout
        self.acquired = False

    def __enter__(self):
        self.acquired = self.crawler.acquire_lock(self.resource, self.timeout)
        if not self.acquired:
            raise RuntimeError(f"无法获取锁: {self.resource}")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.acquired:
            self.crawler.release_lock(self.resource)


class CrawlerNode:
    """爬虫节点"""

    def __init__(self, node_id: str, redis_url: str = "redis://localhost:6379/0"):
        self.node_id = node_id
        self.crawler = DistributedCrawler(redis_url, node_id, master=False)

    def start(self, task_types: List[str]):
        """启动节点"""
        self.crawler.start_worker(task_types)

    def submit_task(self, task_type: str, data: Dict) -> str:
        """提交任务"""
        return self.crawler.submit_task(task_type, data)

    def get_result(self, task_id: str, timeout: int = 30) -> Dict:
        """获取结果"""
        return self.crawler.get_task_result(task_id, timeout)


# 便捷函数
def create_distributed_crawler(redis_url: str = "redis://localhost:6379/0",
                              crawler_id: str = None) -> DistributedCrawler:
    """创建分布式爬虫"""
    return DistributedCrawler(redis_url, crawler_id)


if __name__ == "__main__":
    if not REDIS_AVAILABLE:
        print("Redis未安装")
        exit(1)

    # 测试
    crawler = DistributedCrawler()

    # 注册任务处理器
    def crawl_url(data):
        url = data.get("url")
        print(f"爬取: {url}")
        return {"status": "ok", "url": url}

    crawler.register_task_handler("crawl_url", crawl_url)

    # 主节点：提交任务
    if crawler.master:
        task_id = crawler.submit_task("crawl_url", {"url": "https://example.com"})
        print(f"提交任务: {task_id}")

    # 工作节点：获取并处理任务
    # crawler.start_worker(["crawl_url"])
