"""
电商数据爬虫 - 基于浏览器自动化
使用 Playwright 进行真实浏览器渲染，获取真实数据
"""

import sys
import re
import logging
import asyncio
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from playwright.sync_api import sync_playwright
    import pandas as pd
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    sys.exit(1)

from core.storage import DataStorage

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class BrowserCrawler:
    """浏览器自动化爬虫 - 获取真实电商数据"""

    def __init__(self, config=None, storage=None):
        self.config = config or {}
        self.storage = storage if storage is not None else DataStorage("output/ecommerce")
        self.keywords = self.config.get("keywords", ["手机", "电脑"])
        self.max_pages = self.config.get("max_pages", 2)
        self.timeout = self.config.get("timeout", 30000)

    def _parse_price(self, text):
        """解析价格"""
        if not text:
            return 0.0
        match = re.search(r'[\d,]+\.?\d*', str(text))
        if match:
            price_str = match.group().replace(',', '')
            try:
                return float(price_str)
            except:
                return 0.0
        return 0.0

    def _search_smzdm(self, keywords: str, max_pages: int = 2) -> List[Dict]:
        """搜索什么值得买"""
        products = []
        keywords_encoded = '+'.join(keywords.split())

        print(f"\n[进度] 启动浏览器...")
        print(f"[进度] 正在加载页面...")

        with sync_playwright() as p:
            # 启动浏览器 (非headless模式用于调试)
            print(f"[进度] 打开浏览器窗口...")
            browser = p.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-setuid-sandbox'
                ]
            )

            # 使用单个context和page
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1280, "height": 800}
            )
            page = context.new_page()

            # 设置更真实的浏览器特征
            page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

            print(f"[进度] 访问搜索页面...")

            for page_num in range(1, max_pages + 1):
                url = f"https://search.smzdm.com/?c=home&s={keywords_encoded}&v=b&p={page_num}"
                logger.info(f"请求第 {page_num}/{max_pages} 页: {keywords}")
                print(f"[进度] 正在获取第 {page_num}/{max_pages} 页...")

                try:
                    # 尝试多次
                    for attempt in range(3):
                        print(f"[进度] 加载页面中 (尝试 {attempt+1}/3)...")
                        page.goto(url, timeout=self.timeout, wait_until="domcontentloaded")
                        page.wait_for_timeout(5000)  # 等待JS渲染

                        content = page.content()

                        # 检查是否被验证码拦截
                        if 'tcaptcha' in content or '验证码' in content:
                            print(f"[警告] 被验证码拦截，等待重试...")
                            page.wait_for_timeout(5000)
                            continue
                        break

                    print(f"[进度] 页面加载完成，解析数据...")

                    # 解析商品
                    from bs4 import BeautifulSoup
                    soup = BeautifulSoup(content, 'lxml')

                    # 查找商品列表
                    item_feed = soup.find(id='feed-main-list')
                    if item_feed:
                        items = item_feed.find_all('li')
                        print(f"[进度] 第 {page_num} 页找到 {len(items)} 个商品")

                        for idx, item in enumerate(items):
                            try:
                                product = self._parse_item(item)
                                if product:
                                    product["keyword"] = keywords
                                    products.append(product)
                                    if (idx + 1) % 5 == 0:
                                        print(f"[进度] 已解析 {idx+1}/{len(items)} 个商品...")
                            except Exception as e:
                                logger.debug(f"解析商品失败: {e}")
                                continue
                    else:
                        print(f"[警告] 未找到商品列表")

                except Exception as e:
                    logger.error(f"请求出错: {e}")
                    print(f"[错误] {e}")

            print(f"[进度] 关闭浏览器...")
            browser.close()

        print(f"[完成] 共获取 {len(products)} 条数据")
        return products

    def _parse_item(self, item) -> Dict:
        """解析单个商品"""
        try:
            # 商品标题
            title_block = item.find('h5')
            if not title_block:
                return None

            title_link = title_block.find('a', href=True)
            title = title_link.text.strip() if title_link else ""
            url = title_link['href'] if title_link else ""

            # 价格
            price_elem = title_block.find('div', class_='z-highlight')
            price_text = price_elem.text.strip() if price_elem else ""
            price = self._parse_price(price_text)

            # 描述
            desc_block = item.find('div', class_='feed-block-descripe')
            description = desc_block.text.strip() if desc_block else ""

            # 来源
            footer_block = item.find('span', class_='feed-block-extras')
            shop = ""
            if footer_block:
                shop_span = footer_block.find('span')
                shop = shop_span.text.strip() if shop_span else ""

            # 图片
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
        return self._search_smzdm(keywords, self.max_pages)

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取电商数据 (浏览器自动化)...")
        print("=" * 60)

        start_time = datetime.now()
        all_products = []
        stats = {}

        for keyword in self.keywords:
            print(f"\n【关键词: {keyword}】")
            products = self._search_smzdm(keyword, self.max_pages)
            all_products.extend(products)
            stats[keyword] = len(products)
            print(f"  获取 {len(products)} 条数据")

        if all_products:
            try:
                df = pd.DataFrame(all_products)
                saved_files = self._save_data(df)

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                print(f"\n【数据统计】")
                for keyword, count in stats.items():
                    print(f"  {keyword}: {count} 条")

                print(f"\n✓ 总计获取: {len(all_products)} 条商品数据")
                print("=" * 60)

                self.storage.log_crawl(
                    crawler_type="ecommerce_browser",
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
        csv_path = output_dir / f"products_browser_{timestamp}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        saved_files.append(str(csv_path))

        # JSON
        json_path = output_dir / f"products_browser_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)
        saved_files.append(str(json_path))

        return saved_files


def main():
    """测试入口"""
    print("电商数据爬虫 (浏览器自动化) 启动...")

    config = {
        "keywords": ["手机", "电脑"],
        "max_pages": 1,
    }

    crawler = BrowserCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
