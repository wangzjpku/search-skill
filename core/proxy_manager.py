#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
代理管理器模块
支持代理池管理、自动获取免费代理、代理验证
"""

import time
import random
import logging
from typing import List, Dict, Optional
from pathlib import Path

logger = logging.getLogger(__name__)


class ProxyManager:
    """代理管理器 - 管理代理池和自动切换"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.enabled = self.config.get("enabled", False)
        self.rotation = self.config.get("rotation", True)
        self.proxy_list = self.config.get("pool", [])
        self.current_index = 0
        self.failed_proxies = set()
        self.proxy_stats = {}  # 记录代理成功率

    def get_proxy(self) -> Optional[Dict]:
        """
        获取一个可用代理

        Returns:
            代理字典 {"http": "...", "https": "..."} 或 None
        """
        if not self.enabled or not self.proxy_list:
            return None

        # 过滤掉失败的代理
        available = [
            p for i, p in enumerate(self.proxy_list) if i not in self.failed_proxies
        ]

        if not available:
            # 所有代理都失败了，重置
            logger.warning("所有代理都已失败，重置代理池")
            self.failed_proxies.clear()
            available = self.proxy_list

        if self.rotation:
            # 轮询模式
            proxy = available[self.current_index % len(available)]
            self.current_index += 1
        else:
            # 随机模式
            proxy = random.choice(available)

        return self._format_proxy(proxy)

    def _format_proxy(self, proxy: str) -> Dict:
        """格式化代理字符串为字典"""
        if isinstance(proxy, dict):
            return proxy
        if proxy.startswith("http://"):
            return {"http": proxy, "https": proxy}
        elif proxy.startswith("https://"):
            return {"http": proxy, "https": proxy}
        elif proxy.startswith("socks5://"):
            return {"http": proxy, "https": proxy}
        else:
            # 默认作为http代理
            formatted = f"http://{proxy}"
            return {"http": formatted, "https": formatted}

    def mark_failed(self, proxy: Dict):
        """标记代理失败"""
        if not proxy:
            return
        for i, p in enumerate(self.proxy_list):
            if self._format_proxy(p) == proxy:
                self.failed_proxies.add(i)
                logger.warning(f"代理失败: {p}")
                break

    def mark_success(self, proxy: Dict):
        """标记代理成功"""
        if not proxy:
            return
        proxy_str = proxy.get("http", "")
        if proxy_str not in self.proxy_stats:
            self.proxy_stats[proxy_str] = {"success": 0, "failed": 0}
        self.proxy_stats[proxy_str]["success"] += 1

    def add_proxy(self, proxy: str):
        """添加代理到池中"""
        if proxy and proxy not in self.proxy_list:
            self.proxy_list.append(proxy)
            logger.info(f"添加代理: {proxy}")

    def add_proxies(self, proxies: List[str]):
        """批量添加代理"""
        for proxy in proxies:
            self.add_proxy(proxy)

    def get_stats(self) -> Dict:
        """获取代理统计信息"""
        return {
            "total": len(self.proxy_list),
            "available": len(self.proxy_list) - len(self.failed_proxies),
            "failed": len(self.failed_proxies),
            "stats": self.proxy_stats,
        }

    @staticmethod
    def fetch_free_proxies() -> List[str]:
        """
        从免费代理网站获取代理列表
        注意：免费代理质量不稳定，仅供测试
        """
        import requests

        proxies = []

        # 免费代理API列表（可能需要更新）
        free_proxy_sources = [
            # 这些API可能随时失效
        ]

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }

        for source in free_proxy_sources:
            try:
                response = requests.get(source, headers=headers, timeout=10)
                if response.status_code == 200:
                    # 解析代理（格式因来源而异）
                    pass
            except Exception as e:
                logger.debug(f"获取免费代理失败: {e}")

        return proxies

    @staticmethod
    def validate_proxy(proxy: str, test_url: str = "https://httpbin.org/ip") -> bool:
        """
        验证代理是否可用

        Args:
            proxy: 代理地址
            test_url: 测试URL

        Returns:
            是否可用
        """
        import requests

        try:
            proxies = {"http": proxy, "https": proxy}
            response = requests.get(test_url, proxies=proxies, timeout=10)
            return response.status_code == 200
        except Exception:
            return False


