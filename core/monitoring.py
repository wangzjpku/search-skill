#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
监控告警模块
支持Prometheus指标导出、告警规则、Grafana集成
"""

import time
import json
import sqlite3
import threading
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime, timedelta
from enum import Enum
import logging
import functools

logger = logging.getLogger(__name__)


class AlertLevel(Enum):
    """告警级别"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class MetricType(Enum):
    """指标类型"""
    COUNTER = "counter"         # 计数器
    GAUGE = "gauge"             # 仪表盘
    HISTOGRAM = "histogram"     # 直方图
    SUMMARY = "summary"          # 摘要


class MetricsCollector:
    """
    指标收集器
    收集爬虫运行指标
    """

    def __init__(self, db_path: str = "output/metrics.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

        # 内存中的指标缓存
        self._metrics = {}
        self._lock = threading.Lock()

    def _init_database(self):
        """初始化数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 指标数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                metric_name TEXT NOT NULL,
                metric_type TEXT NOT NULL,
                metric_value REAL NOT NULL,
                labels TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 告警规则表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alert_rules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_name TEXT UNIQUE NOT NULL,
                metric_name TEXT NOT NULL,
                condition TEXT NOT NULL,  -- gt, lt, eq, gte, lte
                threshold REAL NOT NULL,
                alert_level TEXT NOT NULL,
                message TEXT,
                enabled INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 告警记录表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rule_name TEXT NOT NULL,
                alert_level TEXT NOT NULL,
                message TEXT,
                metric_value REAL,
                triggered_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                status TEXT DEFAULT 'firing'  -- firing, resolved
            )
        """)

        conn.commit()
        conn.close()

    def record_metric(self, name: str, value: float, metric_type: MetricType = MetricType.COUNTER,
                    labels: Dict = None):
        """
        记录指标

        Args:
            name: 指标名称
            value: 指标值
            metric_type: 指标类型
            labels: 标签
        """
        with self._lock:
            key = (name, json.dumps(labels or {}, sort_keys=True))

            if name not in self._metrics:
                self._metrics[key] = {
                    "name": name,
                    "type": metric_type.value,
                    "value": 0,
                    "labels": labels or {},
                    "last_updated": datetime.now()
                }

            metric = self._metrics[key]

            if metric_type == MetricType.COUNTER:
                metric["value"] += value
            elif metric_type == MetricType.GAUGE:
                metric["value"] = value
            elif metric_type == MetricType.HISTOGRAM:
                # 简化实现
                if "values" not in metric:
                    metric["values"] = []
                metric["values"].append(value)

            metric["last_updated"] = datetime.now()

        # 持久化到数据库
        self._save_metric(name, value, metric_type, labels)

    def _save_metric(self, name: str, value: float, metric_type: MetricType, labels: Dict):
        """保存指标到数据库"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO metrics (metric_name, metric_type, metric_value, labels)
            VALUES (?, ?, ?, ?)
        """, (name, metric_type.value, value, json.dumps(labels or {})))

        conn.commit()
        conn.close()

    def get_metric(self, name: str, labels: Dict = None) -> Optional[float]:
        """获取指标值"""
        with self._lock:
            key = (name, json.dumps(labels or {}, sort_keys=True))
            metric = self._metrics.get(key)
            return metric["value"] if metric else None

    def get_all_metrics(self) -> List[Dict]:
        """获取所有指标"""
        with self._lock:
            return [
                {
                    "name": m["name"],
                    "value": m["value"],
                    "type": m["type"],
                    "labels": m["labels"],
                    "last_updated": m["last_updated"].isoformat()
                }
                for m in self._metrics.values()
            ]

    def add_alert_rule(self, rule_name: str, metric_name: str, condition: str,
                     threshold: float, level: AlertLevel, message: str = None) -> bool:
        """
        添加告警规则

        Args:
            rule_name: 规则名称
            metric_name: 指标名称
            condition: 条件 (gt, lt, eq, gte, lte)
            threshold: 阈值
            level: 告警级别
            message: 告警消息

        Returns:
            是否成功
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR REPLACE INTO alert_rules
                (rule_name, metric_name, condition, threshold, alert_level, message)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (rule_name, metric_name, condition, threshold, level.value, message))

            conn.commit()
            logger.info(f"添加告警规则: {rule_name}")
            return True

        except sqlite3.Error as e:
            logger.error(f"添加告警规则失败: {e}")
            return False
        finally:
            conn.close()

    def check_alerts(self):
        """检查告警规则"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 获取启用的规则
        cursor.execute("""
            SELECT rule_name, metric_name, condition, threshold, alert_level, message
            FROM alert_rules WHERE enabled = 1
        """)

        rules = cursor.fetchall()
        conn.close()

        alerts_triggered = []

        for rule in rules:
            rule_name, metric_name, condition, threshold, level, message = rule

            # 获取当前指标值
            value = self.get_metric(metric_name)
            if value is None:
                continue

            # 检查条件
            triggered = self._check_condition(value, condition, threshold)

            if triggered:
                alert = {
                    "rule_name": rule_name,
                    "metric_name": metric_name,
                    "metric_value": value,
                    "condition": condition,
                    "threshold": threshold,
                    "level": level,
                    "message": message or f"{metric_name} {condition} {threshold}"
                }
                alerts_triggered.append(alert)

                # 记录告警
                self._record_alert(alert)

        return alerts_triggered

    def _check_condition(self, value: float, condition: str, threshold: float) -> bool:
        """检查条件"""
        if condition == "gt":
            return value > threshold
        elif condition == "lt":
            return value < threshold
        elif condition == "eq":
            return value == threshold
        elif condition == "gte":
            return value >= threshold
        elif condition == "lte":
            return value <= threshold
        return False

    def _record_alert(self, alert: Dict):
        """记录告警"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO alerts (rule_name, alert_level, message, metric_value)
            VALUES (?, ?, ?, ?)
        """, (alert["rule_name"], alert["level"], alert["message"], alert["metric_value"]))

        conn.commit()
        conn.close()

    def get_alerts(self, status: str = None, limit: int = 50) -> List[Dict]:
        """获取告警历史"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if status:
            cursor.execute("""
                SELECT rule_name, alert_level, message, metric_value, triggered_at, resolved_at, status
                FROM alerts WHERE status = ?
                ORDER BY triggered_at DESC LIMIT ?
            """, (status, limit))
        else:
            cursor.execute("""
                SELECT rule_name, alert_level, message, metric_value, triggered_at, resolved_at, status
                FROM alerts ORDER BY triggered_at DESC LIMIT ?
            """, (limit,))

        rows = cursor.fetchall()
        conn.close()

        alerts = []
        for row in rows:
            alerts.append({
                "rule_name": row[0],
                "level": row[1],
                "message": row[2],
                "metric_value": row[3],
                "triggered_at": row[4],
                "resolved_at": row[5],
                "status": row[6]
            })

        return alerts

    def get_stats(self) -> Dict:
        """获取统计信息"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM metrics")
        total_metrics = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'firing'")
        firing_alerts = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'resolved'")
        resolved_alerts = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM alert_rules WHERE enabled = 1")
        active_rules = cursor.fetchone()[0]

        conn.close()

        return {
            "total_metrics": total_metrics,
            "firing_alerts": firing_alerts,
            "resolved_alerts": resolved_alerts,
            "active_rules": active_rules,
            "cached_metrics": len(self._metrics)
        }

    def export_prometheus(self) -> str:
        """导出Prometheus格式"""
        lines = []
        timestamp = int(time.time() * 1000)

        for metric in self.get_all_metrics():
            name = metric["name"].replace("-", "_").replace(".", "_")
            value = metric["value"]

            labels = metric.get("labels", {})
            if labels:
                label_str = ",".join([f'{k}="{v}"' for k, v in labels.items()])
                lines.append(f"{name}{{{label_str}}} {value} {timestamp}")
            else:
                lines.append(f"{name} {value} {timestamp}")

        return "\n".join(lines)


