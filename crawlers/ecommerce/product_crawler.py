"""
电商商品数据爬虫 - 增强版
支持京东、淘宝、拼多多等平台的数据采集
包含反爬虫策略、代理支持和稳定性增强
"""

import sys
import time
import json
import re
import logging
import random
from pathlib import Path
from urllib.parse import quote
from datetime import datetime
from random import uniform
from typing import Optional, Dict, List

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import requests
    from bs4 import BeautifulSoup
    import pandas as pd
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    print("请运行: pip install requests beautifulsoup4 pandas")
    sys.exit(1)

from core.storage import DataStorage

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class EcommerceCrawler:
    """电商商品爬虫 - 增强版，支持代理和多平台"""

    def __init__(self, config=None, storage=None):
        self.config = config or {}
        # 如果提供了 storage 实例则使用，否则创建新的
        self.storage = storage if storage is not None else DataStorage()
        self.keywords = self.config.get("keywords", ["手机"])
        self.max_pages = self.config.get("max_pages", 3)
        self.platforms = self.config.get("platforms", ["京东"])
        self.session = requests.Session()
        self.timeout = self.config.get("timeout", 15)
        self.retry_times = self.config.get("retry_times", 3)

        # 代理配置
        self.proxy_enabled = self.config.get("proxy", {}).get("enabled", False)
        self.proxy_pool = self.config.get("proxy", {}).get("pool", [])
        self.current_proxy_index = 0

        # 设置请求头池
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
        ]

        self.headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "Cache-Control": "max-age=0",
            "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
        }

    def _get_proxies(self) -> Optional[Dict]:
        """获取代理（如果启用）"""
        if not self.proxy_enabled or not self.proxy_pool:
            return None
        proxy = self.proxy_pool[self.current_proxy_index % len(self.proxy_pool)]
        self.current_proxy_index += 1
        if not proxy.startswith("http"):
            proxy = f"http://{proxy}"
        return {"http": proxy, "https": proxy}

    def _request_with_retry(self, url: str, **kwargs) -> Optional[requests.Response]:
        """带重试和代理支持的请求"""
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self.get_random_headers())

        for attempt in range(self.retry_times):
            try:
                proxies = self._get_proxies()
                response = self.session.get(url, proxies=proxies, **kwargs)

                if response.status_code == 200:
                    return response
                elif response.status_code in [429, 403, 503]:
                    logger.warning(f"被限流 ({response.status_code}), 尝试切换策略...")
                    self.random_delay(2, 4)  # 更长的延迟
                else:
                    logger.warning(f"HTTP {response.status_code}")

            except requests.exceptions.ProxyError:
                logger.warning(f"代理错误 (尝试 {attempt + 1}/{self.retry_times})")
            except requests.exceptions.Timeout:
                logger.warning(f"请求超时 (尝试 {attempt + 1}/{self.retry_times})")
            except requests.exceptions.ConnectionError as e:
                logger.warning(f"连接错误: {str(e)[:100]}")
            except Exception as e:
                logger.warning(f"请求错误: {e}")

            if attempt < self.retry_times - 1:
                self.random_delay(1, 3)

        return None

    def close(self):
        """关闭HTTP会话，释放资源"""
        if hasattr(self, "session") and self.session:
            self.session.close()

    def __del__(self):
        """析构时确保关闭会话"""
        self.close()

    def get_random_headers(self):
        """获取随机请求头"""
        headers = self.headers.copy()
        headers["User-Agent"] = random.choice(self.user_agents)
        return headers

    def random_delay(self, min_sec=1.0, max_sec=3.0):
        """随机延迟"""
        delay = uniform(min_sec, max_sec)
        time.sleep(delay)

    def extract_price(self, price_text):
        """提取价格数字"""
        try:
            price = re.sub(r"[^\d.]", "", str(price_text))
            return float(price) if price else 0.0
        except (ValueError, TypeError, AttributeError):
            return 0.0

    def parse_count(self, count_text):
        """解析数量（处理万+）"""
        try:
            text = str(count_text)
            if "万" in text or "万+" in text:
                num = re.sub(r"[^\d.]", "", text)
                return int(float(num) * 10000)
            elif "亿" in text:
                num = re.sub(r"[^\d.]", "", text)
                return int(float(num) * 100000000)
            else:
                num = re.sub(r"\D", "", text)
                return int(num) if num else 0
        except (ValueError, TypeError, AttributeError):
            return 0

    def crawl_jd(self, keyword, max_pages=3):
        """爬取京东商品 - 增强版，支持代理和重试"""
        logger.info(f"开始爬取京东 - 关键词: {keyword}")
        products = []

        # 尝试使用京东移动API（更稳定）
        try:
            logger.info("尝试使用京东移动API...")
            products = self._crawl_jd_mobile_api(keyword, max_pages)
            if products:
                logger.info(f"移动API获取到 {len(products)} 条数据")
                return products
        except Exception as e:
            logger.warning(f"移动API失败: {e}")

        # 尝试苏宁作为备选
        logger.info("尝试使用苏宁获取数据...")
        try:
            sn_products = self._crawl_suning(keyword, max_pages)
            if sn_products:
                logger.info(f"苏宁获取到 {len(sn_products)} 条数据")
                return sn_products
        except Exception as e:
            logger.warning(f"苏宁爬取失败: {e}")

        # 如果移动API失败，尝试网页版
        logger.info("尝试使用京东网页版...")
        try:
            for page in range(1, max_pages + 1):
                logger.info(f"  正在获取第 {page}/{max_pages} 页...")

                # 京东搜索URL - 使用移动端
                url = f"https://so.m.jd.com/ware/search.action?keyword={quote(keyword)}&page={page}"

                # 使用带重试的请求方法
                response = self._request_with_retry(url)

                if response is None:
                    logger.warning(f"页面 {page} 请求失败，跳过")
                    continue

                response.encoding = "utf-8"
                soup = BeautifulSoup(response.text, "html.parser")
                items = soup.select(".goods_item_v2")

                if not items:
                    # 尝试其他选择器
                    items = soup.select(".gl-item")

                if not items:
                    logger.info(f"第 {page} 页没有数据，停止爬取")
                    break

                page_products = []
                for item in items:
                    try:
                        product = self._parse_jd_item_v2(item, keyword)
                        if product:
                            page_products.append(product)
                    except Exception as e:
                        logger.debug(f"解析商品项失败: {e}")
                        continue

                products.extend(page_products)
                logger.info(f"  第 {page} 页获取 {len(page_products)} 条数据")

                # 随机延迟
                self.random_delay(1.5, 3)

        except Exception as e:
            logger.error(f"爬取京东网页版出错: {e}")

        logger.info(f"京东爬取完成: {len(products)} 条数据")
        return products

    def _crawl_suning(self, keyword, max_pages):
        """爬取苏宁商品"""
        products = []
        import requests

        for page in range(1, max_pages + 1):
            url = f"https://search.suning.com/{quote(keyword)}/"

            headers = self.get_random_headers()
            headers["Accept"] = "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"

            try:
                response = requests.get(url, headers=headers, timeout=15)
                if response.status_code != 200:
                    continue

                response.encoding = "utf-8"
                soup = BeautifulSoup(response.text, "html.parser")
                items = soup.select(".item-wrap")

                if not items:
                    items = soup.select(".product-item")

                for item in items:
                    try:
                        # 获取商品ID
                        product_id = item.get("id", "")
                        if not product_id:
                            continue

                        # 获取商品名称
                        name_elem = item.select_one(".title-selling-point a")
                        if not name_elem:
                            name_elem = item.select_one(".item-title a")
                        name = name_elem.get("title", "") or name_elem.get_text(strip=True) if name_elem else ""

                        # 获取价格
                        price_elem = item.select_one(".def-price")
                        if not price_elem:
                            price_elem = item.select_one(".item-price")
                        price_text = price_elem.get_text(strip=True) if price_elem else "0"
                        price = self.extract_price(price_text)

                        # 获取店铺
                        shop_elem = item.select_one(".store-name a")
                        shop_name = shop_elem.get_text(strip=True) if shop_elem else "苏宁自营"

                        # 获取销量
                        sales_elem = item.select_one(".item-review-num")
                        sales_text = sales_elem.get_text(strip=True) if sales_elem else "0"
                        sales = self.parse_count(sales_text)

                        if name:
                            products.append({
                                "platform": "苏宁",
                                "product_id": product_id,
                                "name": name,
                                "keyword": keyword,
                                "price": price,
                                "original_price": price,
                                "discount": "",
                                "category": "",
                                "shop_name": shop_name,
                                "sales_count": sales,
                                "rating": 0,
                                "tags": "",
                                "url": f"https://product.suning.com/{product_id}.html",
                                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            })
                    except Exception as e:
                        logger.debug(f"解析苏宁商品失败: {e}")
                        continue

            except Exception as e:
                logger.warning(f"请求苏宁失败: {e}")

            time.sleep(1)

        return products

    def _crawl_jd_mobile_api(self, keyword, max_pages):
        """使用京东移动API获取数据"""
        import requests

        products = []
        for page in range(1, max_pages + 1):
            # 京东移动搜索API
            url = f"https://api.m.jd.com/client.action?functionId=search&body={{\"keyword\":\"{keyword}\",\"page\":{page},\"pageSize\":20}}&appid=ms_cj助&clientVersion=10.0.0"

            headers = self.get_random_headers()
            headers["Referer"] = "https://m.jd.com/"
            headers["Origin"] = "https://m.jd.com"

            try:
                response = requests.get(url, headers=headers, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if "searchList" in data and "wareInfoList" in data["searchList"]:
                        for item in data["searchList"]["wareInfoList"]:
                            products.append({
                                "platform": "京东",
                                "product_id": item.get("skuId", ""),
                                "name": item.get("name", ""),
                                "keyword": keyword,
                                "price": float(item.get("price", 0)),
                                "original_price": float(item.get("originalPrice", 0)),
                                "discount": item.get("discount", ""),
                                "category": item.get("category", ""),
                                "shop_name": item.get("shopName", "京东"),
                                "sales_count": item.get("comments", 0),
                                "rating": float(item.get("score", 0)),
                                "tags": item.get("tags", ""),
                                "url": f"https://item.m.jd.com/product/{item.get('skuId', '')}.html",
                                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            })
            except Exception as e:
                logger.debug(f"移动API第{page}页失败: {e}")

            time.sleep(0.5)

        return products

    def _parse_jd_item_v2(self, item, keyword):
        """解析京东商品项（新版）"""
        try:
            # 商品ID
            product_id = item.get("data-sku", "")
            if not product_id:
                # 尝试其他方式获取ID
                link = item.select_one("a")
                if link:
                    href = link.get("href", "")
                    import re
                    match = re.search(r'/(\d+)\.html', href)
                    if match:
                        product_id = match.group(1)

            if not product_id:
                return None

            # 商品名称
            name_elem = item.select_one(".p-name a em")
            if not name_elem:
                name_elem = item.select_one(".goods_name")
            name = name_elem.get_text(strip=True) if name_elem else ""

            # 价格
            price_elem = item.select_one(".J_price")
            if not price_elem:
                price_elem = item.select_one(".price")
            price_text = price_elem.get_text(strip=True) if price_elem else "0"
            price = self.extract_price(price_text)

            # 店铺
            shop_elem = item.select_one(".p-shop a")
            shop_name = shop_elem.get_text(strip=True) if shop_elem else "京东"

            return {
                "platform": "京东",
                "product_id": product_id,
                "name": name,
                "keyword": keyword,
                "price": price,
                "original_price": price,
                "discount": "",
                "category": "",
                "shop_name": shop_name,
                "sales_count": 0,
                "rating": 0,
                "tags": "",
                "url": f"https://item.jd.com/{product_id}.html",
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception as e:
            logger.debug(f"解析商品项时出错: {e}")
            return None

    def _parse_jd_item(self, item, keyword):
        """解析京东商品项"""
        try:
            # 商品ID
            product_id = item.get("data-sku", "")
            if not product_id:
                return None

            # 商品名称
            name_elem = item.select_one(".p-name a em")
            name = name_elem.get_text(strip=True) if name_elem else ""

            # 价格
            price_elem = item.select_one(".p-price .J_price")
            if not price_elem:
                price_elem = item.select_one(".p-price i")
            price_text = price_elem.get_text(strip=True) if price_elem else "0"
            price = self.extract_price(price_text)

            # 店铺
            shop_elem = item.select_one(".p-shop a")
            shop_name = shop_elem.get_text(strip=True) if shop_elem else "京东自营"

            # 评论数
            comment_elem = item.select_one(".p-commit a")
            comment_text = comment_elem.get_text(strip=True) if comment_elem else "0"
            comments = self.parse_count(comment_text)

            # 图标标签（自营、旗舰店等）
            icons = item.select(".p-icons i")
            tags = [icon.get_text(strip=True) for icon in icons]

            # 链接
            link = f"https://item.jd.com/{product_id}.html"

            return {
                "platform": "京东",
                "product_id": product_id,
                "name": name,
                "keyword": keyword,
                "price": price,
                "original_price": price,
                "discount": "",
                "category": "",
                "shop_name": shop_name,
                "sales_count": comments,
                "rating": 0,
                "tags": "|".join(tags),
                "url": link,
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception as e:
            logger.debug(f"解析商品项时出错: {e}")
            return None

    def crawl_taobao_sample(self, keyword, max_pages=3):
        """
        淘宝爬虫 - 暂不可用
        淘宝需要登录验证和验证码处理，建议使用Selenium或Playwright
        此方法返回空列表，需要真实实现请参考jd_stealth_crawler.py
        """
        logger.warning(f"淘宝爬虫暂不可用 - 关键词: {keyword}")
        logger.info("提示: 淘宝需要登录验证和验证码处理，如需使用请使用Selenium/Playwright")

        # 返回空列表而不是模拟数据，避免误导
        return []

        # 返回示例数据结构
        sample_data = [
            {
                "platform": "淘宝",
                "product_id": f"tb_{keyword}_{i}",
                "name": f"{keyword} 商品示例 {i}",
                "keyword": keyword,
                "price": 999.0 + i * 100,
                "original_price": 1299.0 + i * 100,
                "discount": "8折",
                "category": keyword,
                "shop_name": f"示例店铺{i}",
                "sales_count": 1000 + i * 500,
                "rating": 4.8,
                "tags": "",
                "url": f"https://item.taobao.com/item.htm?id={i}",
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            for i in range(5)
        ]

        return sample_data

    def crawl_pdd_sample(self, keyword, max_pages=3):
        """
        拼多多爬虫 - 暂不可用
        拼多多有严格的反爬机制，需要特殊处理
        此方法返回空列表
        """
        logger.warning(f"拼多多爬虫暂不可用 - 关键词: {keyword}")
        logger.info("提示: 拼多多有严格反爬机制，如需使用请使用专用方案")

        # 返回空列表而不是模拟数据
        return []

        sample_data = [
            {
                "platform": "拼多多",
                "product_id": f"pdd_{keyword}_{i}",
                "name": f"{keyword} 商品示例 {i}",
                "keyword": keyword,
                "price": 599.0 + i * 50,
                "original_price": 899.0 + i * 50,
                "discount": "拼单价",
                "category": keyword,
                "shop_name": f"拼购店铺{i}",
                "sales_count": 5000 + i * 1000,
                "rating": 4.5,
                "tags": "百亿补贴",
                "url": f"https://mobile.yangkeduo.com/goods.html?goods_id={i}",
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            for i in range(5)
        ]

        return sample_data

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取电商数据...")
        print("=" * 60)

        start_time = datetime.now()
        all_products = []
        stats = {}

        for keyword in self.keywords:
            print(f"\n【关键词: {keyword}】")
            keyword_products = []

            # 京东
            if "京东" in self.platforms:
                jd_products = self.crawl_jd(keyword, self.max_pages)
                keyword_products.extend(jd_products)
                stats[f"京东-{keyword}"] = len(jd_products)
                self.random_delay(2, 4)

            # 淘宝（示例）
            if "淘宝" in self.platforms:
                tb_products = self.crawl_taobao_sample(keyword, self.max_pages)
                keyword_products.extend(tb_products)
                stats[f"淘宝-{keyword}"] = len(tb_products)
                self.random_delay(1, 2)

            # 拼多多（示例）
            if "拼多多" in self.platforms:
                pdd_products = self.crawl_pdd_sample(keyword, self.max_pages)
                keyword_products.extend(pdd_products)
                stats[f"拼多多-{keyword}"] = len(pdd_products)

            all_products.extend(keyword_products)
            print(f"  关键词 '{keyword}' 共获取 {len(keyword_products)} 条数据")

        # 保存数据
        print("\n" + "-" * 60)
        print("正在保存数据...")

        if all_products:
            try:
                saved_files = self.storage.save_product_data(
                    all_products,
                    formats=self.config.get("output_format", ["csv", "json"]),
                )

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                # 打印统计
                print(f"\n【数据统计】")
                for platform_key, count in stats.items():
                    print(f"  {platform_key}: {count} 条")

                # 记录日志
                self.storage.log_crawl(
                    crawler_type="ecommerce",
                    status="success",
                    records_count=len(all_products),
                    message=f"关键词: {', '.join(self.keywords)}; 平台: {', '.join(self.platforms)}",
                    start_time=start_time,
                )

                print(f"\n✓ 总计获取: {len(all_products)} 条商品数据")
                print("=" * 60)
                return True

            except Exception as e:
                logger.error(f"保存数据失败: {e}")
                self.storage.log_crawl(
                    crawler_type="ecommerce",
                    status="failed",
                    records_count=0,
                    message=f"保存失败: {e}",
                    start_time=start_time,
                )
                return False
        else:
            print("\n✗ 未获取到任何商品数据")
            self.storage.log_crawl(
                crawler_type="ecommerce",
                status="failed",
                records_count=0,
                message="未获取到数据",
                start_time=start_time,
            )
            return False


def main():
    """独立运行入口"""
    print("电商数据爬虫启动...")

    config = {
        "keywords": ["手机", "耳机"],
        "platforms": ["京东"],
        "max_pages": 2,
        "output_format": ["csv", "json"],
    }

    crawler = EcommerceCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
