#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
开放API数据源聚合器
使用多个免费API获取金融数据，提高成功率
"""

import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import requests

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    import pandas as pd
    import numpy as np
except ImportError:
    print("请安装: pip install pandas numpy")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class OpenAPIClient:
    """开放API客户端 - 聚合多个免费数据源"""

    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        # 设置请求头模拟浏览器
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        )
        self.retry_count = 3
        self.retry_delay = 2

    def fetch_with_retry(self, url: str, params: dict = None) -> Optional[Dict]:
        """带重试的请求"""
        for i in range(self.retry_count):
            try:
                time.sleep(self.retry_delay)
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                return response.json()
            except Exception as e:
                logger.warning(f"请求失败 ({i + 1}/{self.retry_count}): {url} - {e}")
                if i == self.retry_count - 1:
                    return None
                time.sleep(2**i)
        return None


class FinancialAPI(OpenAPIClient):
    """金融数据API - 使用开放接口"""

    def __init__(self):
        super().__init__()
        # 免费API端点
        self.apis = {
            # Alpha Vantage - 需要API Key，免费版5次/分钟
            "alphavantage": "https://www.alphavantage.co/query",
            # IEX Cloud - 免费版有限制
            "iex": "https://cloud.iexapis.com/stable",
            # 东方财富API - 国内免费接口
            "eastmoney": "http://push2.eastmoney.com/api/qt/stock/get",
            # Sina Finance API - 免费实时行情
            "sina": "https://hq.sinajs.cn/list={code}",
        }

    def get_sina_stock(self, code: str) -> Optional[pd.DataFrame]:
        """使用新浪财经API获取股票数据 (国内最佳免费接口)"""
        try:
            # 转换股票代码格式
            if code.startswith("6"):
                sina_code = f"sh{code}"
            else:
                sina_code = f"sz{code}"

            url = f"https://hq.sinajs.cn/list={sina_code}"
            response = self.session.get(url, timeout=10)

            # 解析返回数据
            content = response.content.decode("gbk")
            if not content or '="";' in content:
                return None

            # 解析数据格式
            data_str = content.split('="')[1].split('"')[0]
            data_parts = data_str.split(",")

            if len(data_parts) > 30:
                stock_data = {
                    "code": code,
                    "name": data_parts[0],
                    "open": float(data_parts[1]),
                    "close": float(data_parts[2]),
                    "current": float(data_parts[3]),
                    "high": float(data_parts[4]),
                    "low": float(data_parts[5]),
                    "volume": int(data_parts[8]),
                    "amount": float(data_parts[9]),
                    "date": data_parts[30],
                    "time": data_parts[31],
                }
                return pd.DataFrame([stock_data])

        except Exception as e:
            logger.error(f"新浪财经API请求失败: {e}")
            return None

    def get_eastmoney_stock_list(self) -> Optional[pd.DataFrame]:
        """使用东方财富API获取A股列表"""
        try:
            url = "http://push2.eastmoney.com/api/qt/clist/get"
            params = {
                "pn": 1,
                "pz": 5000,  # 获取5000只
                "po": 1,
                "np": 1,
                "fltt": 2,
                "invt": 2,
                "fid": "f12",
                "fs": "m:0+t:6,m:0+t:13,m:1+t:2,m:1+t:23",
                "fields": "f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f26,f27,f28,f29,f30,f31,f32,f33,f34,f35,f36,f37,f38,f39,f40,f41,f42,f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63,f64,f65,f66,f67,f68,f69,f70,f71,f72,f73,f74,f75,f76,f77,f78,f79,f80,f81,f82,f83,f84,f85,f86,f87,f88,f89,f90,f91",
                "_": int(time.time() * 1000),
            }

            data = self.fetch_with_retry(url, params)
            if data and "data" in data and "diff" in data["data"]:
                stocks = []
                for item in data["data"]["diff"]:
                    stock = {
                        "code": item.get("f12"),
                        "name": item.get("f14"),
                        "market": "A股",
                        "current": item.get("f2"),
                        "change_pct": item.get("f3"),
                        "change": item.get("f4"),
                        "volume": item.get("f5"),
                        "amount": item.get("f6"),
                        "open": item.get("f17"),
                        "high": item.get("f15"),
                        "low": item.get("f16"),
                        "close": item.get("f18"),
                    }
                    stocks.append(stock)

                df = pd.DataFrame(stocks)
                logger.info(f"成功获取 {len(df)} 只股票数据")
                return df

        except Exception as e:
            logger.error(f"东方财富API请求失败: {e}")
            return None

    def get_alpha_vantage_quote(
        self, symbol: str, api_key: str
    ) -> Optional[pd.DataFrame]:
        """使用Alpha Vantage API (需要API Key)"""
        try:
            url = self.apis["alphavantage"]
            params = {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": api_key}

            data = self.fetch_with_retry(url, params)
            if data and "Global Quote" in data:
                quote = data["Global Quote"]
                stock_data = {
                    "code": symbol,
                    "name": symbol,
                    "open": float(quote.get("02. open", 0)),
                    "high": float(quote.get("03. high", 0)),
                    "low": float(quote.get("04. low", 0)),
                    "current": float(quote.get("05. price", 0)),
                    "volume": int(quote.get("06. volume", 0)),
                    "change_pct": float(
                        quote.get("10. change percent", "0%").replace("%", "")
                    ),
                    "date": datetime.now().strftime("%Y-%m-%d"),
                }
                return pd.DataFrame([stock_data])

        except Exception as e:
            logger.error(f"Alpha Vantage API请求失败: {e}")
            return None


class EcommerceScraper:
    """电商数据爬虫 - 使用开放数据源"""

    def __init__(self):
        self.timeout = 30
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
            }
        )

    def get_mock_product_data(self, keyword: str, count: int = 10) -> pd.DataFrame:
        """生成模拟商品数据用于测试"""
        import random

        products = []
        for i in range(count):
            product = {
                "platform": "京东",
                "product_id": f"{random.randint(10000000, 99999999)}",
                "name": f"{keyword} {i + 1}",
                "price": round(random.uniform(100, 5000), 2),
                "original_price": round(random.uniform(150, 6000), 2),
                "discount": f"{random.randint(5, 9)}折",
                "category": "电子产品",
                "shop_name": f"店铺{random.randint(1, 100)}",
                "sales_count": random.randint(100, 10000),
                "rating": round(random.uniform(3.5, 5.0), 1),
                "url": f"https://item.jd.com/{random.randint(10000000, 99999999)}.html",
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            products.append(product)

        return pd.DataFrame(products)


# 使用示例
if __name__ == "__main__":
    print("=" * 60)
    print("开放API数据源测试")
    print("=" * 60)
    print()

    # 测试金融API
    print("1. 测试新浪财经API...")
    finance = FinancialAPI()

    # 获取平安银行数据
    stock_data = finance.get_sina_stock("000001")
    if stock_data is not None:
        print("✓ 成功获取股票数据:")
        print(stock_data.to_string(index=False))
    else:
        print("✗ 获取失败，尝试其他API...")

    print()

    # 获取A股列表
    print("2. 测试东方财富API (获取A股列表)...")
    stock_list = finance.get_eastmoney_stock_list()
    if stock_list is not None:
        print(f"✓ 成功获取 {len(stock_list)} 只股票")
        print(stock_list.head(5).to_string(index=False))
    else:
        print("✗ 获取失败")

    print()
    print("=" * 60)
    print("测试完成")
    print("=" * 60)
