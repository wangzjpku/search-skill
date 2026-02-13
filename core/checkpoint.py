#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
断点续爬模块
保存爬取进度，支持爬虫中断后从断点恢复
"""

import json
import sqlite3
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class CheckpointManager:
    """
    断点续爬管理器
    保存和恢复爬取进度
    """

    def __init__(self, db_path: str = "output/checkpoint.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 爬取任务表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crawl_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT UNIQUE NOT NULL,
                task_name TEXT,
                crawler_type TEXT,
                status TEXT DEFAULT 'running',  -- running, completed, paused, failed
                total_items INTEGER DEFAULT 0,
                completed_items INTEGER DEFAULT 0,
                failed_items INTEGER DEFAULT 0,
                progress REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT
            )
        """)

        # 任务状态检查点表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_checkpoints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                checkpoint_key TEXT NOT NULL,
                checkpoint_data TEXT,  -- JSON存储
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (task_id) REFERENCES crawl_tasks(task_id)
            )
        """)

        # 待爬取队列表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crawl_queue (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                item_type TEXT,  -- url, keyword, page
                item_value TEXT NOT NULL,
                item_data TEXT,  -- 额外数据
                priority INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',  -- pending, processing, completed, failed
                retry_count INTEGER DEFAULT 0,
                max_retries INTEGER DEFAULT 3,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                error_message TEXT,
                FOREIGN KEY (task_id) REFERENCES crawl_tasks(task_id)
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_task_queue ON crawl_queue(task_id, status)
        """)

        conn.commit()
        conn.close()

    def create_task(self, task_id: str, task_name: str = None, crawler_type: str = None) -> bool:
        """
        创建新的爬取任务

        Args:
            task_id: 任务唯一ID
            task_name: 任务名称
            crawler_type: 爬虫类型

        Returns:
            是否创建成功
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO crawl_tasks (task_id, task_name, crawler_type, started_at)
                VALUES (?, ?, ?, ?)
            """, (task_id, task_name, crawler_type, datetime.now()))
            conn.commit()
            logger.info(f"创建爬取任务: {task_id}")
            return True
        except sqlite3.IntegrityError:
            logger.warning(f"任务已存在: {task_id}")
            return False
        finally:
            conn.close()

    def update_task_progress(self, task_id: str, completed: int = None, failed: int = None,
                           total: int = None, progress: float = None):
        """更新任务进度"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        updates = []
        params = []

        if completed is not None:
            updates.append("completed_items = ?")
            params.append(completed)
        if failed is not None:
            updates.append("failed_items = ?")
            params.append(failed)
        if total is not None:
            updates.append("total_items = ?")
            params.append(total)
        if progress is not None:
            updates.append("progress = ?")
            params.append(progress)

        if updates:
            updates.append("updated_at = ?")
            params.append(datetime.now())
            params.append(task_id)

            cursor.execute(
                f"UPDATE crawl_tasks SET {', '.join(updates)} WHERE task_id = ?",
                params
            )
            conn.commit()

        conn.close()

    def complete_task(self, task_id: str, status: str = "completed", error_message: str = None):
        """完成任务"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE crawl_tasks
            SET status = ?, completed_at = ?, error_message = ?, updated_at = ?
            WHERE task_id = ?
        """, (status, datetime.now(), error_message, datetime.now(), task_id))

        conn.commit()
        conn.close()
        logger.info(f"任务完成: {task_id}, 状态: {status}")

    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT task_id, task_name, crawler_type, status, total_items, completed_items,
                   failed_items, progress, created_at, started_at, completed_at, error_message
            FROM crawl_tasks WHERE task_id = ?
        """, (task_id,))

        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "task_id": row[0],
                "task_name": row[1],
                "crawler_type": row[2],
                "status": row[3],
                "total_items": row[4],
                "completed_items": row[5],
                "failed_items": row[6],
                "progress": row[7],
                "created_at": row[8],
                "started_at": row[9],
                "completed_at": row[10],
                "error_message": row[11]
            }
        return None

    def get_all_tasks(self) -> List[Dict]:
        """获取所有任务"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT task_id, task_name, crawler_type, status, total_items, completed_items,
                   failed_items, progress, created_at, updated_at
            FROM crawl_tasks ORDER BY created_at DESC
        """)

        rows = cursor.fetchall()
        conn.close()

        tasks = []
        for row in rows:
            tasks.append({
                "task_id": row[0],
                "task_name": row[1],
                "crawler_type": row[2],
                "status": row[3],
                "total_items": row[4],
                "completed_items": row[5],
                "failed_items": row[6],
                "progress": row[7],
                "created_at": row[8],
                "updated_at": row[9]
            })

        return tasks

    def add_to_queue(self, task_id: str, item_type: str, item_value: str,
                    item_data: Dict = None, priority: int = 0, max_retries: int = 3):
        """添加待爬取项到队列"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        item_json = json.dumps(item_data) if item_data else None

        cursor.execute("""
            INSERT INTO crawl_queue (task_id, item_type, item_value, item_data, priority, max_retries)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (task_id, item_type, item_value, item_json, priority, max_retries))

        conn.commit()
        conn.close()

    def get_next_item(self, task_id: str) -> Optional[Dict]:
        """获取下一个待处理项"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 获取最高优先级的pending项
        cursor.execute("""
            SELECT id, task_id, item_type, item_value, item_data, retry_count, max_retries
            FROM crawl_queue
            WHERE task_id = ? AND status = 'pending'
            ORDER BY priority DESC, created_at ASC
            LIMIT 1
        """, (task_id,))

        row = cursor.fetchone()

        if row:
            item_id = row[0]

            # 更新为处理中
            cursor.execute("""
                UPDATE crawl_queue SET status = 'processing', started_at = ?
                WHERE id = ?
            """, (datetime.now(), item_id))

            conn.commit()

            item = {
                "id": row[0],
                "task_id": row[1],
                "item_type": row[2],
                "item_value": row[3],
                "item_data": json.loads(row[4]) if row[4] else None,
                "retry_count": row[5],
                "max_retries": row[6]
            }

            conn.close()
            return item

        conn.close()
        return None

    def mark_item_completed(self, item_id: int):
        """标记项为已完成"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE crawl_queue
            SET status = 'completed', completed_at = ?
            WHERE id = ?
        """, (datetime.now(), item_id))

        conn.commit()
        conn.close()

    def mark_item_failed(self, item_id: int, error_message: str = None):
        """标记项为失败"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 获取当前重试次数
        cursor.execute("SELECT retry_count, max_retries FROM crawl_queue WHERE id = ?", (item_id,))
        row = cursor.fetchone()

        if row:
            retry_count, max_retries = row

            if retry_count < max_retries:
                # 可以重试
                cursor.execute("""
                    UPDATE crawl_queue
                    SET status = 'pending', retry_count = ?, error_message = ?
                    WHERE id = ?
                """, (retry_count + 1, error_message, item_id))
                logger.info(f"项 {item_id} 重试 ({retry_count + 1}/{max_retries})")
            else:
                # 超过最大重试次数
                cursor.execute("""
                    UPDATE crawl_queue
                    SET status = 'failed', error_message = ?
                    WHERE id = ?
                """, (error_message, item_id))
                logger.warning(f"项 {item_id} 失败，已达最大重试次数")

        conn.commit()
        conn.close()

    def get_queue_stats(self, task_id: str) -> Dict:
        """获取队列统计"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM crawl_queue
            WHERE task_id = ?
            GROUP BY status
        """, (task_id,))

        rows = cursor.fetchall()
        conn.close()

        stats = {"pending": 0, "processing": 0, "completed": 0, "failed": 0}
        for status, count in rows:
            stats[status] = count

        return stats

    def save_checkpoint(self, task_id: str, key: str, data: Any):
        """保存检查点"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        data_json = json.dumps(data) if not isinstance(data, str) else data

        cursor.execute("""
            INSERT OR REPLACE INTO task_checkpoints (task_id, checkpoint_key, checkpoint_data, created_at)
            VALUES (?, ?, ?, ?)
        """, (task_id, key, data_json, datetime.now()))

        conn.commit()
        conn.close()

    def load_checkpoint(self, task_id: str, key: str) -> Optional[Any]:
        """加载检查点"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT checkpoint_data FROM task_checkpoints
            WHERE task_id = ? AND checkpoint_key = ?
            ORDER BY created_at DESC
            LIMIT 1
        """, (task_id, key))

        row = cursor.fetchone()
        conn.close()

        if row:
            try:
                return json.loads(row[0])
            except json.JSONDecodeError:
                return row[0]
        return None

    def delete_checkpoint(self, task_id: str, key: str = None):
        """删除检查点"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if key:
            cursor.execute("""
                DELETE FROM task_checkpoints WHERE task_id = ? AND checkpoint_key = ?
            """, (task_id, key))
        else:
            cursor.execute("""
                DELETE FROM task_checkpoints WHERE task_id = ?
            """, (task_id,))

        conn.commit()
        conn.close()

    def clear_completed_tasks(self, days: int = 7):
        """清理已完成的任务"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM crawl_queue
            WHERE task_id IN (
                SELECT task_id FROM crawl_tasks
                WHERE status IN ('completed', 'failed')
                AND completed_at < datetime('now', '-{} days')
            )
        """.format(days))

        cursor.execute("""
            DELETE FROM task_checkpoints
            WHERE task_id IN (
                SELECT task_id FROM crawl_tasks
                WHERE status IN ('completed', 'failed')
                AND completed_at < datetime('now', '-{} days')
            )
        """.format(days))

        cursor.execute("""
            DELETE FROM crawl_tasks
            WHERE status IN ('completed', 'failed')
            AND completed_at < datetime('now', '-{} days')
        """.format(days))

        conn.commit()
        conn.close()
        logger.info(f"已清理 {days} 天前的已完成任务")


