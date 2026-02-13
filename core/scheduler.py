#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务调度模块
支持定时执行爬虫任务
"""

import sys
import time
import threading
from pathlib import Path
from datetime import datetime, timedelta
from typing import Callable, Dict, List, Optional
import schedule

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logger import LoggerManager, setup_logging


class TaskScheduler:
    """任务调度器 - 管理定时爬虫任务"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.logger = setup_logging(self.config.get("system", {})).get_logger(__name__)
        self.jobs = []
        self._running = False
        self._lock = threading.Lock()
        self.scheduler_thread = None

    @property
    def running(self):
        """向后兼容的running属性"""
        return self._running

    def add_job(
        self, job_func: Callable, time_str: str, job_name: str = ""
    ) -> schedule.Job:
        """
        添加定时任务

        Args:
            job_func: 要执行的函数
            time_str: 执行时间 (如 "15:30")
            job_name: 任务名称
        """
        try:
            job = schedule.every().day.at(time_str).do(job_func)
            job.tags = [job_name]
            with self._lock:
                self.jobs.append(job)
            self.logger.info(f"添加定时任务: {job_name} - 每天 {time_str}")
            return job
        except Exception as e:
            self.logger.error(f"添加任务失败 {job_name}: {e}")
            return None

    def add_crawler_job(self, crawler_type: str, time_str: str, crawler_func: Callable):
        """
        添加爬虫定时任务

        Args:
            crawler_type: 爬虫类型 (financial/ecommerce/social)
            time_str: 执行时间
            crawler_func: 爬虫执行函数
        """

        def job_wrapper():
            self.logger.info(f"开始执行定时任务: {crawler_type}")
            try:
                result = crawler_func()
                self.logger.info(f"定时任务完成: {crawler_type}, 结果: {result}")
            except Exception as e:
                self.logger.error(f"定时任务失败: {crawler_type}, 错误: {e}")

        self.add_job(job_wrapper, time_str, crawler_type)

    def start(self):
        """启动调度器"""
        with self._lock:
            if not self._running:
                self._running = True
                self.scheduler_thread = threading.Thread(target=self._run_scheduler)
                self.scheduler_thread.daemon = True
                self.scheduler_thread.start()
                self.logger.info("任务调度器已启动")

    def stop(self):
        """停止调度器"""
        with self._lock:
            self._running = False
        schedule.clear()
        with self._lock:
            self.jobs.clear()
        self.logger.info("任务调度器已停止")

    def _run_scheduler(self):
        """调度器主循环"""
        while True:
            with self._lock:
                should_run = self._running
            if not should_run:
                break
            try:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
            except Exception as e:
                self.logger.error(f"调度器错误: {e}")
                time.sleep(60)

    def get_next_run_time(self, job_name: str) -> Optional[datetime]:
        """获取任务的下次执行时间"""
        for job in self.jobs:
            if job_name in job.tags:
                next_run = job.next_run
                if next_run:
                    return next_run
        return None

    def list_jobs(self) -> List[Dict]:
        """列出所有任务"""
        job_list = []
        for job in self.jobs:
            job_info = {
                "name": job.tags[0] if job.tags else "Unknown",
                "next_run": job.next_run,
                "last_run": job.last_run,
            }
            job_list.append(job_info)
        return job_list


