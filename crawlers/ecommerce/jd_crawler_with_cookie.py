"""
电商爬虫 - 带Cookie支持
使用示例：
    python jd_crawler_with_cookie.py
"""

import sys
import re
import json
import time
import random
import logging
from pathlib import Path
from typing import List, Dict, Optional

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

import requests
from bs4 import BeautifulSoup
import pandas as pd

# 导入Cookie管理器
sys.path.insert(0, str(Path(__file__).parent))
from config.cookie_manager import CookieManager

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class JDCrawlerWithCookie:
    """京东爬虫 - 需要Cookie支持"""

    BASE_URL = "https://search.jd.com/Search"

    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    ]

    def __init__(self):
        self.session = requests.Session()
        self._update_headers()

    def _update_headers(self):
        """更新请求头"""
        self.session.headers.update({
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        })

    def _set_cookie(self, cookie_string: str):
        """设置Cookie"""
        # 解析Cookie字符串
        for item in cookie_string.split(';'):
            item = item.strip()
            if '=' in item:
                key, value = item.split('=', 1)
                self.session.cookies.set(key, value)

    def search(self, keyword: str, page: int = 1) -> List[Dict]:
        """搜索商品"""
        products = []

        params = {
            "keyword": keyword,
            "enc": "utf-8",
            "page": page,
            "s": (page - 1) * 30 + 1,
        }

        # 获取Cookie
        cookie_header = CookieManager.get_cookie_header("jd")

        if cookie_header and cookie_header.get("Cookie"):
            self._set_cookie(cookie_header["Cookie"])
            logger.info("使用已配置的Cookie")
        else:
            logger.warning("未配置Cookie，可能无法获取数据")

        try:
            response = self.session.get(
                self.BASE_URL,
                params=params,
                timeout=15
            )

            if response.status_code != 200:
                logger.warning(f"请求失败: {response.status_code}")
                return products

            soup = BeautifulSoup(response.content, 'lxml')

            # 尝试多种选择器
            items = soup.select('li.gl-item') or soup.select('.goods-list-v2 .gl-item')

            if not items:
                logger.warning("未找到商品列表，可能需要更新选择器")
                # 打印部分HTML用于调试
                print("页面内容片段:", str(soup)[:500])
                return products

            for item in items:
                try:
                    product = self._parse_item(item)
                    if product:
                        products.append(product)
                except Exception as e:
                    logger.debug(f"解析商品失败: {e}")
                    continue

            logger.info(f"第{page}页获取 {len(products)} 个商品")

        except Exception as e:
            logger.error(f"请求出错: {e}")

        return products

    def _parse_item(self, item) -> Optional[Dict]:
        """解析单个商品"""
        try:
            # 商品ID
            sku_elem = item.select_one('[data-sku]')
            sku = sku_elem.get('data-sku', '') if sku_elem else ''

            # 商品名称
            title_elem = item.select_one('.p-name em') or item.select_one('.goods-name')
            title = title_elem.text.strip() if title_elem else ''

            # 价格
            price_elem = item.select_one('.p-price strong i') or item.select_one('.price')
            price_text = price_elem.text if price_elem else '0'
            price = self._parse_price(price_text)

            # 店铺
            shop_elem = item.select_one('.p-shop a') or item.select_one('.shop-name')
            shop = shop_elem.text.strip() if shop_elem else ''

            # 图片
            img_elem = item.select_one('.p-img img')
            img_url = img_elem.get('src', '') or img_elem.get('data-lazy-img', '') if img_elem else ''

            if not title:
                return None

            return {
                "platform": "京东",
                "product_id": sku,
                "name": title,
                "price": price,
                "original_price": price,
                "shop_name": shop,
                "image_url": f"https:{img_url}" if img_url.startswith('//') else img_url,
                "url": f"https://item.jd.com/{sku}.html",
                "crawl_time": "",
            }

        except Exception as e:
            logger.debug(f"解析失败: {e}")
            return None

    def _parse_price(self, text: str) -> float:
        """解析价格"""
        match = re.search(r'[\d,]+\.?\d*', text)
        if match:
            return float(match.group().replace(',', ''))
        return 0.0


def main():
    """主函数"""
    print("=" * 70)
    print("京东爬虫 (需要Cookie)")
    print("=" * 70)

    # 显示Cookie状态
    print("\nCookie状态:")
    status = CookieManager.list_platforms()
    jd_status = status.get("京东", False)
    print(f"  京东: {'✓ 已配置' if jd_status else '✗ 未配置'}")

    if not jd_status:
        print("""
未配置Cookie，获取数据可能受限。

请先配置Cookie:
1. 登录京东网站 (https://www.jd.com)
2. 按 F12 打开开发者工具
3. 切换到 Application → Cookies → jd.com
4. 复制Cookie值（或者在Console中执行: copy(document.cookie)）
5. 运行配置命令:
   python -c "from crawlers.config.cookie_manager import CookieManager; \\
              CookieManager.add_cookie('jd', '粘贴您的Cookie')"
""")

    # 搜索测试
    keyword = "手机"
    print(f"\n搜索关键词: {keyword}")

    crawler = JDCrawlerWithCookie()
    products = crawler.search(keyword, page=1)

    if products:
        print(f"\n获取到 {len(products)} 个商品:")
        for i, p in enumerate(products[:5], 1):
            print(f"  {i}. {p.get('name', '')[:40]} - ¥{p.get('price', 0)}")
    else:
        print("\n未能获取到商品数据")

    print("\n" + "=" * 70)


if __name__ == "__main__":
    main()
