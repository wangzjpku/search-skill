"""
电商数据爬虫 - 基于smzdm.com (什么值得买)
参考: https://github.com/andrewhoulbrook/chinese-ecommerce-monitoring
这是一个中国电商聚合网站，可以获取真实商品数据
"""

import sys
import time
import re
import random
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import requests
    from bs4 import BeautifulSoup
    import pandas as pd
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    sys.exit(1)

from core.storage import DataStorage

# 尝试导入反爬虫模块
try:
    from crawlers.anti_crawler import AntiCrawlerBypass
    HAS_ANTI_CRAWLER = True
except ImportError:
    HAS_ANTI_CRAWLER = False

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class SmzdmCrawler:
    """什么值得买爬虫 - 获取真实电商数据"""

    # User-Agent池
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    ]

    def __init__(self, config=None, storage=None):
        self.config = config or {}
        self.storage = storage if storage is not None else DataStorage("output/ecommerce")
        self.keywords = self.config.get("keywords", ["手机", "电脑"])
        self.max_pages = self.config.get("max_pages", 3)
        self.timeout = self.config.get("timeout", 15)

        # 初始化反爬虫绕过器
        self.bypass = None
        if HAS_ANTI_CRAWLER:
            self.bypass = AntiCrawlerBypass({
                "min_delay": 2,
                "max_delay": 4,
            })

    def _get_headers(self):
        """获取随机请求头"""
        return {
            "User-Agent": random.choice(self.USER_AGENTS),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }

    def _random_delay(self):
        """随机延迟"""
        time.sleep(random.uniform(1, 3))

    def _parse_price(self, text):
        """解析价格"""
        if not text:
            return 0.0
        # 提取价格数字
        match = re.search(r'[\d,]+\.?\d*', str(text))
        if match:
            price_str = match.group().replace(',', '')
            try:
                return float(price_str)
            except:
                return 0.0
        return 0.0

    def _search(self, keywords: str, max_pages: int = 3) -> List[Dict]:
        """
        搜索商品

        Args:
            keywords: 搜索关键词
            max_pages: 最大页数

        Returns:
            商品列表
        """
        products = []
        keywords_encoded = '+'.join(keywords.split())

        for page in range(1, max_pages + 1):
            self._random_delay()

            # 构建搜索URL
            url = f"https://search.smzdm.com/?c=home&s={keywords_encoded}&v=b&p={page}"

            try:
                logger.info(f"请求第 {page}/{max_pages} 页: {keywords}")

                # 使用反爬虫绕过器
                if self.bypass:
                    response = self.bypass.get(url, session_method="curl_cffi", timeout=self.timeout)
                else:
                    response = requests.get(url, headers=self._get_headers(), timeout=self.timeout)

                if response is None or response.status_code != 200:
                    logger.warning(f"请求失败: {response.status_code if response else 'No response'}")
                    continue

                soup = BeautifulSoup(response.content, 'lxml')

                # 找到商品列表
                item_feed = soup.find(id='feed-main-list')
                if not item_feed:
                    logger.warning("未找到商品列表")
                    continue

                items = item_feed.find_all('li')

                for item in items:
                    try:
                        product = self._parse_item(item)
                        if product:
                            product["keyword"] = keywords
                            products.append(product)
                    except Exception as e:
                        logger.debug(f"解析商品失败: {e}")
                        continue

                logger.info(f"第 {page} 页获取 {len(items)} 个商品")

            except Exception as e:
                logger.error(f"请求出错: {e}")
                continue

        return products

    def _parse_item(self, item) -> Dict:
        """解析单个商品"""
        try:
            # 商品标题
            title_block = item.find('h5')
            if not title_block:
                return None

            # 商品名称
            title_link = title_block.find('a', href=True)
            title = title_link.text.strip() if title_link else ""

            # 商品URL
            url = title_link['href'] if title_link else ""

            # 价格
            price_elem = title_block.find('div', class_='z-highlight')
            price_text = price_elem.text.strip() if price_elem else ""
            price = self._parse_price(price_text)

            # 描述
            desc_block = item.find('div', class_='feed-block-descripe')
            description = desc_block.text.strip() if desc_block else ""

            # 来源平台/店铺
            footer_block = item.find('span', class_='feed-block-extras')
            shop = ""
            if footer_block:
                shop_span = footer_block.find('span')
                shop = shop_span.text.strip() if shop_span else ""

            # 商品图片
            img_elem = item.find('img')
            image_url = ""
            if img_elem:
                src = img_elem.get('src', '')
                if src:
                    image_url = "http:" + src if not src.startswith('http') else src

            # 来源链接
            source_url = ""
            link_btn = item.find('div', class_='feed-link-btn')
            if link_btn:
                link_a = link_btn.find('a', href=True)
                if link_a:
                    source_url = link_a['href']

            return {
                "platform": shop if shop else "smzdm",
                "product_id": "",
                "name": title,
                "keyword": "",
                "price": price,
                "original_price": price,
                "discount": "",
                "category": "",
                "shop_name": shop,
                "sales_count": 0,
                "rating": 0,
                "tags": "",
                "description": description,
                "image_url": image_url,
                "url": url,
                "source_url": source_url,
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }

        except Exception as e:
            logger.debug(f"解析商品项失败: {e}")
            return None

    def crawl(self, keywords: str = None) -> List[Dict]:
        """爬取商品数据"""
        keywords = keywords or self.keywords[0] if self.keywords else "手机"
        return self._search(keywords, self.max_pages)

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取电商数据 (什么值得买)...")
        print("=" * 60)

        start_time = datetime.now()
        all_products = []
        stats = {}

        for keyword in self.keywords:
            print(f"\n【关键词: {keyword}】")
            products = self._search(keyword, self.max_pages)
            all_products.extend(products)
            stats[keyword] = len(products)
            print(f"  获取 {len(products)} 条数据")

        # 保存数据
        if all_products:
            try:
                df = pd.DataFrame(all_products)
                saved_files = self._save_data(df)

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                # 打印统计
                print(f"\n【数据统计】")
                for keyword, count in stats.items():
                    print(f"  {keyword}: {count} 条")

                print(f"\n✓ 总计获取: {len(all_products)} 条商品数据")
                print("=" * 60)

                self.storage.log_crawl(
                    crawler_type="ecommerce_smzdm",
                    status="success",
                    records_count=len(all_products),
                    start_time=start_time,
                )

                return True

            except Exception as e:
                logger.error(f"保存数据失败: {e}")
                return False
        else:
            print("\n✗ 未获取到任何商品数据")
            return False

    def _save_data(self, df):
        """保存数据"""
        import json

        output_dir = Path("output/ecommerce")
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_files = []

        # CSV
        csv_path = output_dir / f"products_{timestamp}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        saved_files.append(str(csv_path))

        # JSON
        json_path = output_dir / f"products_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)
        saved_files.append(str(json_path))

        return saved_files


def main():
    """测试入口"""
    print("电商数据爬虫 (什么值得买) 启动...")

    config = {
        "keywords": ["手机", "电脑", "耳机"],
        "max_pages": 2,
    }

    crawler = SmzdmCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