class ScheduleManager:
    """调度管理器 - 协调多个爬虫的定时任务"""

    def __init__(self, config: Dict, crawler_manager):
        self.config = config
        self.crawler_manager = crawler_manager
        self.scheduler = TaskScheduler(config)
        self.logger = setup_logging(config.get("system", {})).get_logger(__name__)

    def setup_scheduled_tasks(self):
        """根据配置设置定时任务"""
        schedule_config = self.config.get("schedule", {})
        db_config = self.config.get("database", {})

        # 数据库自动备份
        if db_config.get("backup_enabled", False):
            backup_interval = db_config.get("backup_interval", 7)  # 默认7天
            self._setup_backup_task(backup_interval)

        if not schedule_config.get("enabled", False):
            self.logger.info("定时任务已禁用")
            return

        # 金融爬虫定时任务
        if self.config.get("financial", {}).get("enabled", False):
            financial_time = schedule_config.get("financial_time", "15:30")
            self.scheduler.add_crawler_job(
                "financial", financial_time, self.crawler_manager.run_financial
            )

        # 电商爬虫定时任务
        if self.config.get("ecommerce", {}).get("enabled", False):
            ecommerce_time = schedule_config.get("ecommerce_time", "09:00")
            self.scheduler.add_crawler_job(
                "ecommerce", ecommerce_time, self.crawler_manager.run_ecommerce
            )

        # 社交媒体爬虫定时任务
        if self.config.get("social", {}).get("enabled", False):
            social_time = schedule_config.get("social_time", "12:00")
            self.scheduler.add_crawler_job(
                "social", social_time, self.crawler_manager.run_social
            )

        # 添加日报任务
        if schedule_config.get("daily_report", False):
            report_time = schedule_config.get("report_time", "18:00")
            self.scheduler.add_job(
                self._generate_daily_report, report_time, "daily_report"
            )

        self.logger.info("定时任务设置完成")

    def _setup_backup_task(self, backup_interval: int):
        """设置数据库自动备份任务"""

        def backup_job():
            try:
                backup_path = self.crawler_manager.storage.backup_database()
                self.logger.info(f"数据库自动备份完成: {backup_path}")
            except Exception as e:
                self.logger.error(f"数据库备份失败: {e}")

        # 设置定时任务
        if backup_interval == 1:
            # 每天备份
            schedule.every().day.at("02:00").do(backup_job)
            self.logger.info("已设置每天数据库备份")
        elif backup_interval == 7:
            # 每周备份（周日）
            schedule.every().sunday.at("02:00").do(backup_job)
            self.logger.info("已设置每周数据库备份")
        else:
            # 自定义间隔（每N天）
            schedule.every(backup_interval).days.at("02:00").do(backup_job)
            self.logger.info(f"已设置每 {backup_interval} 天数据库备份")

    def _generate_daily_report(self):
        """生成日报"""
        from core.report import ReportGenerator

        try:
            reporter = ReportGenerator(self.crawler_manager.storage)
            report_file = reporter.generate_daily_report()
            self.logger.info(f"日报已生成: {report_file}")

            # 发送邮件汇报
            if self.config.get("schedule", {}).get("email_report", False):
                self._send_email_report(report_file)

        except Exception as e:
            self.logger.error(f"生成日报失败: {e}")

    def _send_email_report(self, report_file: str):
        """发送邮件汇报"""
        from core.notification import EmailNotifier

        try:
            email_config = self.config.get("notification", {}).get("email", {})
            notifier = EmailNotifier(email_config)

            subject = f"爬虫日报 - {datetime.now().strftime('%Y-%m-%d')}"
            content = f"请查看附件中的日报。\n\n生成时间: {datetime.now()}"

            notifier.send_email_with_attachment(
                subject=subject, content=content, attachment_path=report_file
            )
            self.logger.info("邮件汇报已发送")
        except Exception as e:
            self.logger.error(f"发送邮件失败: {e}")

    def start(self):
        """启动定时调度"""
        self.setup_scheduled_tasks()
        self.scheduler.start()

        # 打印任务列表
        jobs = self.scheduler.list_jobs()
        if jobs:
            print("\n" + "=" * 60)
            print("已配置的定时任务:")
            print("=" * 60)
            for job in jobs:
                next_run = (
                    job["next_run"].strftime("%Y-%m-%d %H:%M:%S")
                    if job["next_run"]
                    else "Unknown"
                )
                print(f"  - {job['name']}: 下次运行 {next_run}")
            print("=" * 60 + "\n")

    def stop(self):
        """停止定时调度"""
        self.scheduler.stop()

    def run_now(self, crawler_type: str):
        """立即运行指定爬虫"""
        if crawler_type == "financial":
            return self.crawler_manager.run_financial()
        elif crawler_type == "ecommerce":
            return self.crawler_manager.run_ecommerce()
        elif crawler_type == "social":
            return self.crawler_manager.run_social()
        elif crawler_type == "all":
            return self.crawler_manager.run_all()
        else:
            self.logger.error(f"未知的爬虫类型: {crawler_type}")
            return False


if __name__ == "__main__":
    # 测试代码
    import time

    def test_job():
        print(f"Test job executed at {datetime.now()}")

    scheduler = TaskScheduler()
    scheduler.add_job(test_job, "15:30", "test")
    scheduler.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        scheduler.stop()
        print("Scheduler stopped")
