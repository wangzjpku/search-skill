#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
京东商品爬虫 - 支持 Cookie 持久化
使用 DrissionPage 绕过反爬检测

使用方法:
1. 首次运行: python jd_cookie_crawler.py --login
   会打开浏览器，手动扫码登录京东
2. 后续运行: python jd_cookie_crawler.py
   自动使用保存的 cookie
"""

import sys
import time
import json
import re
import random
import argparse
import logging
from pathlib import Path
from urllib.parse import quote
from datetime import datetime
from typing import List, Dict, Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from DrissionPage import ChromiumPage, ChromiumOptions

    HAS_DRISSION = True
except ImportError:
    HAS_DRISSION = False

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Cookie 文件路径
COOKIE_FILE = Path(__file__).parent.parent.parent / "output" / "jd_cookies.json"


class JDCookieCrawler:
    """京东爬虫 - 支持 Cookie 持久化"""

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    ]

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.headless = self.config.get("headless", True)
        self.timeout = self.config.get("timeout", 30000)
        self.max_pages = self.config.get("max_pages", 3)
        self.page = None

        if not HAS_DRISSION:
            raise ImportError("请安装 DrissionPage: pip install DrissionPage")

    def _init_browser(self, headless: bool = None):
        """初始化浏览器"""
        if headless is None:
            headless = self.headless

        co = ChromiumOptions()
        co.headless(headless)
        co.set_user_agent(random.choice(self.USER_AGENTS))

        # 设置窗口大小
        co.set_argument("--window-size", "1920,1080")

        self.page = ChromiumPage(co)
        return self.page

    def login(self):
        """手动登录京东，保存 Cookie"""
        print("=" * 60)
        print("京东登录模式")
        print("=" * 60)
        print("将打开浏览器，请手动扫码登录京东")
        print("登录成功后，按回车键保存 Cookie 并退出")
        print("=" * 60)

        # 使用有头模式
        self._init_browser(headless=False)

        try:
            # 访问京东首页
            self.page.get("https://www.jd.com")
            time.sleep(2)

            # 点击登录按钮
            login_btn = self.page.ele("text:你好，请登录")
            if login_btn:
                login_btn.click()
                time.sleep(2)

            # 等待用户手动登录
            print("\n请在浏览器中完成登录...")
            input("登录成功后，按回车键继续...")

            # 保存 Cookie
            self._save_cookies()
            print("\n✓ Cookie 已保存!")
            print(f"  文件: {COOKIE_FILE}")

        finally:
            if self.page:
                self.page.quit()

    def _save_cookies(self):
        """保存 Cookie 到文件"""
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)

        cookies = self.page.cookies()
        cookie_data = {
            "cookies": cookies,
            "save_time": datetime.now().isoformat(),
        }

        with open(COOKIE_FILE, "w", encoding="utf-8") as f:
            json.dump(cookie_data, f, ensure_ascii=False, indent=2)

    def _load_cookies(self) -> bool:
        """加载 Cookie"""
        if not COOKIE_FILE.exists():
            logger.warning(f"Cookie 文件不存在: {COOKIE_FILE}")
            logger.warning("请先运行: python jd_cookie_crawler.py --login")
            return False

        try:
            with open(COOKIE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)

            save_time = datetime.fromisoformat(data.get("save_time", "2000-01-01"))
            days_passed = (datetime.now() - save_time).days

            if days_passed > 30:
                logger.warning(f"Cookie 已过期 {days_passed} 天，建议重新登录")

            cookies = data.get("cookies", [])
            for cookie in cookies:
                self.page.set.cookies(cookie)

            logger.info(f"Cookie 加载成功 (保存于 {days_passed} 天前)")
            return True

        except Exception as e:
            logger.error(f"Cookie 加载失败: {e}")
            return False

    def search_products(self, keyword: str, max_items: int = 50) -> List[Dict]:
        """
        搜索京东商品

        Args:
            keyword: 搜索关键词
            max_items: 最大获取数量

        Returns:
            商品列表
        """
        if not self.page:
            self._init_browser()

        products = []

        try:
            # 加载 Cookie
            if not self._load_cookies():
                return []

            # 访问搜索页面
            search_url = (
                f"https://search.jd.com/Search?keyword={quote(keyword)}&enc=utf-8"
            )
            logger.info(f"搜索: {keyword}")
            logger.info(f"URL: {search_url}")

            self.page.get(search_url)
            time.sleep(random.uniform(3, 5))

            # 检查是否被重定向到登录页
            if "passport.jd.com" in self.page.url or "login" in self.page.url:
                logger.error("Cookie 已失效，请重新登录")
                logger.error("运行: python jd_cookie_crawler.py --login")
                return []

            # 滚动加载更多
            self._scroll_page()

            # 解析商品
            items = self.page.eles(".gl-item")
            logger.info(f"找到 {len(items)} 个商品")

            for item in items[:max_items]:
                try:
                    product = self._parse_product(item, keyword)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.debug(f"解析商品失败: {e}")
                    continue

            # 翻页
            current_page = 1
            while len(products) < max_items and current_page < self.max_pages:
                current_page += 1

                next_btn = self.page.ele(".pn-next")
                if next_btn:
                    next_btn.click()
                    time.sleep(random.uniform(3, 5))
                    self._scroll_page()

                    items = self.page.eles(".gl-item")
                    for item in items:
                        if len(products) >= max_items:
                            break
                        try:
                            product = self._parse_product(item, keyword)
                            if product:
                                products.append(product)
                        except:
                            continue

            logger.info(f"共获取 {len(products)} 个商品")

        except Exception as e:
            logger.error(f"爬取失败: {e}")

        return products

    def _parse_product(self, item, keyword: str) -> Optional[Dict]:
        """解析单个商品"""
        try:
            sku = item.attr("data-sku")
            if not sku:
                return None

            name_elem = item.ele(".p-name em")
            name = name_elem.text if name_elem else ""

            price_elem = item.ele(".p-price i")
            price_text = price_elem.text if price_elem else "0"
            price = self._extract_price(price_text)

            shop_elem = item.ele(".p-shop a")
            shop = shop_elem.text if shop_elem else "京东自营"

            commit_elem = item.ele(".p-commit a")
            commit_text = commit_elem.text if commit_elem else "0"
            comments = self._parse_count(commit_text)

            link_elem = item.ele(".p-name a")
            link = link_elem.attr("href") if link_elem else ""
            if link and not link.startswith("http"):
                link = f"https:{link}"

            return {
                "platform": "京东",
                "product_id": sku,
                "name": name.strip()[:100],
                "keyword": keyword,
                "price": price,
                "original_price": price,
                "discount": "",
                "category": "",
                "shop_name": shop.strip(),
                "sales_count": comments,
                "rating": 0.0,
                "tags": "",
                "url": link,
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception:
            return None

    def _scroll_page(self):
        """滚动页面加载更多内容"""
        for _ in range(5):
            self.page.scroll.down(random.randint(500, 1000))
            time.sleep(random.uniform(0.3, 0.8))

        self.page.scroll.to_top()
        time.sleep(1)

    def _extract_price(self, text: str) -> float:
        """提取价格"""
        try:
            price = re.sub(r"[^\d.]", "", str(text))
            return float(price) if price else 0.0
        except (ValueError, TypeError):
            return 0.0

    def _parse_count(self, text: str) -> int:
        """解析数量"""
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

    def close(self):
        """关闭浏览器"""
        if self.page:
            self.page.quit()
            self.page = None

    def run_full_crawl(
        self, keywords: List[str] = None, max_items: int = 50
    ) -> List[Dict]:
        """运行完整爬取"""
        if keywords is None:
            keywords = self.config.get("keywords", ["手机"])

        print("=" * 60)
        print("京东商品爬虫 (Cookie 模式)")
        print("=" * 60)

        all_products = []

        try:
            for keyword in keywords:
                print(f"\n【关键词: {keyword}】")
                products = self.search_products(keyword, max_items)
                all_products.extend(products)
                print(f"  获取 {len(products)} 个商品")

                # 关键词之间延迟
                time.sleep(random.uniform(2, 5))

        finally:
            self.close()

        print(f"\n{'=' * 60}")
        print(f"总计获取: {len(all_products)} 个商品")
        print(f"{'=' * 60}")

        return all_products


def main():
    parser = argparse.ArgumentParser(description="京东商品爬虫 - 支持 Cookie 持久化")
    parser.add_argument(
        "--login", action="store_true", help="手动登录京东并保存 Cookie"
    )
    parser.add_argument(
        "-k",
        "--keywords",
        nargs="+",
        default=["iPhone 15", "华为手机"],
        help="搜索关键词",
    )
    parser.add_argument(
        "-n", "--max-items", type=int, default=20, help="每个关键词最大获取数量"
    )
    parser.add_argument(
        "--headless", action="store_true", help="无头模式（需要有效的 Cookie）"
    )

    args = parser.parse_args()

    if not HAS_DRISSION:
        print("[ERROR] 请安装 DrissionPage:")
        print("  pip install DrissionPage")
        sys.exit(1)

    crawler = JDCookieCrawler({"headless": args.headless})

    if args.login:
        # 登录模式
        crawler.login()
    else:
        # 爬取模式
        products = crawler.run_full_crawl(args.keywords, args.max_items)

        if products:
            # 保存结果
            output_file = f"jd_products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(products, f, ensure_ascii=False, indent=2)
            print(f"\n结果已保存到: {output_file}")

            # 显示前5个商品
            print("\n前5个商品:")
            for i, p in enumerate(products[:5], 1):
                print(f"  {i}. [{p['product_id']}] {p['name'][:40]}... - ¥{p['price']}")


if __name__ == "__main__":
    main()
