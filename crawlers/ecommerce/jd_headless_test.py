#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
京东商品爬虫 - 无头模式测试版
尝试各种反爬绕过技术
"""

import sys
import time
import json
import re
import random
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


class JDHeadlessCrawler:
    """京东爬虫 - 无头模式测试"""

    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.page = None

        if not HAS_DRISSION:
            raise ImportError("请安装 DrissionPage: pip install DrissionPage")

    def _init_browser(self):
        """初始化浏览器 - 使用反检测配置"""
        co = ChromiumOptions()

        # 无头模式
        co.headless(True)

        # 设置窗口大小
        co.set_argument("--window-size", "1920,1080")

        # 反检测参数
        co.set_argument("--disable-blink-features", "AutomationControlled")
        co.set_argument("--disable-infobars")
        co.set_argument("--disable-dev-shm-usage")
        co.set_argument("--no-sandbox")
        co.set_argument("--disable-gpu")
        co.set_argument("--disable-web-security")
        co.set_argument("--disable-features", "IsolateOrigins,site-per-process")
        co.set_argument("--allow-running-insecure-content")

        # 设置 User-Agent
        ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        co.set_user_agent(ua)

        self.page = ChromiumPage(co)
        return self.page

    def search(self, keyword: str, max_items: int = 20) -> List[Dict]:
        """搜索商品"""
        if not self.page:
            self._init_browser()

        products = []

        try:
            # 先访问首页获取基础 cookie
            logger.info("访问京东首页...")
            self.page.get("https://www.jd.com")
            time.sleep(random.uniform(2, 4))

            # 搜索
            search_url = (
                f"https://search.jd.com/Search?keyword={quote(keyword)}&enc=utf-8"
            )
            logger.info(f"搜索: {keyword}")
            logger.info(f"URL: {search_url}")

            self.page.get(search_url)
            time.sleep(random.uniform(3, 5))

            # 检查是否被重定向
            current_url = self.page.url
            logger.info(f"当前URL: {current_url}")

            if "passport.jd.com" in current_url or "login" in current_url:
                logger.warning("被重定向到登录页，尝试其他方法...")
                return []

            # 滚动加载
            self._scroll_page()

            # 查找商品
            items = self.page.eles(".gl-item")
            logger.info(f"找到 {len(items)} 个商品")

            for item in items[:max_items]:
                try:
                    product = self._parse_product(item, keyword)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.debug(f"解析失败: {e}")

            # 保存页面源码用于调试
            html = self.page.html
            debug_file = f"jd_debug_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
            with open(debug_file, "w", encoding="utf-8") as f:
                f.write(html[:50000])  # 只保存前50KB
            logger.info(f"页面源码已保存: {debug_file}")

        except Exception as e:
            logger.error(f"爬取失败: {e}")

        return products

    def _scroll_page(self):
        """滚动页面"""
        for _ in range(5):
            self.page.scroll.down(random.randint(500, 1000))
            time.sleep(random.uniform(0.3, 0.8))
        self.page.scroll.to_top()
        time.sleep(1)

    def _parse_product(self, item, keyword: str) -> Optional[Dict]:
        """解析商品"""
        try:
            sku = item.attr("data-sku")
            if not sku:
                return None

            name_elem = item.ele(".p-name em")
            name = name_elem.text if name_elem else ""

            price_elem = item.ele(".p-price i")
            price_text = price_elem.text if price_elem else "0"
            price = float(re.sub(r"[^\d.]", "", price_text)) if price_text else 0.0

            shop_elem = item.ele(".p-shop a")
            shop = shop_elem.text if shop_elem else "京东自营"

            commit_elem = item.ele(".p-commit a")
            commit_text = commit_elem.text if commit_elem else "0"
            comments = int(re.sub(r"\D", "", commit_text)) if commit_text else 0

            return {
                "platform": "京东",
                "product_id": sku,
                "name": name.strip()[:100],
                "keyword": keyword,
                "price": price,
                "shop_name": shop.strip(),
                "sales_count": comments,
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception:
            return None

    def close(self):
        if self.page:
            self.page.quit()
            self.page = None


def main():
    print("=" * 60)
    print("京东爬虫 - 无头模式测试")
    print("=" * 60)

    if not HAS_DRISSION:
        print("[ERROR] 请安装 DrissionPage: pip install DrissionPage")
        sys.exit(1)

    crawler = JDHeadlessCrawler()
    keyword = "手机"

    try:
        products = crawler.search(keyword, max_items=10)

        print(f"\n{'=' * 60}")
        print(f"爬取完成! 共获取 {len(products)} 个商品")
        print(f"{'=' * 60}")

        if products:
            print("\n商品列表:")
            for i, p in enumerate(products[:5], 1):
                print(f"  {i}. [{p['product_id']}] {p['name'][:40]}... - ¥{p['price']}")
        else:
            print("\n未获取到商品，可能的解决方案:")
            print("  1. 使用 --login 模式手动登录")
            print("  2. 检查网络连接")
            print("  3. 等待一段时间后再试")

    finally:
        crawler.close()


if __name__ == "__main__":
    main()
