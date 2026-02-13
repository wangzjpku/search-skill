#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取100只热门股票数据 + 电商数据
使用异步提高效率
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

try:
    import requests
except ImportError as e:
    raise ImportError(f"请先安装: pip install requests. 错误: {e}")

try:
    from playwright.async_api import async_playwright
except ImportError:
    print("[WARNING] Playwright未安装，将只获取股票数据")
    print("  安装命令: pip install playwright")
    print("  浏览器命令: playwright install chromium")


# ============== 股票代码 (各市场前30-40只) ==============
STOCK_CODES = {
    "A股": [
        "000001",
        "000002",
        "000858",
        "002230",
        "002415",
        "002594",
        "300750",
        "600036",
        "600519",
        "601318",
        "000333",
        "002142",
        "600276",
        "601398",
        "601857",
        "601888",
        "603288",
        "603259",
        "601012",
        "600900",
        "600309",
        "600406",
        "601688",
        "300124",
        "601728",
        "601186",
        "601390",
        "601668",
        "600016",
        "601669",
        "002050",
        "002129",
        "601899",
        "002304",
        "600887",
        "300760",
        "000538",
        "600436",
        "002007",
        "300122",
    ],
    "港股": [
        "00700",
        "09988",
        "01810",
        "09618",
        "09888",
        "01024",
        "02015",
        "09868",
        "02318",
        "01299",
        "00939",
        "00941",
        "01398",
        "00005",
        "02382",
        "06060",
        "03690",
        "02020",
        "01929",
        "06862",
        "01109",
        "01918",
        "00883",
        "01898",
        "03800",
        "00388",
        "02359",
        "02269",
        "01211",
        "01833",
        "06160",
        "01347",
        "00992",
        "01093",
        "02333",
        "00669",
        "02600",
        "00914",
        "09626",
        "03800",
    ],
    "美股": [
        "AAPL",
        "MSFT",
        "GOOGL",
        "AMZN",
        "META",
        "NVDA",
        "TSLA",
        "NFLX",
        "AMD",
        "INTC",
        "AVGO",
        "QCOM",
        "CRM",
        "ADBE",
        "ORCL",
        "ZM",
        "JPM",
        "BAC",
        "V",
        "MA",
        "BABA",
        "JD",
        "PDD",
        "BIDU",
        "WMT",
        "COST",
        "HD",
        "MCD",
        "NKE",
        "JNJ",
        "PFE",
        "UNH",
        "DIS",
        "COIN",
        "PYPL",
        "SQ",
        "UBER",
        "LYFT",
        "SHOP",
        "PLTR",
    ],
}