class ProgressTracker:
    """
    进度跟踪器
    实时跟踪爬取进度
    """

    def __init__(self, task_id: str, checkpoint_manager: CheckpointManager = None):
        self.task_id = task_id
        self.checkpoint = checkpoint_manager or CheckpointManager()
        self.start_time = datetime.now()
        self.total = 0
        self.completed = 0
        self.failed = 0

    def set_total(self, total: int):
        """设置总数"""
        self.total = total
        self._update_progress()

    def increment_completed(self, count: int = 1):
        """增加完成数"""
        self.completed += count
        self._update_progress()

    def increment_failed(self, count: int = 1):
        """增加失败数"""
        self.failed += count
        self._update_progress()

    def _update_progress(self):
        """更新进度"""
        if self.total > 0:
            progress = (self.completed + self.failed) / self.total * 100
        else:
            progress = 0

        self.checkpoint.update_task_progress(
            self.task_id,
            completed=self.completed,
            failed=self.failed,
            total=self.total,
            progress=progress
        )

    def get_progress(self) -> Dict:
        """获取当前进度"""
        elapsed = (datetime.now() - self.start_time).total_seconds()
        speed = self.completed / elapsed if elapsed > 0 else 0
        remaining = (self.total - self.completed - self.failed) / speed if speed > 0 else 0

        return {
            "task_id": self.task_id,
            "total": self.total,
            "completed": self.completed,
            "failed": self.failed,
            "progress": (self.completed + self.failed) / self.total * 100 if self.total > 0 else 0,
            "elapsed_seconds": elapsed,
            "speed": speed,
            "remaining_seconds": remaining
        }


# 便捷函数
def create_checkpoint_manager(db_path: str = "output/checkpoint.db") -> CheckpointManager:
    """创建检查点管理器的便捷函数"""
    return CheckpointManager(db_path)


if __name__ == "__main__":
    # 测试
    checkpoint = CheckpointManager()

    # 创建任务
    task_id = "test_crawl_001"
    checkpoint.create_task(task_id, "测试爬虫", "financial")

    # 添加队列项
    for i in range(10):
        checkpoint.add_to_queue(task_id, "url", f"https://example.com/page{i}",
                               {"page": i}, priority=10-i)

    # 获取下一个
    item = checkpoint.get_next_item(task_id)
    print(f"获取项: {item}")

    # 标记完成
    if item:
        checkpoint.mark_item_completed(item["id"])

    # 进度
    checkpoint.update_task_progress(task_id, completed=1, total=10, progress=10.0)

    # 状态
    status = checkpoint.get_task_status(task_id)
    print(f"任务状态: {status}")

    # 队列统计
    stats = checkpoint.get_queue_stats(task_id)
    print(f"队列统计: {stats}")
