"""
反爬虫绕过模块 - 增强版
参考GitHub上的最佳实践实现：
- cloudscraper: Cloudflare绕过
- curl_cffi: TLS指纹模拟
- selenium-stealth: 浏览器隐身模式
- 代理轮换
"""

import sys
import time
import random
import logging
from pathlib import Path
from typing import Optional, Dict, List
from datetime import datetime

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

logger = logging.getLogger(__name__)


class AntiCrawlerBypass:
    """反爬虫绕过器 - 集成多种绕过技术"""

    # 真实的浏览器User-Agent
    USER_AGENTS = [
        # Chrome on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        # Chrome on macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        # Firefox on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
        # Firefox on macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
        # Edge on Windows
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
        # Safari on macOS
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
        # Chrome on Linux
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    # 移动端User-Agent
    MOBILE_USER_AGENTS = [
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 16_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
        "Mozilla/5.0 (Linux; Android 13; SM-A536B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36",
    ]

    def __init__(self, config: Dict = None):
        """
        初始化反爬虫绕过器

        Args:
            config: 配置字典
                - use_cloudscraper: 是否使用cloudscraper
                - use_curl_cffi: 是否使用curl_cffi (TLS指纹)
                - proxy_pool: 代理池列表
                - use_proxy: 是否启用代理
        """
        self.config = config or {}
        self.proxy_pool = self.config.get("proxy_pool", [])
        self.use_proxy = self.config.get("use_proxy", False)
        self.use_cloudscraper = self.config.get("use_cloudscraper", False)
        self.use_curl_cffi = self.config.get("use_curl_cffi", True)

        # 请求间隔
        self.min_delay = self.config.get("min_delay", 1)
        self.max_delay = self.config.get("max_delay", 3)

        # 初始化会话
        self._session = None
        self._cloudscraper_session = None
        self._curl_cffi_session = None
        self._proxy_index = 0

        # 统计
        self.request_count = 0
        self.blocked_count = 0

    def _get_random_headers(self, is_mobile: bool = False) -> Dict:
        """获取随机请求头"""
        user_agent = random.choice(
            self.MOBILE_USER_AGENTS if is_mobile else self.USER_AGENTS
        )

        # 随机Accept-Language
        accept_languages = [
            "zh-CN,zh;q=0.9,en;q=0.8",
            "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "zh-CN,zh;q=0.8,en-US;q=0.7,en;q=0.6",
            "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
        ]

        # 随机Accept
        accepts = [
            "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "text/html,application/xml;q=0.9,application/xhtml+xml,image/png,image/webp,image/jpeg,*/*;q=0.8",
        ]

        return {
            "User-Agent": user_agent,
            "Accept": random.choice(accepts),
            "Accept-Language": random.choice(accept_languages),
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Sec-Fetch-Dest": random.choice(["document", "empty"]),
            "Sec-Fetch-Mode": random.choice(["navigate", "cors"]),
            "Sec-Fetch-Site": random.choice(["none", "same-origin"]),
            "Sec-Fetch-User": "?1" if random.random() > 0.5 else None,
            "Cache-Control": random.choice(["max-age=0", "no-cache"]),
        }

    def _get_proxy(self) -> Optional[Dict]:
        """获取代理"""
        if not self.use_proxy or not self.proxy_pool:
            return None

        proxy = self.proxy_pool[self._proxy_index % len(self.proxy_pool)]
        self._proxy_index += 1

        if not proxy.startswith("http"):
            proxy = f"http://{proxy}"

        return {"http": proxy, "https": proxy}

    def _random_delay(self):
        """随机延迟"""
        delay = random.uniform(self.min_delay, self.max_delay)
        time.sleep(delay)

    def _create_requests_session(self):
        """创建requests会话"""
        import requests

        session = requests.Session()

        # 设置适配器，增加重试次数
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )

        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def _create_cloudscraper_session(self):
        """创建cloudscraper会话"""
        try:
            import cloudscraper

            # 创建cloudscraper会话，支持Cloudflare绕过
            scraper = cloudscraper.create_scraper(
                browser={
                    "browser": random.choice(["chrome", "firefox", "edge"]),
                    "platform": random.choice(["windows", "macos", "linux"]),
                    "desktop": True,
                    "mobile": False,
                },
                delay=10,
            )
            return scraper
        except ImportError:
            logger.warning("cloudscraper未安装，使用requests替代")
            return self._create_requests_session()

    def _create_curl_cffi_session(self):
        """创建curl_cffi会话 (TLS指纹模拟)"""
        try:
            import curl_cffi

            # 创建curl_cffi会话，模拟真实浏览器TLS指纹
            # 可以选择不同的浏览器指纹: chrome, firefox, edge, safari
            browser = random.choice(["chrome", "firefox", "edge", "safari"])
            # curl_cffi新版本API
            try:
                session = curl_cffi.Session(impersonate=browser, timeout=30)
            except TypeError:
                # 尝试旧版API
                session = curl_cffi.Session(verify=False, timeout=30)
            return session
        except ImportError:
            logger.warning("curl_cffi未安装，使用requests替代")
            return self._create_requests_session()

    def get_session(self, method: str = "requests"):
        """
        获取会话

        Args:
            method: 会话方法
                - requests: 标准requests库
                - cloudscraper: Cloudflare绕过
                - curl_cffi: TLS指纹模拟

        Returns:
            会话对象
        """
        if method == "cloudscraper":
            if self._cloudscraper_session is None:
                self._cloudscraper_session = self._create_cloudscraper_session()
            return self._cloudscraper_session
        elif method == "curl_cffi":
            if self._curl_cffi_session is None:
                self._curl_cffi_session = self._create_curl_cffi_session()
            return self._curl_cffi_session
        else:
            if self._session is None:
                self._session = self._create_requests_session()
            return self._session

    def request(
        self,
        url: str,
        method: str = "GET",
        headers: Dict = None,
        data: Dict = None,
        json_data: Dict = None,
        session_method: str = "requests",
        timeout: int = 30,
        **kwargs
    ) -> Optional[object]:
        """
        发送请求

        Args:
            url: 请求URL
            method: 请求方法
            headers: 自定义请求头
            data: POST数据
            json_data: JSON数据
            session_method: 会话方法 (requests/cloudscraper/curl_cffi)
            timeout: 超时时间

        Returns:
            响应对象，失败返回None
        """
        # 随机延迟
        self._random_delay()

        # 获取基础请求头
        base_headers = self._get_random_headers()
        if headers:
            base_headers.update(headers)

        # 获取代理
        proxies = self._get_proxy()

        # 获取会话
        session = self.get_session(session_method)

        try:
            if session_method == "curl_cffi":
                # curl_cffi接口不同
                if method.upper() == "GET":
                    response = session.get(
                        url,
                        headers=base_headers,
                        proxies=proxies,
                        timeout=timeout,
                        **kwargs
                    )
                else:
                    response = session.post(
                        url,
                        headers=base_headers,
                        data=data or json_data,
                        proxies=proxies,
                        timeout=timeout,
                        **kwargs
                    )
            else:
                # requests/cloudscraper
                if method.upper() == "GET":
                    response = session.get(
                        url,
                        headers=base_headers,
                        proxies=proxies,
                        timeout=timeout,
                        **kwargs
                    )
                else:
                    response = session.post(
                        url,
                        headers=base_headers,
                        data=data,
                        json=json_data,
                        proxies=proxies,
                        timeout=timeout,
                        **kwargs
                    )

            self.request_count += 1

            # 检查是否被拦截
            if response.status_code in [403, 429, 503]:
                self.blocked_count += 1
                logger.warning(f"请求被拦截: {response.status_code}")

            return response

        except Exception as e:
            logger.error(f"请求失败: {e}")
            self.blocked_count += 1
            return None

    def get(
        self, url: str, headers: Dict = None, session_method: str = "requests", **kwargs
    ):
        """GET请求"""
        return self.request(url, method="GET", headers=headers, session_method=session_method, **kwargs)

    def post(
        self,
        url: str,
        data: Dict = None,
        json_data: Dict = None,
        headers: Dict = None,
        session_method: str = "requests",
        **kwargs
    ):
        """POST请求"""
        return self.request(
            url,
            method="POST",
            data=data,
            json_data=json_data,
            headers=headers,
            session_method=session_method,
            **kwargs
        )

    def get_stats(self) -> Dict:
        """获取统计信息"""
        return {
            "total_requests": self.request_count,
            "blocked_requests": self.blocked_count,
            "block_rate": self.blocked_count / max(self.request_count, 1) * 100,
        }

    def close(self):
        """关闭所有会话"""
        if self._session:
            self._session.close()
        if self._cloudscraper_session:
            try:
                self._cloudscraper_session.close()
            except:
                pass
        if self._curl_cffi_session:
            try:
                self._curl_cffi_session.close()
            except:
                pass


def create_anti_crawler(config: Dict = None) -> AntiCrawlerBypass:
    """创建反爬虫绕过器"""
    return AntiCrawlerBypass(config)


# 便捷函数 - 创建不同类型的绕过器
def create_cloudscraper_session():
    """创建Cloudflare绕过会话"""
    bypass = AntiCrawlerBypass({"use_cloudscraper": True})
    return bypass.get_session("cloudscraper")


def create_tls_session():
    """创建TLS指纹模拟会话"""
    bypass = AntiCrawlerBypass({"use_curl_cffi": True})
    return bypass.get_session("curl_cffi")


if __name__ == "__main__":
    # 测试反爬虫绕过器
    print("测试反爬虫绕过器...")

    bypass = AntiCrawlerBypass({
        "min_delay": 1,
        "max_delay": 2,
    })

    # 测试不同会话方法
    print("\n1. 测试标准requests会话...")
    response = bypass.get("https://httpbin.org/headers")
    if response:
        print(f"   状态: {response.status_code}")

    print("\n2. 测试curl_cffi会话 (TLS指纹)...")
    response = bypass.get("https://httpbin.org/headers", session_method="curl_cffi")
    if response:
        print(f"   状态: {response.status_code}")

    print("\n3. 测试cloudscraper会话...")
    response = bypass.get("https://httpbin.org/headers", session_method="cloudscraper")
    if response:
        print(f"   状态: {response.status_code}")

    # 统计
    stats = bypass.get_stats()
    print(f"\n统计信息: {stats}")

    bypass.close()
    print("\n测试完成!")