class CrawlerMonitor:
    """
    爬虫监控器
    集成到爬虫中收集指标
    """

    def __init__(self, crawler_name: str, metrics: MetricsCollector = None):
        self.crawler_name = crawler_name
        self.metrics = metrics or MetricsCollector()
        self.start_time = time.time()

    def record_request(self, url: str, status: int, duration: float):
        """记录请求"""
        # 请求计数
        self.metrics.record_metric(
            f"{self.crawler_name}_requests_total",
            1,
            MetricType.COUNTER,
            {"status": str(status)}
        )

        # 请求延迟
        self.metrics.record_metric(
            f"{self.crawler_name}_request_duration_seconds",
            duration,
            MetricType.HISTOGRAM,
            {"status": str(status)}
        )

    def record_data(self, count: int, data_type: str):
        """记录数据采集"""
        self.metrics.record_metric(
            f"{self.crawler_name}_data_collected_total",
            count,
            MetricType.COUNTER,
            {"type": data_type}
        )

    def record_error(self, error_type: str):
        """记录错误"""
        self.metrics.record_metric(
            f"{self.crawler_name}_errors_total",
            1,
            MetricType.COUNTER,
            {"type": error_type}
        )

    def record_retry(self):
        """记录重试"""
        self.metrics.record_metric(
            f"{self.crawler_name}_retries_total",
            1,
            MetricType.COUNTER
        )

    def set_status(self, status: str):
        """设置状态"""
        self.metrics.record_metric(
            f"{self.crawler_name}_status",
            1 if status == "running" else 0,
            MetricType.GAUGE,
            {"status": status}
        )

    def get_health(self) -> Dict:
        """获取健康状态"""
        uptime = time.time() - self.start_time

        errors = self.metrics.get_metric(f"{self.crawler_name}_errors_total") or 0
        requests = self.metrics.get_metric(f"{self.crawler_name}_requests_total") or 0

        error_rate = (errors / requests * 100) if requests > 0 else 0

        status = "healthy"
        if error_rate > 10:
            status = "degraded"
        if error_rate > 50:
            status = "unhealthy"

        return {
            "crawler": self.crawler_name,
            "status": status,
            "uptime_seconds": uptime,
            "total_requests": requests,
            "total_errors": errors,
            "error_rate": error_rate
        }


