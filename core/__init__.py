"""
核心模块 - 数据存储和管理
"""

from .storage import DataStorage
from .logger import LoggerManager, setup_logging, CrawlMonitor
from .scheduler import ScheduleManager
from .notification import EmailNotifier, WebhookNotifier, NotificationManager
from .report import ReportGenerator
from .proxy_manager import ProxyManager, RequestHelper, create_request_helper
from .deduplication import DeduplicationManager, MemoryDeduplicator, BloomFilterDeduplicator, DatabaseDeduplicator
from .checkpoint import CheckpointManager, ProgressTracker, create_checkpoint_manager
from .incremental import IncrementalCrawler, IncrementalStrategy, IncrementalCrawlMixin, create_incremental_crawler
from .advanced_scheduler import EnhancedScheduler, SimpleScheduler, create_enhanced_scheduler
from .distributed import DistributedCrawler, CrawlerNode, DistributedLock, create_distributed_crawler
from .redis_cache import RedisCache, SessionManager, RateLimiter, DistributedCounter
from .monitoring import MetricsCollector, CrawlerMonitor, AlertManager, MetricType, AlertLevel

__all__ = [
    # 存储和日志
    "DataStorage",
    "LoggerManager",
    "setup_logging",
    "CrawlMonitor",

    # 调度和通知
    "ScheduleManager",
    "EmailNotifier",
    "WebhookNotifier",
    "NotificationManager",

    # 报告和代理
    "ReportGenerator",
    "ProxyManager",
    "RequestHelper",
    "create_request_helper",

    # 新增功能 - 去重、断点、增量
    "DeduplicationManager",
    "MemoryDeduplicator",
    "BloomFilterDeduplicator",
    "DatabaseDeduplicator",

    "CheckpointManager",
    "ProgressTracker",
    "create_checkpoint_manager",

    "IncrementalCrawler",
    "IncrementalStrategy",
    "IncrementalCrawlMixin",
    "create_incremental_crawler",

    "EnhancedScheduler",
    "SimpleScheduler",
    "create_enhanced_scheduler",

    # 分布式和缓存
    "DistributedCrawler",
    "CrawlerNode",
    "DistributedLock",
    "create_distributed_crawler",

    "RedisCache",
    "SessionManager",
    "RateLimiter",
    "DistributedCounter",

    # 监控告警
    "MetricsCollector",
    "CrawlerMonitor",
    "AlertManager",
    "MetricType",
    "AlertLevel",
]
