"""
日志系统模块
提供统一的日志记录和管理功能
"""

import os
import sys
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime


class LoggerManager:
    """日志管理器"""

    # 类级别标志：记录根日志器是否已经配置过
    # 用于避免在同一个进程内重复配置日志处理器
    _root_logger_initialized = False

    def __init__(
        self,
        log_file=None,
        log_level="INFO",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
    ):
        """
        初始化日志管理器

        Args:
            log_file: 日志文件路径
            log_level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            max_bytes: 单个日志文件最大大小
            backup_count: 保留的备份文件数量
        """
        self.log_file = log_file
        self.log_level = getattr(logging, log_level.upper(), logging.INFO)
        self.max_bytes = max_bytes
        self.backup_count = backup_count

        # 创建日志目录
        if log_file:
            log_dir = Path(log_file).parent
            log_dir.mkdir(parents=True, exist_ok=True)

        # 配置根日志器
        self.setup_root_logger()

    def setup_root_logger(self):
        """配置根日志器"""
        # 如果已经配置过，跳过（避免重复添加处理器）
        if LoggerManager._root_logger_initialized:
            return

        # 获取根日志器
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)

        # 清除现有处理器（首次配置时）
        root_logger.handlers = []

        # 标记为已配置
        LoggerManager._root_logger_initialized = True

        # 创建格式化器
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # 控制台处理器
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(self.log_level)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

        # 文件处理器
        if self.log_file:
            file_handler = logging.handlers.RotatingFileHandler(
                self.log_file,
                maxBytes=self.max_bytes,
                backupCount=self.backup_count,
                encoding="utf-8",
            )
            file_handler.setLevel(self.log_level)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)

    def get_logger(self, name):
        """获取指定名称的日志器"""
        return logging.getLogger(name)

    @classmethod
    def reset(cls):
        """重置日志管理器状态（主要用于测试）"""
        cls._root_logger_initialized = False


class CrawlMonitor:
    """爬虫监控器 - 记录爬取统计和异常"""

    def __init__(self, storage):
        self.storage = storage
        self.stats = {
            "start_time": None,
            "end_time": None,
            "total_records": 0,
            "success_count": 0,
            "error_count": 0,
            "platforms": {},
        }

    def start(self, crawler_type):
        """开始监控"""
        self.stats["start_time"] = datetime.now()
        self.stats["crawler_type"] = crawler_type
        self.logger = logging.getLogger(f"monitor.{crawler_type}")
        self.logger.info(f"开始爬取: {crawler_type}")

    def record_success(self, platform, count):
        """记录成功"""
        self.stats["success_count"] += 1
        self.stats["total_records"] += count
        if platform not in self.stats["platforms"]:
            self.stats["platforms"][platform] = {"success": 0, "error": 0, "records": 0}
        self.stats["platforms"][platform]["success"] += 1
        self.stats["platforms"][platform]["records"] += count

    def record_error(self, platform, error_msg):
        """记录错误"""
        self.stats["error_count"] += 1
        if platform not in self.stats["platforms"]:
            self.stats["platforms"][platform] = {"success": 0, "error": 0, "records": 0}
        self.stats["platforms"][platform]["error"] += 1
        self.logger.error(f"[{platform}] {error_msg}")

    def finish(self, status="completed"):
        """结束监控"""
        self.stats["end_time"] = datetime.now()
        duration = (self.stats["end_time"] - self.stats["start_time"]).total_seconds()

        self.logger.info(f"爬取完成: {status}")
        self.logger.info(f"总耗时: {duration:.2f}秒")
        self.logger.info(f"总记录数: {self.stats['total_records']}")
        self.logger.info(
            f"成功: {self.stats['success_count']}, 失败: {self.stats['error_count']}"
        )

        # 保存到数据库
        self.storage.log_crawl(
            crawler_type=self.stats["crawler_type"],
            status=status,
            records_count=self.stats["total_records"],
            message=f"成功:{self.stats['success_count']}, 失败:{self.stats['error_count']}, 耗时:{duration:.1f}s",
            start_time=self.stats["start_time"],
        )

        return self.stats


def setup_logging(config=None):
    """
    快速设置日志系统

    Args:
        config: 配置字典，包含log_level, log_file等

    Returns:
        LoggerManager实例
    """
    if config is None:
        config = {}

    log_file = config.get("log_file", "output/logs/crawler.log")
    log_level = config.get("log_level", "INFO")

    return LoggerManager(log_file=log_file, log_level=log_level)


# 全局日志管理器实例
_global_logger_manager = None


def get_logger_manager():
    """获取全局日志管理器"""
    global _global_logger_manager
    if _global_logger_manager is None:
        _global_logger_manager = setup_logging()
    return _global_logger_manager