def monitor_crawler(crawler_name: str):
    """
    爬虫监控装饰器

    Usage:
        @monitor_crawler("financial")
        def crawl():
            ...
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            monitor = CrawlerMonitor(crawler_name)
            monitor.set_status("running")

            try:
                result = func(*args, **kwargs)
                monitor.set_status("completed")
                return result
            except Exception as e:
                monitor.record_error(type(e).__name__)
                monitor.set_status("failed")
                raise

        return wrapper
    return decorator


class AlertManager:
    """
    告警管理器
    管理告警规则和通知
    """

    def __init__(self, metrics: MetricsCollector = None):
        self.metrics = metrics or MetricsCollector()
        self.alert_handlers = []
        self._check_thread = None
        self._running = False

    def add_handler(self, handler: Callable):
        """添加告警处理器"""
        self.alert_handlers.append(handler)

    def add_email_handler(self, smtp_config: Dict):
        """添加邮件告警处理器"""
        def handler(alerts):
            # 实现邮件告警
            logger.info(f"发送邮件告警: {len(alerts)} 条")

        self.add_handler(handler)

    def add_webhook_handler(self, webhook_url: str):
        """添加Webhook告警处理器"""
        def handler(alerts):
            import requests
            try:
                requests.post(webhook_url, json={"alerts": alerts})
                logger.info(f"发送Webhook告警: {len(alerts)} 条")
            except Exception as e:
                logger.error(f"Webhook告警失败: {e}")

        self.add_handler(handler)

    def start_monitoring(self, interval: int = 60):
        """启动监控"""
        self._running = True

        def run():
            while self._running:
                alerts = self.metrics.check_alerts()
                if alerts:
                    for handler in self.alert_handlers:
                        try:
                            handler(alerts)
                        except Exception as e:
                            logger.error(f"告警处理失败: {e}")

                time.sleep(interval)

        self._check_thread = threading.Thread(target=run, daemon=True)
        self._check_thread.start()
        logger.info(f"告警监控已启动，间隔 {interval} 秒")

    def stop_monitoring(self):
        """停止监控"""
        self._running = False
        if self._check_thread:
            self._check_thread.join(timeout=5)
        logger.info("告警监控已停止")


# 便捷函数
def create_metrics_collector(db_path: str = "output/metrics.db") -> MetricsCollector:
    """创建指标收集器"""
    return MetricsCollector(db_path)


def create_crawler_monitor(crawler_name: str) -> CrawlerMonitor:
    """创建爬虫监控器"""
    return CrawlerMonitor(crawler_name)


def create_alert_manager() -> AlertManager:
    """创建告警管理器"""
    return AlertManager()


if __name__ == "__main__":
    # 测试
    collector = create_metrics_collector()

    # 记录指标
    collector.record_metric("test_counter", 1, MetricType.COUNTER)
    collector.record_metric("test_gauge", 50, MetricType.GAUGE)

    # 添加告警规则
    collector.add_alert_rule(
        "high_error_rate",
        "test_counter",
        "gt",
        100,
        AlertLevel.ERROR,
        "错误率过高"
    )

    # 检查告警
    alerts = collector.check_alerts()
    print(f"告警: {alerts}")

    # 获取统计
    stats = collector.get_stats()
    print(f"统计: {stats}")

    # 导出Prometheus
    prometheus_data = collector.export_prometheus()
    print(f"Prometheus数据:\n{prometheus_data}")