class RequestHelper:
    """
    请求助手类 - 封装带代理、重试的请求
    """

    def __init__(self, proxy_manager: ProxyManager = None, config: Dict = None):
        self.proxy_manager = proxy_manager
        self.config = config or {}
        self.max_retries = self.config.get("max_retries", 3)
        self.timeout = self.config.get("timeout", 15)
        self.retry_delay = self.config.get("retry_delay", 1)
        self.session = None

    def _get_session(self):
        """获取或创建session"""
        import requests

        if self.session is None:
            self.session = requests.Session()
        return self.session

    def request(self, method: str, url: str, **kwargs) -> Optional["requests.Response"]:
        """
        发送带重试和代理支持的请求

        Args:
            method: HTTP方法
            url: 请求URL
            **kwargs: requests参数

        Returns:
            Response对象或None
        """
        import requests

        session = self._get_session()
        kwargs.setdefault("timeout", self.timeout)

        last_exception = None
        last_proxy = None

        for attempt in range(self.max_retries):
            # 获取代理
            proxy = self.proxy_manager.get_proxy() if self.proxy_manager else None
            kwargs["proxies"] = proxy

            try:
                response = session.request(method, url, **kwargs)
                if response.status_code == 200:
                    if self.proxy_manager:
                        self.proxy_manager.mark_success(proxy)
                    return response
                elif response.status_code in [429, 403]:
                    # 被限流或封禁，切换代理
                    if self.proxy_manager:
                        self.proxy_manager.mark_failed(proxy)
                    logger.warning(f"请求被限制 ({response.status_code}), 切换代理")
                else:
                    response.raise_for_status()
                    return response

            except requests.exceptions.ProxyError as e:
                logger.warning(f"代理错误: {e}")
                if self.proxy_manager:
                    self.proxy_manager.mark_failed(proxy)
                last_exception = e
                last_proxy = proxy

            except requests.exceptions.Timeout as e:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{self.max_retries})")
                last_exception = e

            except requests.exceptions.ConnectionError as e:
                logger.warning(f"连接错误 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if self.proxy_manager:
                    self.proxy_manager.mark_failed(proxy)
                last_exception = e
                last_proxy = proxy

            except requests.RequestException as e:
                logger.warning(f"请求错误: {e}")
                last_exception = e

            # 重试延迟
            if attempt < self.max_retries - 1:
                time.sleep(self.retry_delay * (attempt + 1))  # 指数退避

        logger.error(f"请求最终失败: {url}")
        return None

    def get(self, url: str, **kwargs) -> Optional["requests.Response"]:
        """GET请求"""
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> Optional["requests.Response"]:
        """POST请求"""
        return self.request("POST", url, **kwargs)

    def close(self):
        """关闭session"""
        if self.session:
            self.session.close()
            self.session = None


# 便捷函数
def create_request_helper(config: Dict = None) -> RequestHelper:
    """
    创建请求助手的便捷函数

    Args:
        config: 配置字典，可包含:
            - proxy.enabled: 是否启用代理
            - proxy.pool: 代理列表
            - proxy.rotation: 是否轮询
            - max_retries: 最大重试次数
            - timeout: 超时时间

    Returns:
        RequestHelper实例
    """
    config = config or {}
    proxy_config = config.get("proxy", {})

    proxy_manager = ProxyManager(proxy_config)
    request_config = {
        "max_retries": config.get("max_retries", 3),
        "timeout": config.get("timeout", 15),
        "retry_delay": config.get("request_delay", 1),
    }

    return RequestHelper(proxy_manager, request_config)
