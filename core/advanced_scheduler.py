#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
增强的任务调度模块
使用APScheduler实现更强大的定时任务管理
支持：固定间隔、cron表达式、一次性任务、任务依赖、任务链
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
from enum import Enum
import logging

logger = logging.getLogger(__name__)

# 尝试导入APScheduler
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.interval import IntervalTrigger
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.date import DateTrigger
    from apscheduler.jobstores.memory import MemoryJobStore
    from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
    from apscheduler.executors.pool import ThreadPoolExecutor, ProcessPoolExecutor
    from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    logger.warning("APScheduler未安装，增强调度功能不可用")


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"       # 待执行
    RUNNING = "running"      # 执行中
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"        # 失败
    CANCELLED = "cancelled" # 已取消


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 0
    NORMAL = 5
    HIGH = 10
    CRITICAL = 20


class EnhancedScheduler:
    """
    增强的任务调度器
    基于APScheduler实现，支持多种调度策略
    """

    def __init__(self, db_path: str = "output/scheduler.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.scheduler = None
        self.job_callbacks = {}

        if APSCHEDULER_AVAILABLE:
            self._init_scheduler()
        else:
            logger.warning("APScheduler不可用，使用基础调度")

        self._init_database()

    def _init_scheduler(self):
        """初始化APScheduler"""
        jobstores = {
            'default': SQLAlchemyJobStore(url=f'sqlite:///{self.db_path}')
        }

        executors = {
            'default': ThreadPoolExecutor(10),
            'processpool': ProcessPoolExecutor(5)
        }

        job_defaults = {
            'coalesce': False,  # 不合并错过的执行
            'max_instances': 3,   # 最多3个实例
            'misfire_grace_time': 300  # 5分钟内可以补救
        }

        self.scheduler = BackgroundScheduler(
            jobstores=jobstores,
            executors=executors,
            job_defaults=job_defaults,
            timezone='Asia/Shanghai'
        )

        # 添加事件监听器
        self.scheduler.add_listener(self._job_executed, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    def _init_database(self):
        """初始化数据库表"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 任务定义表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scheduled_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT UNIQUE NOT NULL,
                task_name TEXT,
                task_type TEXT,  -- interval, cron, once
                task_config TEXT,  -- JSON存储任务配置
                priority INTEGER DEFAULT 5,
                enabled INTEGER DEFAULT 1,
                max_instances INTEGER DEFAULT 3,
                next_run_at TIMESTAMP,
                last_run_at TIMESTAMP,
                last_status TEXT,
                last_result TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 任务执行历史表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                status TEXT,
                started_at TIMESTAMP,
                completed_at TIMESTAMP,
                duration REAL,
                result TEXT,
                error_message TEXT
            )
        """)

        # 任务依赖表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_dependencies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_id TEXT NOT NULL,
                depends_on TEXT NOT NULL,
                dependency_type TEXT DEFAULT 'wait'  -- wait, run_after
            )
        """)

        conn.commit()
        conn.close()

    def _job_executed(self, event):
        """任务执行回调"""
        job = event.job
        task_id = job.id if job else "unknown"

        # 记录执行历史
        if event.exception:
            logger.error(f"任务执行失败: {task_id}, 错误: {event.exception}")
            self._record_execution(task_id, "failed", str(event.exception))
        else:
            logger.info(f"任务执行成功: {task_id}")
            self._record_execution(task_id, "completed", str(event.retval)[:500] if event.retval else None)

    def _record_execution(self, task_id: str, status: str, error: str = None, result: str = None):
        """记录任务执行历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 获取开始时间
        cursor.execute("""
            SELECT started_at FROM task_executions
            WHERE task_id = ? AND started_at IS NOT NULL AND completed_at IS NULL
            ORDER BY started_at DESC LIMIT 1
        """, (task_id,))

        row = cursor.fetchone()
        started_at = row[0] if row else datetime.now().isoformat()

        duration = (datetime.now() - datetime.fromisoformat(started_at)).total_seconds() if started_at else 0

        cursor.execute("""
            UPDATE task_executions
            SET status = ?, completed_at = ?, duration = ?, error_message = ?, result = ?
            WHERE task_id = ? AND completed_at IS NULL
        """, (status, datetime.now().isoformat(), duration, error, result, task_id))

        conn.commit()
        conn.close()

    def add_interval_task(self, task_id: str, func: Callable, interval_seconds: int,
                         task_name: str = None, **kwargs) -> bool:
        """
        添加间隔任务

        Args:
            task_id: 任务ID
            func: 执行函数
            interval_seconds: 间隔秒数
            task_name: 任务名称
            **kwargs: 其他参数

        Returns:
            是否成功
        """
        if not APSCHEDULER_AVAILABLE:
            logger.error("APScheduler不可用")
            return False

        try:
            # 保存任务配置
            self._save_task_config(task_id, task_name, "interval", {
                "interval_seconds": interval_seconds,
                "func": func.__name__,
                "kwargs": kwargs
            })

            # 添加任务
            self.scheduler.add_job(
                func,
                trigger=IntervalTrigger(seconds=interval_seconds),
                id=task_id,
                name=task_name or task_id,
                replace_existing=True,
                **kwargs
            )

            logger.info(f"添加间隔任务: {task_id}, 间隔 {interval_seconds}秒")
            return True

        except Exception as e:
            logger.error(f"添加间隔任务失败: {e}")
            return False

    def add_cron_task(self, task_id: str, func: Callable, cron: str,
                     task_name: str = None, **kwargs) -> bool:
        """
        添加Cron任务

        Args:
            task_id: 任务ID
            func: 执行函数
            cron: Cron表达式 (如 "0 9 * * *" 表示每天9点)
            task_name: 任务名称
            **kwargs: 其他参数

        Returns:
            是否成功
        """
        if not APSCHEDULER_AVAILABLE:
            logger.error("APScheduler不可用")
            return False

        try:
            # 解析cron表达式
            parts = cron.split()
            if len(parts) != 5:
                raise ValueError("Cron表达式需要5个字段: 分 时 日 月 周")

            # 保存任务配置
            self._save_task_config(task_id, task_name, "cron", {
                "cron": cron,
                "func": func.__name__,
                "kwargs": kwargs
            })

            # 添加任务
            self.scheduler.add_job(
                func,
                trigger=CronTrigger.from_crontab(cron),
                id=task_id,
                name=task_name or task_id,
                replace_existing=True,
                **kwargs
            )

            logger.info(f"添加Cron任务: {task_id}, 表达式 {cron}")
            return True

        except Exception as e:
            logger.error(f"添加Cron任务失败: {e}")
            return False

    def add_once_task(self, task_id: str, func: Callable, run_date: datetime,
                    task_name: str = None, **kwargs) -> bool:
        """
        添加一次性任务

        Args:
            task_id: 任务ID
            func: 执行函数
            run_date: 执行时间
            task_name: 任务名称
            **kwargs: 其他参数

        Returns:
            是否成功
        """
        if not APSCHEDULER_AVAILABLE:
            logger.error("APScheduler不可用")
            return False

        try:
            # 保存任务配置
            self._save_task_config(task_id, task_name, "once", {
                "run_date": run_date.isoformat(),
                "func": func.__name__,
                "kwargs": kwargs
            })

            # 添加任务
            self.scheduler.add_job(
                func,
                trigger=DateTrigger(run_date=run_date),
                id=task_id,
                name=task_name or task_id,
                replace_existing=True,
                **kwargs
            )

            logger.info(f"添加一次性任务: {task_id}, 执行时间 {run_date}")
            return True

        except Exception as e:
            logger.error(f"添加一次性任务失败: {e}")
            return False

    def add_daily_task(self, task_id: str, func: Callable, hour: int, minute: int = 0,
                     task_name: str = None, **kwargs) -> bool:
        """添加每日任务（简化的Cron）"""
        cron = f"{minute} {hour} * * *"
        return self.add_cron_task(task_id, func, cron, task_name, **kwargs)

    def add_weekly_task(self, task_id: str, func: Callable, day_of_week: int, hour: int,
                      minute: int = 0, task_name: str = None, **kwargs) -> bool:
        """添加每周任务"""
        cron = f"{minute} {hour} * * {day_of_week}"
        return self.add_cron_task(task_id, func, cron, task_name, **kwargs)

    def remove_task(self, task_id: str) -> bool:
        """移除任务"""
        if not APSCHEDULER_AVAILABLE:
            return False

        try:
            self.scheduler.remove_job(task_id)
            logger.info(f"移除任务: {task_id}")
            return True
        except Exception as e:
            logger.error(f"移除任务失败: {e}")
            return False

    def pause_task(self, task_id: str) -> bool:
        """暂停任务"""
        if not APSCHEDULER_AVAILABLE:
            return False

        try:
            self.scheduler.pause_job(task_id)
            logger.info(f"暂停任务: {task_id}")
            return True
        except Exception as e:
            logger.error(f"暂停任务失败: {e}")
            return False

    def resume_task(self, task_id: str) -> bool:
        """恢复任务"""
        if not APSCHEDULER_AVAILABLE:
            return False

        try:
            self.scheduler.resume_job(task_id)
            logger.info(f"恢复任务: {task_id}")
            return True
        except Exception as e:
            logger.error(f"恢复任务失败: {e}")
            return False

    def run_task_now(self, task_id: str) -> bool:
        """立即执行任务"""
        if not APSCHEDULER_AVAILABLE:
            return False

        try:
            job = self.scheduler.get_job(task_id)
            if job:
                job.modify(next_run_time=datetime.now())
                logger.info(f"触发立即执行: {task_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"触发任务失败: {e}")
            return False

    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        if not APSCHEDULER_AVAILABLE:
            return None

        try:
            job = self.scheduler.get_job(task_id)
            if job:
                return {
                    "task_id": job.id,
                    "name": job.name,
                    "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                }
        except Exception as e:
            logger.error(f"获取任务状态失败: {e}")

        return None

    def get_all_tasks(self) -> List[Dict]:
        """获取所有任务"""
        if not APSCHEDULER_AVAILABLE:
            return []

        tasks = []
        for job in self.scheduler.get_jobs():
            tasks.append({
                "task_id": job.id,
                "name": job.name,
                "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                "trigger": str(job.trigger)
            })

        return tasks

    def get_next_runs(self) -> List[Dict]:
        """获取即将执行的任务"""
        if not APSCHEDULER_AVAILABLE:
            return []

        upcoming = []
        for job in self.scheduler.get_jobs():
            if job.next_run_time:
                upcoming.append({
                    "task_id": job.id,
                    "name": job.name,
                    "next_run": job.next_run_time.isoformat()
                })

        return sorted(upcoming, key=lambda x: x["next_run"])

    def get_execution_history(self, task_id: str = None, limit: int = 50) -> List[Dict]:
        """获取任务执行历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if task_id:
            cursor.execute("""
                SELECT task_id, status, started_at, completed_at, duration, error_message
                FROM task_executions
                WHERE task_id = ?
                ORDER BY started_at DESC
                LIMIT ?
            """, (task_id, limit))
        else:
            cursor.execute("""
                SELECT task_id, status, started_at, completed_at, duration, error_message
                FROM task_executions
                ORDER BY started_at DESC
                LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        conn.close()

        history = []
        for row in rows:
            history.append({
                "task_id": row[0],
                "status": row[1],
                "started_at": row[2],
                "completed_at": row[3],
                "duration": row[4],
                "error": row[5]
            })

        return history

    def start(self):
        """启动调度器"""
        if self.scheduler and not self.scheduler.running:
            self.scheduler.start()
            logger.info("调度器已启动")

    def stop(self):
        """停止调度器"""
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("调度器已停止")

    def _save_task_config(self, task_id: str, task_name: str, task_type: str, config: Dict):
        """保存任务配置"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT OR REPLACE INTO scheduled_tasks
            (task_id, task_name, task_type, task_config, next_run_at)
            VALUES (?, ?, ?, ?, ?)
        """, (task_id, task_name, task_type, json.dumps(config), datetime.now().isoformat()))

        conn.commit()
        conn.close()


class SimpleScheduler:
    """
    简单调度器（APScheduler不可用时的备选方案）
    使用基础Python实现
    """

    def __init__(self):
        self.tasks = {}
        self.running = False

    def add_task(self, task_id: str, func: Callable, interval_seconds: int):
        """添加任务"""
        self.tasks[task_id] = {
            "func": func,
            "interval": interval_seconds,
            "last_run": None
        }

    def remove_task(self, task_id: str):
        """移除任务"""
        if task_id in self.tasks:
            del self.tasks[task_id]

    def start(self):
        """启动（空实现）"""
        self.running = True

    def stop(self):
        """停止（空实现）"""
        self.running = False


# 便捷函数
def create_enhanced_scheduler(db_path: str = "output/scheduler.db") -> EnhancedScheduler:
    """创建增强调度器的便捷函数"""
    return EnhancedScheduler(db_path)


if __name__ == "__main__":
    # 测试
    if APSCHEDULER_AVAILABLE:
        scheduler = EnhancedScheduler()

        # 定义测试任务
        def test_task():
            print(f"任务执行: {datetime.now()}")

        # 添加每日任务
        scheduler.add_daily_task("daily_crawl", test_task, hour=9, minute=0)

        # 添加间隔任务
        scheduler.add_interval_task("interval_check", test_task, interval_seconds=60)

        # 获取即将执行的任务
        print("即将执行的任务:")
        for task in scheduler.get_next_runs():
            print(f"  {task}")

        # 启动
        scheduler.start()

        # 等待一段时间后停止
        import time
        time.sleep(5)
        scheduler.stop()
    else:
        print("APScheduler未安装")
