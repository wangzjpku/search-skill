#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
京东商品爬虫 - 使用 Playwright Stealth 绕过反爬
基于 GitHub 开源解决方案:
- playwright-stealth: https://github.com/AtuboLabs/playwright_stealth
- undetected-chromedriver: https://github.com/ultrafunkamsterdam/undetected-chromedriver
"""

import sys
import time
import json
import re
import logging
import asyncio
from pathlib import Path
from urllib.parse import quote
from datetime import datetime
from typing import List, Dict, Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from playwright.async_api import async_playwright, Page, Browser

    HAS_PLAYWRIGHT = True
except ImportError:
    HAS_PLAYWRIGHT = False

try:
    from playwright_stealth import Stealth

    HAS_STEALTH = True
except ImportError:
    HAS_STEALTH = False

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class JDStealthCrawler:
    """
    京东商品爬虫 - 使用 Playwright Stealth 绕过反爬检测

    关键技术:
    1. playwright-stealth: 隐藏自动化特征
    2. 真实浏览器指纹: 模拟真实用户行为
    3. 随机延迟: 避免被检测为机器人
    4. Cookie 管理: 保持会话状态
    """

    # 真实浏览器 User-Agent
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2.1 Safari/605.1.15",
    ]

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.headless = self.config.get("headless", True)
        self.timeout = self.config.get("timeout", 30000)
        self.max_pages = self.config.get("max_pages", 3)
        self.proxy = self.config.get("proxy", None)
        self.browser = None
        self.context = None

        if not HAS_PLAYWRIGHT:
            raise ImportError(
                "请安装 playwright: pip install playwright && playwright install chromium"
            )

        if not HAS_STEALTH:
            logger.warning("playwright-stealth 未安装，反爬能力可能受限")
            logger.warning("建议安装: pip install playwright-stealth")

    async def init_browser(self):
        """初始化浏览器"""
        import random

        playwright = await async_playwright().start()

        # 浏览器启动参数
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-infobars",
            "--window-size=1920,1080",
            "--start-maximized",
            "--disable-dev-shm-usage",
            "--no-sandbox",
        ]

        # 代理配置
        if self.proxy:
            launch_args.append(f"--proxy-server={self.proxy}")

        self.browser = await playwright.chromium.launch(
            headless=self.headless,
            args=launch_args,
        )

        # 创建浏览器上下文
        self.context = await self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=random.choice(self.USER_AGENTS),
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )

        # 添加额外的浏览器特征
        await self.context.add_init_script("""
            // 隐藏 webdriver 标记
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            
            // 修改 plugins
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            
            // 修改 languages
            Object.defineProperty(navigator, 'languages', {
                get: () => ['zh-CN', 'zh', 'en']
            });
            
            // 隐藏 automation 相关
            window.chrome = {
                runtime: {}
            };
        """)

        return self.browser

    async def apply_stealth(self, page: Page):
        """应用 stealth 模式"""
        if HAS_STEALTH:
            # 使用新版 playwright-stealth API
            stealth = Stealth()
            await stealth.apply_stealth_async(page)
        else:
            # 手动应用一些基本的反检测措施
            await page.add_init_script("""
                // 覆盖 permissions
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' ?
                        Promise.resolve({ state: Notification.permission }) :
                        originalQuery(parameters)
                );
            """)

    async def search_products(self, keyword: str, max_items: int = 50) -> List[Dict]:
        """
        搜索京东商品

        Args:
            keyword: 搜索关键词
            max_items: 最大获取数量

        Returns:
            商品列表
        """
        import random

        if not self.browser:
            await self.init_browser()

        products = []
        page = await self.context.new_page()

        try:
            # 应用 stealth
            await self.apply_stealth(page)

            # 先访问首页建立 cookie
            logger.info(f"访问京东首页...")
            await page.goto(
                "https://www.jd.com",
                wait_until="domcontentloaded",
                timeout=self.timeout,
            )
            await self._random_delay(2, 4)

            # 搜索 URL
            search_url = (
                f"https://search.jd.com/Search?keyword={quote(keyword)}&enc=utf-8"
            )
            logger.info(f"搜索: {keyword}")

            await page.goto(
                search_url, wait_until="domcontentloaded", timeout=self.timeout
            )
            await self._random_delay(2, 4)

            # 滚动加载更多内容
            await self._scroll_page(page)

            # 解析商品
            items = await page.locator(".gl-item").all()
            logger.info(f"找到 {len(items)} 个商品")

            for i, item in enumerate(items[:max_items]):
                try:
                    product = await self._parse_product(item, keyword)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.debug(f"解析商品 {i} 失败: {e}")
                    continue

            # 如果第一页不够，继续翻页
            current_page = 1
            while len(products) < max_items and current_page < self.max_pages:
                current_page += 1

                # 点击下一页
                next_btn = page.locator(".pn-next")
                if await next_btn.count() > 0:
                    await next_btn.click()
                    await self._random_delay(2, 4)
                    await self._scroll_page(page)

                    items = await page.locator(".gl-item").all()
                    for item in items:
                        if len(products) >= max_items:
                            break
                        try:
                            product = await self._parse_product(item, keyword)
                            if product:
                                products.append(product)
                        except:
                            continue

            logger.info(f"共获取 {len(products)} 个商品")

        except Exception as e:
            logger.error(f"爬取失败: {e}")
        finally:
            await page.close()

        return products

    async def _parse_product(self, item, keyword: str) -> Optional[Dict]:
        """解析单个商品"""
        try:
            # 商品ID
            sku = await item.get_attribute("data-sku")
            if not sku:
                return None

            # 商品名称
            name_elem = item.locator(".p-name em")
            name = await name_elem.text_content() if await name_elem.count() > 0 else ""

            # 价格
            price_elem = item.locator(".p-price i")
            price_text = (
                await price_elem.text_content() if await price_elem.count() > 0 else "0"
            )
            price = self._extract_price(price_text)

            # 店铺
            shop_elem = item.locator(".p-shop a")
            shop = (
                await shop_elem.text_content()
                if await shop_elem.count() > 0
                else "京东自营"
            )

            # 评论数
            commit_elem = item.locator(".p-commit a")
            commit_text = (
                await commit_elem.text_content()
                if await commit_elem.count() > 0
                else "0"
            )
            comments = self._parse_count(commit_text)

            # 商品链接
            link_elem = item.locator(".p-name a")
            link = (
                await link_elem.get_attribute("href")
                if await link_elem.count() > 0
                else ""
            )
            if link and not link.startswith("http"):
                link = f"https:{link}"

            return {
                "sku": sku,
                "name": name.strip()[:100],
                "price": price,
                "shop": shop.strip(),
                "comments": comments,
                "link": link,
                "keyword": keyword,
                "platform": "JD",
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception as e:
            return None

    async def _scroll_page(self, page: Page):
        """滚动页面加载更多内容"""
        import random

        for _ in range(3):
            await page.evaluate("window.scrollBy(0, 1000)")
            await asyncio.sleep(random.uniform(0.5, 1.5))

        await page.evaluate("window.scrollTo(0, 0)")

    async def _random_delay(self, min_sec: float = 1.0, max_sec: float = 3.0):
        """随机延迟"""
        import random

        await asyncio.sleep(random.uniform(min_sec, max_sec))

    def _extract_price(self, text: str) -> float:
        """提取价格"""
        try:
            price = re.sub(r"[^\d.]", "", str(text))
            return float(price) if price else 0.0
        except (ValueError, TypeError):
            return 0.0

    def _parse_count(self, text: str) -> int:
        """解析数量（处理万+）"""
        try:
            text = str(text)
            if "万" in text:
                num = re.sub(r"[^\d.]", "", text)
                return int(float(num) * 10000) if num else 0
            else:
                num = re.sub(r"\D", "", text)
                return int(num) if num else 0
        except (ValueError, TypeError):
            return 0

    async def close(self):
        """关闭浏览器"""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()


async def crawl_jd_products(
    keywords: List[str], max_items: int = 50, headless: bool = True, proxy: str = None
) -> List[Dict]:
    """
    便捷函数：爬取京东商品

    Args:
        keywords: 搜索关键词列表
        max_items: 每个关键词最大获取数量
        headless: 是否无头模式
        proxy: 代理服务器地址

    Returns:
        商品列表
    """
    config = {
        "headless": headless,
        "max_pages": 3,
        "proxy": proxy,
    }

    crawler = JDStealthCrawler(config)
    all_products = []

    try:
        await crawler.init_browser()

        for keyword in keywords:
            logger.info(f"\n{'=' * 50}")
            logger.info(f"正在搜索: {keyword}")
            logger.info(f"{'=' * 50}")

            products = await crawler.search_products(keyword, max_items)
            all_products.extend(products)

            # 关键词之间随机延迟
            await asyncio.sleep(random.uniform(3, 6))

    finally:
        await crawler.close()

    return all_products


# 同步包装函数
def crawl_jd_sync(
    keywords: List[str], max_items: int = 50, headless: bool = True, proxy: str = None
) -> List[Dict]:
    """同步版本的京东爬虫"""
    return asyncio.run(crawl_jd_products(keywords, max_items, headless, proxy))


if __name__ == "__main__":
    # 测试
    import random

    print("=" * 60)
    print("京东商品爬虫测试 (Playwright Stealth)")
    print("=" * 60)

    if not HAS_PLAYWRIGHT:
        print("\n[ERROR] 请先安装 playwright:")
        print("  pip install playwright")
        print("  playwright install chromium")
        sys.exit(1)

    if not HAS_STEALTH:
        print("\n[WARN] 建议安装 playwright-stealth 以获得更好的反爬能力:")
        print("  pip install playwright-stealth")

    keywords = ["iPhone 15", "华为Mate60"]

    print(f"\n搜索关键词: {keywords}")
    print(f"每个关键词最多获取: 10 条")
    print(f"模式: {'无头' if True else '有头'}")
    print("\n开始爬取...\n")

    products = crawl_jd_sync(keywords, max_items=10, headless=True)

    print(f"\n{'=' * 60}")
    print(f"爬取完成! 共获取 {len(products)} 个商品")
    print(f"{'=' * 60}")

    if products:
        print("\n商品列表:")
        for i, p in enumerate(products[:10], 1):
            print(f"  {i}. [{p['sku']}] {p['name'][:30]}... - ¥{p['price']}")

    # 保存结果
    output_file = f"jd_products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(products, f, ensure_ascii=False, indent=2)
    print(f"\n结果已保存到: {output_file}")
