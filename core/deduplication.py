#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
URL去重模块
提供多种去重策略：内存去重、Bloom Filter去重、数据库去重
"""

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Set, Optional, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class MemoryDeduplicator:
    """内存去重（适合小规模）"""

    def __init__(self):
        self.seen_urls: Set[str] = set()

    def add(self, url: str) -> bool:
        """添加URL，返回是否已存在"""
        url_normalized = self._normalize_url(url)
        if url_normalized in self.seen_urls:
            return False
        self.seen_urls.add(url_normalized)
        return True

    def __contains__(self, url: str) -> bool:
        """检查URL是否已存在"""
        return self._normalize_url(url) in self.seen_urls

    def __len__(self) -> int:
        return len(self.seen_urls)

    def clear(self):
        """清空已记录的URL"""
        self.seen_urls.clear()

    @staticmethod
    def _normalize_url(url: str) -> str:
        """标准化URL（去除锚点、规范化）"""
        # 去除锚点
        url = url.split('#')[0]
        # 去除末尾斜杠（可选）
        # url = url.rstrip('/')
        return url

    def get_count(self) -> int:
        """获取已去重的URL数量"""
        return len(self.seen_urls)


class BloomFilterDeduplicator:
    """
    Bloom Filter去重（适合大规模）
    特点：空间效率高，可能存在误判（false positive），但不会漏判
    """

    def __init__(self, expected_items: int = 1000000, false_positive_rate: float = 0.001):
        """
        初始化Bloom Filter

        Args:
            expected_items: 预期存储的元素数量
            false_positive_rate: 期望的误判率
        """
        self.expected_items = expected_items
        self.false_positive_rate = false_positive_rate

        # 计算最优参数
        # m = -n * ln(p) / (ln(2)^2)
        import math
        size = int(-expected_items * math.log(false_positive_rate) / (math.log(2) ** 2))
        # k = (m/n) * ln(2)
        hashes = max(1, int(size / expected_items * math.log(2)))

        self.size = size
        self.num_hashes = hashes
        self.bit_array = [False] * size

        logger.info(f"Bloom Filter初始化: 预期 {expected_items} 条, 误判率 {false_positive_rate}, "
                    f"位数组大小 {size}, 哈希函数数量 {hashes}")

    def add(self, url: str) -> bool:
        """
        添加URL，返回是否已存在（可能误判）
        """
        url_normalized = self._normalize_url(url)
        indices = self._get_bit_indices(url_normalized)

        # 检查是否已存在（所有位都为1）
        exists = all(self.bit_array[i] for i in indices)

        # 设置位
        for i in indices:
            self.bit_array[i] = True

        return exists

    def __contains__(self, url: str) -> bool:
        """检查URL是否已存在（可能误判）"""
        url_normalized = self._normalize_url(url)
        indices = self._get_bit_indices(url_normalized)
        return all(self.bit_array[i] for i in indices)

    def __len__(self) -> int:
        """返回估计的元素数量"""
        # 近似计算
        import math
        bits_set = sum(self.bit_array)
        if bits_set == 0:
            return 0
        m = self.size
        k = self.num_hashes
        # n = -m/k * ln(1 - bits_set/m)
        n = -m / k * math.log(1 - bits_set / m)
        return int(n)

    def clear(self):
        """清空Bloom Filter"""
        self.bit_array = [False] * self.size

    @staticmethod
    def _normalize_url(url: str) -> str:
        """标准化URL"""
        url = url.split('#')[0]
        return url.lower()

    def _get_bit_indices(self, url: str) -> List[int]:
        """获取URL对应的位数组索引"""
        indices = []

        # 使用多个哈希函数
        for i in range(self.num_hashes):
            # 组合URL和哈希索引
            combined = f"{url}:{i}"
            hash_val = int(hashlib.md5(combined.encode()).hexdigest(), 16)
            index = hash_val % self.size
            indices.append(index)

        return indices


class DatabaseDeduplicator:
    """
    数据库去重（适合持久化存储）
    支持URL去重和数据变更检测
    """

    def __init__(self, db_path: str = "output/deduplication.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # URL去重表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS url_seen (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                url_hash TEXT NOT NULL,
                crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'pending'
            )
        """)

        # 创建索引加速查询
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_url_hash ON url_seen(url_hash)
        """)

        # 数据变更检测表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS data_signatures (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_key TEXT UNIQUE NOT NULL,
                signature TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def add_url(self, url: str, status: str = 'completed') -> bool:
        """
        添加URL，返回是否已存在

        Args:
            url: URL
            status: 爬取状态 (pending/completed/failed)

        Returns:
            URL是否已存在
        """
        url_normalized = self._normalize_url(url)
        url_hash = self._hash_url(url_normalized)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            # 检查是否存在
            cursor.execute("SELECT id FROM url_seen WHERE url_hash = ?", (url_hash,))
            exists = cursor.fetchone() is not None

            if not exists:
                cursor.execute(
                    "INSERT INTO url_seen (url, url_hash, status) VALUES (?, ?, ?)",
                    (url_normalized, url_hash, status)
                )
                conn.commit()

            return exists

        except sqlite3.Error as e:
            logger.error(f"URL去重数据库错误: {e}")
            return False
        finally:
            conn.close()

    def is_url_seen(self, url: str) -> bool:
        """检查URL是否已爬取"""
        url_hash = self._hash_url(self._normalize_url(url))

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT id FROM url_seen WHERE url_hash = ?", (url_hash,))
            return cursor.fetchone() is not None
        finally:
            conn.close()

    def update_url_status(self, url: str, status: str):
        """更新URL状态"""
        url_hash = self._hash_url(self._normalize_url(url))

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "UPDATE url_seen SET status = ?, crawled_at = CURRENT_TIMESTAMP WHERE url_hash = ?",
                (status, url_hash)
            )
            conn.commit()
        finally:
            conn.close()

    def get_pending_urls(self, limit: int = 100) -> List[str]:
        """获取待爬取的URL列表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "SELECT url FROM url_seen WHERE status = 'pending' LIMIT ?",
                (limit,)
            )
            return [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()

    def get_stats(self) -> dict:
        """获取去重统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT COUNT(*) FROM url_seen")
            total = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM url_seen WHERE status = 'completed'")
            completed = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM url_seen WHERE status = 'pending'")
            pending = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM url_seen WHERE status = 'failed'")
            failed = cursor.fetchone()[0]

            return {
                "total": total,
                "completed": completed,
                "pending": pending,
                "failed": failed
            }
        finally:
            conn.close()

    def check_data_changed(self, data_key: str, new_content: str) -> bool:
        """
        检查数据是否已变更

        Args:
            data_key: 数据唯一标识（如URL、产品ID等）
            new_content: 新内容

        Returns:
            数据是否发生变化
        """
        new_signature = self._hash_content(new_content)

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "SELECT signature FROM data_signatures WHERE data_key = ?",
                (data_key,)
            )
            row = cursor.fetchone()

            if row is None:
                # 新数据，插入
                cursor.execute(
                    "INSERT INTO data_signatures (data_key, signature) VALUES (?, ?)",
                    (data_key, new_signature)
                )
                conn.commit()
                return True

            old_signature = row[0]
            if old_signature != new_signature:
                # 数据已更新
                cursor.execute(
                    "UPDATE data_signatures SET signature = ?, updated_at = CURRENT_TIMESTAMP WHERE data_key = ?",
                    (new_signature, data_key)
                )
                conn.commit()
                return True

            return False

        finally:
            conn.close()

    def clear_old_records(self, days: int = 30):
        """清理旧记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute(
                "DELETE FROM url_seen WHERE crawled_at < datetime('now', '-{} days')".format(days),
            )
            deleted = cursor.rowcount
            conn.commit()
            logger.info(f"已清理 {deleted} 条过期URL记录")
            return deleted
        finally:
            conn.close()

    @staticmethod
    def _normalize_url(url: str) -> str:
        """标准化URL"""
        url = url.split('#')[0]
        return url.lower().strip()

    @staticmethod
    def _hash_url(url: str) -> str:
        """URL哈希"""
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    @staticmethod
    def _hash_content(content: str) -> str:
        """内容哈希"""
        return hashlib.md5(content.encode()).hexdigest()


class DeduplicationManager:
    """
    去重管理器
    统一管理多种去重策略
    """

    def __init__(self, strategy: str = "memory", db_path: str = "output/deduplication.db"):
        """
        初始化去重管理器

        Args:
            strategy: 去重策略 (memory/bloom/database)
            db_path: 数据库路径（仅database策略需要）
        """
        self.strategy = strategy

        if strategy == "memory":
            self.deduplicator = MemoryDeduplicator()
        elif strategy == "bloom":
            self.deduplicator = BloomFilterDeduplicator()
        elif strategy == "database":
            self.deduplicator = DatabaseDeduplicator(db_path)
        else:
            raise ValueError(f"未知去重策略: {strategy}")

        logger.info(f"去重管理器初始化: 策略={strategy}")

    def add(self, url: str) -> bool:
        """
        添加URL，返回是否已存在

        Returns:
            URL是否已存在（True=已存在，False=新URL）
        """
        return self.deduplicator.add(url)

    def is_seen(self, url: str) -> bool:
        """检查URL是否已存在"""
        return url in self.deduplicator

    def get_count(self) -> int:
        """获取已去重的URL数量"""
        return len(self.deduplicator)

    def clear(self):
        """清空去重记录"""
        self.deduplicator.clear()

    def get_stats(self) -> dict:
        """获取统计信息（仅database策略）"""
        if hasattr(self.deduplicator, 'get_stats'):
            return self.deduplicator.get_stats()
        return {"count": len(self.deduplicator)}


# 便捷函数
def create_deduplicator(strategy: str = "memory", **kwargs):
    """创建去重器的便捷函数"""
    if strategy == "database":
        return DeduplicationManager(strategy, kwargs.get("db_path", "output/deduplication.db"))
    return DeduplicationManager(strategy)


if __name__ == "__main__":
    # 测试
    dedup = Deduplicator("database")

    # 测试URL去重
    urls = [
        "https://example.com/page1",
        "https://example.com/page1",  # 重复
        "https://example.com/page2",
    ]

    for url in urls:
        exists = dedup.add(url)
        print(f"URL: {url}, 已存在: {exists}")

    # 测试数据变更检测
    key = "product_123"
    print(f"\n数据变更检测:")
    changed1 = dedup.check_data_changed(key, "内容A")
    print(f"  首次添加: 变更={changed1}")
    changed2 = dedup.check_data_changed(key, "内容A")
    print(f"  相同内容: 变更={changed2}")
    changed3 = dedup.check_data_changed(key, "内容B")
    print(f"  不同内容: 变更={changed3}")

    # 统计
    print(f"\n统计: {dedup.get_stats()}")