class DataFetcher:
    """综合数据获取器"""

    def __init__(self):
        self.results = {
            "stocks": [],
            "ecommerce": [],
            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    async def fetch_stocks_async(self):
        """异步获取股票数据"""
        print("\n【股票数据】开始获取...")

        for market, codes in STOCK_CODES.items():
            print(f"  [{market}] 获取 {len(codes)} 只...", end=" ")
            tasks = [self._fetch_stock_single(code, market) for code in codes]
            results = await asyncio.gather(*tasks)

            valid_results = [r for r in results if r]
            self.results["stocks"].extend(valid_results)
            print(f"成功 {len(valid_results)}/{len(codes)}")

            await asyncio.sleep(0.5)

        print(f"  [完成] 股票总计: {len(self.results['stocks'])} 只")

    async def _fetch_stock_single(self, code: str, market: str) -> Optional[Dict]:
        """获取单只股票"""
        try:
            if market == "A股":
                sina_code = f"sh{code}" if code.startswith(("6", "5")) else f"sz{code}"
            elif market == "港股":
                sina_code = f"hk{code}"
            elif market == "美股":
                sina_code = f"gb_{code.lower()}"
            else:
                return None

            url = f"https://hq.sinajs.cn/list={sina_code}"
            headers = {
                "Referer": "https://finance.sina.com.cn",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            }

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, lambda: requests.get(url, headers=headers, timeout=5)
            )
            response.encoding = "gbk"

            if '=""' in response.text:
                return None

            data_str = response.text.split('="')[1].split('"')[0]
            parts = data_str.split(",")

            if market == "A股" and len(parts) > 30:
                return {
                    "market": market,
                    "code": code,
                    "name": parts[0],
                    "open": float(parts[1]),
                    "close": float(parts[2]),
                    "current": float(parts[3]),
                    "high": float(parts[4]),
                    "low": float(parts[5]),
                    "volume": int(parts[8]),
                    "amount": float(parts[9]),
                    "date": parts[30],
                }
            elif market == "港股" and len(parts) > 5:
                return {
                    "market": market,
                    "code": code,
                    "name": parts[0],
                    "current": float(parts[6]) if parts[6] else 0,
                    "close": float(parts[3]) if parts[3] else 0,
                    "volume": int(float(parts[12])) if parts[12] else 0,
                    "date": parts[17]
                    if len(parts) > 17
                    else datetime.now().strftime("%Y-%m-%d"),
                }
            elif market == "美股" and len(parts) >= 5:
                return {
                    "market": market,
                    "code": code.upper(),
                    "name": parts[0],
                    "current": float(parts[1]) if parts[1] else 0,
                    "change_pct": float(parts[2]) if parts[2] else 0,
                }
        except Exception as e:
            pass
        return None

    async def fetch_ecommerce_async(self):
        """获取电商数据"""
        print("\n【电商数据】开始获取...")

        try:
            from playwright.async_api import async_playwright

            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)

                # 京东任务 - 每个关键词获取25件，共100件
                jd_tasks = [
                    self._scrape_jd(browser, "手机", 25),
                    self._scrape_jd(browser, "电脑", 25),
                    self._scrape_jd(browser, "家电", 25),
                    self._scrape_jd(browser, "数码", 25),
                ]

                # 亚马逊任务 - 每个关键词获取25件，共100件
                amz_tasks = [
                    self._scrape_amazon(browser, "laptop", 25),
                    self._scrape_amazon(browser, "phone", 25),
                    self._scrape_amazon(browser, "headphones", 25),
                    self._scrape_amazon(browser, "watch", 25),
                ]

                all_tasks = jd_tasks + amz_tasks

                # 并发执行 (最多3个并发)
                semaphore = asyncio.Semaphore(3)

                async def limited_task(task):
                    async with semaphore:
                        return await task

                results = await asyncio.gather(*[limited_task(t) for t in all_tasks])

                for result_list in results:
                    self.results["ecommerce"].extend(result_list)

                await browser.close()

            print(f"  [完成] 电商总计: {len(self.results['ecommerce'])} 件")

        except Exception as e:
            print(f"  [警告] 电商爬取失败: {e}")
            print("  [提示] 股票数据已获取成功")

    async def _scrape_jd(self, browser, keyword: str, max_items: int) -> List[Dict]:
        """爬取京东"""
        products = []
        try:
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            )
            page = await context.new_page()

            # 注入反检测脚本
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                window.chrome = { runtime: {} };
            """)

            url = f"https://search.jd.com/Search?keyword={keyword}&enc=utf-8"
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_selector(".gl-item", timeout=10000)

            # 滚动加载更多
            for _ in range(3):
                await page.evaluate("window.scrollBy(0, 800)")
                await asyncio.sleep(0.5)

            items = await page.query_selector_all(".gl-item")

            for i, item in enumerate(items[:max_items]):
                try:
                    name_elem = await item.query_selector(".p-name a em")
                    name = await name_elem.inner_text() if name_elem else "N/A"

                    price_elem = await item.query_selector(".p-price strong i")
                    price = await price_elem.inner_text() if price_elem else "N/A"

                    products.append(
                        {
                            "rank": i + 1,
                            "platform": "京东",
                            "keyword": keyword,
                            "name": name.strip()[:60],
                            "price": f"¥{price}" if price != "N/A" else "N/A",
                            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )
                except (ValueError, AttributeError, KeyError):
                    continue

            await context.close()
            print(f"    [JD] {keyword}: {len(products)} 件")

        except Exception as e:
            print(f"    [JD] {keyword}: 失败")

        return products

    async def _scrape_amazon(self, browser, keyword: str, max_items: int) -> List[Dict]:
        """爬取亚马逊"""
        products = []
        try:
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            )
            page = await context.new_page()

            # 注入反检测脚本
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
                Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]});
                window.chrome = { runtime: {} };
            """)

            url = f"https://www.amazon.com/s?k={keyword.replace(' ', '+')}"
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_selector(
                '[data-component-type="s-search-result"]', timeout=10000
            )

            items = await page.query_selector_all(
                '[data-component-type="s-search-result"]'
            )

            for i, item in enumerate(items[:max_items]):
                try:
                    name_elem = await item.query_selector("h2 a span")
                    name = await name_elem.inner_text() if name_elem else "N/A"

                    price_elem = await item.query_selector(".a-price-whole")
                    price = await price_elem.inner_text() if price_elem else "N/A"

                    products.append(
                        {
                            "rank": i + 1,
                            "platform": "亚马逊",
                            "keyword": keyword,
                            "name": name.strip()[:60],
                            "price": f"${price}" if price != "N/A" else "N/A",
                            "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    )
                except (ValueError, AttributeError, KeyError):
                    continue

            await context.close()
            print(f"    [AMZ] {keyword}: {len(products)} 件")

        except Exception as e:
            print(f"    [AMZ] {keyword}: 失败")

        return products

    def save_results(self):
        """保存结果"""
        output_file = Path(
            f"top100_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(self.results, f, ensure_ascii=False, indent=2)
        return output_file

    def print_summary(self, output_file):
        """打印汇总"""
        a_count = len([s for s in self.results["stocks"] if s.get("market") == "A股"])
        hk_count = len([s for s in self.results["stocks"] if s.get("market") == "港股"])
        us_count = len([s for s in self.results["stocks"] if s.get("market") == "美股"])
        ec_count = len(self.results["ecommerce"])

        jd_count = len(
            [e for e in self.results["ecommerce"] if e.get("platform") == "京东"]
        )
        amz_count = len(
            [e for e in self.results["ecommerce"] if e.get("platform") == "亚马逊"]
        )

        print("\n" + "=" * 80)
        print(" " * 28 + "数据获取完成")
        print("=" * 80)
        print("【股票市场】")
        print(f"  A股:       {a_count:3d} 只")
        print(f"  港股:       {hk_count:3d} 只")
        print(f"  美股:       {us_count:3d} 只")
        print(f"  股票合计:   {len(self.results['stocks']):3d} 只")
        print("\n【电商市场】")
        print(f"  京东:       {jd_count:3d} 件")
        print(f"  亚马逊:     {amz_count:3d} 件")
        print(f"  电商合计:   {ec_count:3d} 件")
        print("\n【总计】")
        print(f"  总数据:     {len(self.results['stocks']) + ec_count:3d} 条")
        print("=" * 80)
        print(f"文件: {output_file}")
        print("=" * 80)


async def main():
    """主函数"""
    print("=" * 80)
    print(" " * 20 + "热门数据获取系统")
    print(" " * 15 + "股票(100+) + 电商(100+)")
    print("=" * 80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)

    fetcher = DataFetcher()

    # 并行获取
    await asyncio.gather(fetcher.fetch_stocks_async(), fetcher.fetch_ecommerce_async())

    # 保存和汇总
    output_file = fetcher.save_results()
    fetcher.print_summary(output_file)


if __name__ == "__main__":
    asyncio.run(main())
