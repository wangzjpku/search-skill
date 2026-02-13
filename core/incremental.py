#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增量爬取模块
支持多种增量爬取策略：ETag/Last-Modified、时间戳、变更检测
"""

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from enum import Enum
import logging
import requests

logger = logging.getLogger(__name__)


class IncrementalStrategy(Enum):
    """增量爬取策略"""
    ETAG = "etag"               # 使用ETag检测
    LAST_MODIFIED = "last_modified"  # 使用Last-Modified检测
    TIMESTAMP = "timestamp"     # 使用时间戳检测
    CONTENT_HASH = "content_hash"  # 使用内容哈希检测
    DATABASE = "database"       # 使用数据库记录检测


class IncrementalCrawler:
    """
    增量爬取器
    支持多种增量检测策略
    """

    def __init__(self, db_path: str = "output/incremental.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 资源跟踪表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resource_tracking (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                resource_url TEXT UNIQUE NOT NULL,
                resource_type TEXT,  -- page, api, data
                etag TEXT,
                last_modified TEXT,
                last_checked_at TIMESTAMP,
                last_content_hash TEXT,
                last_crawled_at TIMESTAMP,
                status TEXT DEFAULT 'unchanged',  -- unchanged, updated, new, error
                error_message TEXT
            )
        """)

        # 增量爬取配置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crawl_configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                config_key TEXT UNIQUE NOT NULL,
                config_data TEXT NOT NULL,  -- JSON存储配置
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 数据版本表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS data_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data_key TEXT UNIQUE NOT NULL,
                version INTEGER DEFAULT 1,
                content_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建索引
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_resource_url ON resource_tracking(resource_url)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_data_key ON data_versions(data_key)")

        conn.commit()
        conn.close()

    def check_should_crawl(self, url: str, strategy: IncrementalStrategy = IncrementalStrategy.ETAG) -> bool:
        """
        检查是否需要爬取

        Args:
            url: 资源URL
            strategy: 检测策略

        Returns:
            是否需要爬取
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 获取之前的记录
        cursor.execute("""
            SELECT etag, last_modified, last_content_hash, last_crawled_at
            FROM resource_tracking WHERE resource_url = ?
        """, (url,))

        row = cursor.fetchone()
        conn.close()

        if row is None:
            # 新资源，需要爬取
            return True

        etag, last_modified, content_hash, last_crawled = row

        if strategy == IncrementalStrategy.ETAG:
            return self._check_etag(url, etag)
        elif strategy == IncrementalStrategy.LAST_MODIFIED:
            return self._check_last_modified(url, last_modified)
        elif strategy == IncrementalStrategy.TIMESTAMP:
            return self._check_timestamp(url, last_crawled)
        else:
            return True

    def _check_etag(self, url: str, stored_etag: str) -> bool:
        """使用ETag检测"""
        if not stored_etag:
            return True

        try:
            response = requests.head(url, timeout=10, allow_redirects=True)
            current_etag = response.headers.get("ETag", "")

            if current_etag and current_etag != stored_etag:
                logger.info(f"ETag变化: {url}")
                return True

            return False
        except Exception as e:
            logger.warning(f"ETag检测失败: {e}")
            return True  # 检测失败时默认爬取

    def _check_last_modified(self, url: str, stored_modified: str) -> bool:
        """使用Last-Modified检测"""
        if not stored_modified:
            return True

        try:
            response = requests.head(url, timeout=10, allow_redirects=True)
            current_modified = response.headers.get("Last-Modified", "")

            if current_modified and current_modified != stored_modified:
                logger.info(f"Last-Modified变化: {url}")
                return True

            return False
        except Exception as e:
            logger.warning(f"Last-Modified检测失败: {e}")
            return True

    def _check_timestamp(self, url: str, last_crawled: str) -> bool:
        """使用时间戳检测"""
        if not last_crawled:
            return True

        # 默认超过1小时重新爬取
        try:
            last_time = datetime.fromisoformat(last_crawled)
            hours_since = (datetime.now() - last_time).total_seconds() / 3600

            if hours_since > 1:  # 1小时
                logger.info(f"超过1小时未爬取: {url}")
                return True

            return False
        except:
            return True

    def update_resource_status(self, url: str, status: str, etag: str = None,
                            last_modified: str = None, content_hash: str = None,
                            error_message: str = None):
        """更新资源状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO resource_tracking
            (resource_url, etag, last_modified, last_content_hash, last_crawled_at, status, error_message, last_checked_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (url, etag, last_modified, content_hash, datetime.now().isoformat(),
              status, error_message, datetime.now().isoformat()))

        conn.commit()
        conn.close()

    def get_resource_status(self, url: str) -> Optional[Dict]:
        """获取资源状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT resource_url, resource_type, etag, last_modified, last_content_hash,
                   last_crawled_at, status, error_message
            FROM resource_tracking WHERE resource_url = ?
        """, (url,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "url": row[0],
                "type": row[1],
                "etag": row[2],
                "last_modified": row[3],
                "content_hash": row[4],
                "last_crawled": row[5],
                "status": row[6],
                "error": row[7]
            }
        return None

    def check_data_changed(self, data_key: str, new_content: str) -> bool:
        """
        检查数据是否变更（使用哈希）

        Args:
            data_key: 数据唯一标识
            new_content: 新内容

        Returns:
            数据是否变更
        """
        new_hash = hashlib.md5(str(new_content).encode()).hexdigest()

        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT content_hash FROM data_versions WHERE data_key = ?
        """, (data_key,))

        row = cursor.fetchone()

        if row is None:
            # 新数据
            cursor.execute("""
                INSERT INTO data_versions (data_key, content_hash)
                VALUES (?, ?)
            """, (data_key, new_hash))
            conn.commit()
            conn.close()
            return True

        old_hash = row[0]

        if old_hash != new_hash:
            # 数据已更新
            cursor.execute("""
                UPDATE data_versions
                SET content_hash = ?, version = version + 1, updated_at = ?
                WHERE data_key = ?
            """, (new_hash, datetime.now().isoformat(), data_key))
            conn.commit()
            conn.close()
            return True

        conn.close()
        return False

    def get_data_version(self, data_key: str) -> Optional[int]:
        """获取数据版本号"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT version FROM data_versions WHERE data_key = ?", (data_key,))
        row = cursor.fetchone()
        conn.close()

        return row[0] if row else None

    def save_config(self, key: str, config: Dict):
        """保存爬取配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO crawl_configs (config_key, config_data, updated_at)
            VALUES (?, ?, ?)
        """, (key, json.dumps(config), datetime.now().isoformat()))

        conn.commit()
        conn.close()

    def load_config(self, key: str) -> Optional[Dict]:
        """加载爬取配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT config_data FROM crawl_configs WHERE config_key = ?
        """, (key,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return json.loads(row[0])
        return None

    def get_stats(self) -> Dict:
        """获取增量爬取统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM resource_tracking WHERE status = 'unchanged'")
        unchanged = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM resource_tracking WHERE status = 'updated'")
        updated = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM resource_tracking WHERE status = 'new'")
        new_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM data_versions")
        total_versions = cursor.fetchone()[0]

        conn.close()

        return {
            "unchanged": unchanged,
            "updated": updated,
            "new": new_count,
            "total_versions": total_versions
        }

    def cleanup_old_records(self, days: int = 30):
        """清理旧记录"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM resource_tracking
            WHERE last_checked_at < datetime('now', '-{} days')
        """.format(days))

        deleted = cursor.rowcount
        conn.commit()
        conn.close()

        logger.info(f"已清理 {deleted} 条增量爬取记录")
        return deleted


class IncrementalCrawlMixin:
    """
    增量爬取混入类
    可以将此混入到爬虫类中以支持增量爬取
    """

    def __init__(self, *args, **kwargs):
        self.incremental = kwargs.pop('incremental', True)
        self.strategy = kwargs.pop('strategy', IncrementalStrategy.ETAG)
        self.incremental_crawler = None

        super().__init__(*args, **kwargs)

        if self.incremental:
            self.incremental_crawler = IncrementalCrawler()

    def should_crawl(self, url: str) -> bool:
        """
        检查URL是否需要爬取

        Args:
            url: 要检查的URL

        Returns:
            是否需要爬取
        """
        if not self.incremental or not self.incremental_crawler:
            return True

        return self.incremental_crawler.check_should_crawl(url, self.strategy)

    def after_crawl(self, url: str, response: requests.Response = None, content: str = None):
        """
        爬取完成后更新状态

        Args:
            url: 爬取的URL
            response: 响应对象
            content: 响应内容（可选）
        """
        if not self.incremental or not self.incremental_crawler:
            return

        etag = None
        last_modified = None
        content_hash = None
        status = "updated"

        if response:
            etag = response.headers.get("ETag")
            last_modified = response.headers.get("Last-Modified")

        if content:
            content_hash = hashlib.md5(content.encode()).hexdigest()
            status = "updated"

        self.incremental_crawler.update_resource_status(
            url, status, etag, last_modified, content_hash
        )

    def check_and_crawl(self, urls: List[str], crawl_func: Callable) -> List[Any]:
        """
        检查并爬取URL列表

        Args:
            urls: URL列表
            crawl_func: 爬取函数，接收URL，返回爬取结果

        Returns:
            爬取结果列表
        """
        results = []

        for url in urls:
            if self.should_crawl(url):
                try:
                    result = crawl_func(url)
                    results.append(result)
                    self.after_crawl(url, content=str(result) if result else None)
                except Exception as e:
                    logger.error(f"爬取失败: {url}, {e}")
                    self.incremental_crawler.update_resource_status(
                        url, "error", error_message=str(e)
                    )
            else:
                logger.info(f"跳过未变更的URL: {url}")

        return results


# 便捷函数
def create_incremental_crawler(db_path: str = "output/incremental.db") -> IncrementalCrawler:
    """创建增量爬取器的便捷函数"""
    return IncrementalCrawler(db_path)


if __name__ == "__main__":
    # 测试
    crawler = IncrementalCrawler()

    # 检查是否需要爬取
    test_url = "https://example.com/test"
    should_crawl = crawler.check_should_crawl(test_url, IncrementalStrategy.TIMESTAMP)
    print(f"需要爬取: {should_crawl}")

    # 更新状态
    crawler.update_resource_status(test_url, "updated", content_hash="abc123")
    print(f"状态已更新")

    # 检查数据变更
    changed = crawler.check_data_changed("product_001", "新内容")
    print(f"数据变更: {changed}")

    changed2 = crawler.check_data_changed("product_001", "新内容")
    print(f"相同内容变更: {changed2}")

    changed3 = crawler.check_data_changed("product_001", "不同内容")
    print(f"不同内容变更: {changed3}")

    # 统计
    stats = crawler.get_stats()
    print(f"统计: {stats}")
