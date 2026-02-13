#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电商数据并发爬虫 - Playwright + Stealth
支持: 京东、淘宝、亚马逊
特性: 多标签页并发、反检测、自动重试
"""

import asyncio
import json
import random
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

# 检查依赖
try:
    from playwright.async_api import async_playwright, Page, Browser
except ImportError:
    print("[ERROR] 请先安装Playwright: pip install playwright")
    print("[INFO] 然后运行: playwright install")
    exit(1)

try:
    from playwright_stealth import stealth_async
except ImportError:
    print("[ERROR] 请先安装playwright-stealth: pip install playwright-stealth")
    exit(1)


class ConcurrentEcommerceScraper:
    """并发电商爬虫"""

    def __init__(self, max_concurrent: int = 5, headless: bool = True):
        """
        初始化爬虫

        Args:
            max_concurrent: 最大并发数（同时打开的标签页数量）
            headless: 是否无头模式（False可以看到浏览器窗口）
        """
        self.max_concurrent = max_concurrent
        self.headless = headless
        self.results = []
        self.semaphore = None  # 用于控制并发数

    async def init_browser(self, playwright):
        """初始化浏览器"""
        browser = await playwright.chromium.launch(
            headless=self.headless,
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
            ],
        )
        return browser

    async def create_stealth_page(self, browser: Browser) -> Page:
        """创建带有stealth模式的页面"""
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            locale="zh-CN",
            timezone_id="Asia/Shanghai",
        )

        page = await context.new_page()

        # 注入stealth脚本绕过检测
        await stealth_async(page)

        # 额外注入脚本隐藏webdriver
        await page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
            window.chrome = { runtime: {} };
        """)

        return page

    async def scrape_jd_product(
        self, page: Page, keyword: str, max_items: int = 10
    ) -> List[Dict]:
        """爬取京东商品"""
        products = []

        try:
            print(f"[JD] 正在搜索: {keyword}")

            # 访问京东搜索页面
            search_url = f"https://search.jd.com/Search?keyword={keyword}&enc=utf-8"
            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)

            # 等待商品列表加载
            await page.wait_for_selector(".gl-item", timeout=10000)

            # 滚动页面加载更多
            for _ in range(3):
                await page.evaluate("window.scrollBy(0, 800)")
                await asyncio.sleep(random.uniform(0.5, 1))

            # 提取商品信息
            items = await page.query_selector_all(".gl-item")

            for i, item in enumerate(items[:max_items]):
                try:
                    # 商品名称
                    name_elem = await item.query_selector(".p-name a em")
                    name = await name_elem.inner_text() if name_elem else "N/A"

                    # 价格
                    price_elem = await item.query_selector(".p-price strong i")
                    price = await price_elem.inner_text() if price_elem else "N/A"

                    # 店铺
                    shop_elem = await item.query_selector(".p-shop a")
                    shop = await shop_elem.inner_text() if shop_elem else "N/A"

                    # 评论数
                    comment_elem = await item.query_selector(".p-commit a")
                    comments = await comment_elem.inner_text() if comment_elem else "0"

                    products.append(
                        {
                            "rank": i + 1,
                            "platform": "京东",
                            "keyword": keyword,
                            "name": name.strip(),
                            "price": f"¥{price}" if price != "N/A" else "N/A",
                            "shop": shop.strip(),
                            "comments": comments,
                            "url": search_url,
                            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )

                except Exception as e:
                    continue

            print(f"[JD] {keyword}: 成功获取 {len(products)} 件商品")

        except Exception as e:
            print(f"[JD] {keyword}: 爬取失败 - {e}")

        return products

    async def scrape_amazon_product(
        self, page: Page, keyword: str, max_items: int = 10
    ) -> List[Dict]:
        """爬取亚马逊商品"""
        products = []

        try:
            print(f"[AMZ] 正在搜索: {keyword}")

            # 访问亚马逊搜索页面
            search_url = f"https://www.amazon.com/s?k={keyword.replace(' ', '+')}"
            await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)

            # 等待商品列表加载
            await page.wait_for_selector(
                '[data-component-type="s-search-result"]', timeout=10000
            )

            # 滚动页面
            for _ in range(3):
                await page.evaluate("window.scrollBy(0, 800)")
                await asyncio.sleep(random.uniform(0.5, 1))

            # 提取商品信息
            items = await page.query_selector_all(
                '[data-component-type="s-search-result"]'
            )

            for i, item in enumerate(items[:max_items]):
                try:
                    # 商品名称
                    name_elem = await item.query_selector("h2 a span")
                    name = await name_elem.inner_text() if name_elem else "N/A"

                    # 价格
                    price_elem = await item.query_selector(".a-price-whole")
                    price = await price_elem.inner_text() if price_elem else "N/A"

                    # 评分
                    rating_elem = await item.query_selector(".a-icon-alt")
                    rating = await rating_elem.inner_text() if rating_elem else "N/A"

                    products.append(
                        {
                            "rank": i + 1,
                            "platform": "亚马逊",
                            "keyword": keyword,
                            "name": name.strip(),
                            "price": f"${price}" if price != "N/A" else "N/A",
                            "rating": rating,
                            "url": search_url,
                            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )

                except Exception as e:
                    continue

            print(f"[AMZ] {keyword}: 成功获取 {len(products)} 件商品")

        except Exception as e:
            print(f"[AMZ] {keyword}: 爬取失败 - {e}")

        return products

    async def scrape_with_limit(
        self, browser: Browser, platform: str, keyword: str, max_items: int = 10
    ):
        """带并发限制的单任务爬取"""
        async with self.semaphore:  # 控制并发数
            page = await self.create_stealth_page(browser)

            try:
                if platform == "jd":
                    result = await self.scrape_jd_product(page, keyword, max_items)
                elif platform == "amazon":
                    result = await self.scrape_amazon_product(page, keyword, max_items)
                else:
                    result = []

                self.results.extend(result)

            finally:
                await page.close()

    async def run_concurrent(self, tasks_config: List[Dict]):
        """
        运行并发爬取

        Args:
            tasks_config: 任务配置列表
                例如: [
                    {"platform": "jd", "keyword": "iPhone", "max_items": 10},
                    {"platform": "amazon", "keyword": "laptop", "max_items": 10},
                ]
        """
        print("=" * 80)
        print(" " * 25 + "电商数据并发爬虫")
        print("=" * 80)
        print(f"并发数: {self.max_concurrent} | 无头模式: {self.headless}")
        print("=" * 80)

        # 初始化信号量控制并发
        self.semaphore = asyncio.Semaphore(self.max_concurrent)

        async with async_playwright() as playwright:
            browser = await self.init_browser(playwright)

            try:
                # 创建所有任务
                tasks = []
                for config in tasks_config:
                    task = self.scrape_with_limit(
                        browser,
                        config["platform"],
                        config["keyword"],
                        config.get("max_items", 10),
                    )
                    tasks.append(task)

                # 并发执行所有任务
                print(
                    f"\n[开始] 共 {len(tasks)} 个任务，并发数 {self.max_concurrent}\n"
                )
                await asyncio.gather(*tasks)

            finally:
                await browser.close()

        # 保存结果
        self._save_results()

        return self.results

    def _save_results(self):
        """保存结果到文件"""
        if not self.results:
            print("\n[警告] 没有获取到数据")
            return

        output_file = Path(
            f"ecommerce_real_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )

        data = {
            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_products": len(self.results),
            "products": self.results,
        }

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print("\n" + "=" * 80)
        print("爬取完成")
        print("=" * 80)
        print(f"总计: {len(self.results)} 件商品")
        print(f"文件: {output_file}")
        print("=" * 80)


def main():
    """主函数"""
    # 配置任务
    tasks = [
        # 京东任务
        {"platform": "jd", "keyword": "iPhone 15", "max_items": 10},
        {"platform": "jd", "keyword": "华为Mate60", "max_items": 10},
        {"platform": "jd", "keyword": "戴森吸尘器", "max_items": 10},
        {"platform": "jd", "keyword": "小米电视", "max_items": 10},
        {"platform": "jd", "keyword": "MacBook", "max_items": 10},
        # 亚马逊任务
        {"platform": "amazon", "keyword": "iPhone", "max_items": 10},
        {"platform": "amazon", "keyword": "laptop", "max_items": 10},
        {"platform": "amazon", "keyword": "airpods", "max_items": 10},
        {"platform": "amazon", "keyword": "dyson", "max_items": 10},
        {"platform": "amazon", "keyword": "kindle", "max_items": 10},
    ]

    # 创建爬虫实例 (并发数=5, 无头模式=True)
    scraper = ConcurrentEcommerceScraper(max_concurrent=5, headless=False)

    # 运行并发爬取
    asyncio.run(scraper.run_concurrent(tasks))


if __name__ == "__main__":
    main()
