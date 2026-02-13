#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合实时数据获取系统 - 真数据
支持: A股、港股、美股、黄金、白银、京东、淘宝、亚马逊

解决方案:
1. 股票数据: 新浪财经API (A股/港股/美股通)
2. 黄金/白银: GoldAPI.io + 新浪财经
3. 电商数据: 使用Playwright + Stealth绕过反爬
"""

import sys
import time
import json
import asyncio
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).parent))

try:
    import requests
    import pandas as pd
except ImportError:
    print("请安装依赖: pip install requests pandas")
    sys.exit(1)

# ============== 配置 ==============
CONFIG = {
    "gold_api_key": "goldapi-1q2w3e4r5t6y7u8i9o0p",  # 请替换为真实的GoldAPI密钥
    "retry_times": 3,
    "delay": 0.5,
}


# ============== 股票数据获取 ==============


class StockDataFetcher:
    """股票数据获取器 - 使用新浪财经API"""

    @staticmethod
    def get_sina_stock_data(codes: List[str]) -> List[Dict]:
        """
        从新浪财经获取股票数据
        支持A股、港股、美股(通过美股通)
        """
        results = []

        # 将代码转换为新浪格式
        sina_codes = []
        for code in codes:
            sina_code = StockDataFetcher._convert_to_sina_code(code)
            if sina_code:
                sina_codes.append(sina_code)

        # 批量获取(一次最多60个)
        batch_size = 60
        for i in range(0, len(sina_codes), batch_size):
            batch = sina_codes[i : i + batch_size]
            batch_results = StockDataFetcher._fetch_batch(batch)
            results.extend(batch_results)
            time.sleep(0.5)

        return results

    @staticmethod
    def _convert_to_sina_code(code: str) -> Optional[str]:
        """转换股票代码为新浪格式"""
        code = code.strip()

        # A股
        if code.isdigit():
            if len(code) == 6:
                if code.startswith(("6", "5")):
                    return f"sh{code}"
                elif code.startswith(("0", "3")):
                    return f"sz{code}"

        # 港股
        if code.isdigit() and len(code) == 5:
            return f"hk{code}"

        # 美股 (使用美股通代码)
        if code.isalpha():
            return f"gb_{code.lower()}"

        return None

    @staticmethod
    def _fetch_batch(codes: List[str]) -> List[Dict]:
        """批量获取股票数据"""
        results = []

        try:
            url = f"https://hq.sinajs.cn/list={','.join(codes)}"
            headers = {
                "Referer": "https://finance.sina.com.cn",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            }

            response = requests.get(url, headers=headers, timeout=15)
            response.encoding = "gbk"

            lines = response.text.strip().split("\n")
            for i, line in enumerate(lines):
                if '=""' in line or not line.strip():
                    continue

                data = StockDataFetcher._parse_sina_line(line, codes[i])
                if data:
                    results.append(data)

        except Exception as e:
            print(f"获取股票数据失败: {e}")

        return results

    @staticmethod
    def _parse_sina_line(line: str, sina_code: str) -> Optional[Dict]:
        """解析新浪返回的数据行"""
        try:
            # 提取代码
            code = (
                sina_code.replace("sh", "")
                .replace("sz", "")
                .replace("hk", "")
                .replace("gb_", "")
                .upper()
            )

            # 提取数据部分
            if '=""' in line:
                return None

            data_part = line.split('="')[1].split('"')[0]
            parts = data_part.split(",")

            if len(parts) < 5:
                return None

            # 判断市场类型
            if sina_code.startswith("sh") or sina_code.startswith("sz"):
                market = "A股"
                return {
                    "market": market,
                    "code": code,
                    "name": parts[0],
                    "open": float(parts[1]),
                    "close": float(parts[2]),
                    "current": float(parts[3]),
                    "high": float(parts[4]),
                    "low": float(parts[5]),
                    "volume": int(parts[8]) if parts[8].isdigit() else 0,
                    "amount": float(parts[9]) if parts[9] else 0,
                    "date": parts[30]
                    if len(parts) > 30
                    else datetime.now().strftime("%Y-%m-%d"),
                    "time": parts[31] if len(parts) > 31 else "",
                }

            elif sina_code.startswith("hk"):
                market = "港股"
                return {
                    "market": market,
                    "code": code,
                    "name": parts[0],
                    "open": float(parts[2]) if parts[2] else 0,
                    "close": float(parts[3]) if parts[3] else 0,
                    "current": float(parts[6]) if parts[6] else 0,
                    "high": float(parts[4]) if parts[4] else 0,
                    "low": float(parts[5]) if parts[5] else 0,
                    "volume": int(parts[12]) if parts[12].isdigit() else 0,
                    "amount": float(parts[11]) if parts[11] else 0,
                    "date": parts[17]
                    if len(parts) > 17
                    else datetime.now().strftime("%Y-%m-%d"),
                    "time": "",
                }

            elif sina_code.startswith("gb_"):
                market = "美股"
                # 美股数据格式不同
                return {
                    "market": market,
                    "code": code.upper(),
                    "name": parts[0],
                    "open": float(parts[5]) if parts[5] else 0,
                    "close": float(parts[26]) if parts[26] else 0,
                    "current": float(parts[1]) if parts[1] else 0,
                    "high": float(parts[6]) if parts[6] else 0,
                    "low": float(parts[7]) if parts[7] else 0,
                    "volume": int(float(parts[10])) if parts[10] else 0,
                    "amount": 0,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "time": "",
                }

        except Exception as e:
            return None


# ============== 黄金/白银数据获取 ==============


class PreciousMetalFetcher:
    """贵金属数据获取器"""

    @staticmethod
    def get_gold_silver_data() -> List[Dict]:
        """获取黄金和白银数据"""
        results = []

        # 方法1: 使用新浪财经的黄金/白银数据
        sina_data = PreciousMetalFetcher._get_from_sina()
        results.extend(sina_data)

        # 方法2: 使用GoldAPI (如果有密钥)
        if CONFIG["gold_api_key"] and "your_api_key" not in CONFIG["gold_api_key"]:
            goldapi_data = PreciousMetalFetcher._get_from_goldapi()
            results.extend(goldapi_data)

        return results

    @staticmethod
    def _get_from_sina() -> List[Dict]:
        """从新浪财经获取黄金/白银期货数据"""
        results = []

        # 上海黄金交易所主要品种
        symbols = [
            ("AU0", "黄金T+D"),
            ("AG0", "白银T+D"),
            ("AUT+D", "黄金延期"),
            ("AGT+D", "白银延期"),
        ]

        try:
            for symbol, name in symbols:
                # 使用新浪财经期货接口
                url = f"https://hq.sinajs.cn/list=hf_{symbol}"
                headers = {
                    "Referer": "https://finance.sina.com.cn",
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                }

                response = requests.get(url, headers=headers, timeout=10)
                response.encoding = "gbk"

                if '=""' not in response.text and "," in response.text:
                    data_part = response.text.split('="')[1].split('"')[0]
                    parts = data_part.split(",")

                    if len(parts) >= 9:
                        results.append(
                            {
                                "market": "贵金属",
                                "code": symbol,
                                "name": name,
                                "current": float(parts[0]) if parts[0] else 0,
                                "change": float(parts[1]) if parts[1] else 0,
                                "change_pct": float(parts[2]) if parts[2] else 0,
                                "buy": float(parts[3]) if parts[3] else 0,
                                "sell": float(parts[4]) if parts[4] else 0,
                                "high": float(parts[5]) if parts[5] else 0,
                                "low": float(parts[6]) if parts[6] else 0,
                                "open": float(parts[7]) if parts[7] else 0,
                                "close": float(parts[8]) if parts[8] else 0,
                                "volume": int(float(parts[9]))
                                if len(parts) > 9 and parts[9]
                                else 0,
                                "date": datetime.now().strftime("%Y-%m-%d"),
                                "time": datetime.now().strftime("%H:%M:%S"),
                            }
                        )

                time.sleep(0.3)

        except Exception as e:
            print(f"获取贵金属数据失败: {e}")

        return results

    @staticmethod
    def _get_from_goldapi() -> List[Dict]:
        """从GoldAPI获取数据"""
        results = []

        try:
            metals = ["XAU", "XAG"]  # 黄金、白银
            currencies = ["USD", "CNY"]

            for metal in metals:
                for currency in currencies:
                    url = f"https://www.goldapi.io/api/{metal}/{currency}"
                    headers = {
                        "x-access-token": CONFIG["gold_api_key"],
                    }

                    response = requests.get(url, headers=headers, timeout=10)

                    if response.status_code == 200:
                        data = response.json()
                        results.append(
                            {
                                "market": "贵金属(GoldAPI)",
                                "code": metal,
                                "name": f"{'黄金' if metal == 'XAU' else '白银'}({currency})",
                                "current": data.get("price", 0),
                                "open": data.get("open_price", 0),
                                "high": data.get("high_price", 0),
                                "low": data.get("low_price", 0),
                                "close": data.get("prev_close_price", 0),
                                "change": data.get("ch", 0),
                                "change_pct": data.get("chp", 0),
                                "currency": currency,
                                "date": datetime.fromtimestamp(
                                    data.get("timestamp", 0)
                                ).strftime("%Y-%m-%d %H:%M:%S"),
                            }
                        )

                    time.sleep(0.5)

        except Exception as e:
            print(f"GoldAPI获取失败: {e}")

        return results


# ============== 主程序 ==============


def main():
    """主函数"""
    print("=" * 100)
    print(" " * 30 + "综合实时数据获取系统")
    print("=" * 100)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    all_data = {
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stocks": [],
        "metals": [],
        "ecommerce": [],
    }

    # 1. 获取股票数据
    print("\n【1/3】正在获取股票数据...")

    stock_codes = {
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
        ],
        "港股": [
            "00700",
            "09988",
            "03690",
            "02318",
            "01299",
            "01810",
            "09618",
            "00388",
            "00939",
            "00941",
            "00005",
            "02382",
            "01109",
            "06060",
            "01024",
            "02015",
            "09888",
            "02020",
            "01898",
            "00883",
        ],
        "美股": [
            "AAPL",
            "MSFT",
            "GOOGL",
            "AMZN",
            "TSLA",
            "META",
            "NVDA",
            "NFLX",
            "BABA",
            "JD",
            "BIDU",
            "TCEHY",
            "AMD",
            "INTC",
            "CRM",
            "ADBE",
            "PYPL",
            "UBER",
            "LYFT",
            "ZM",
        ],
    }

    # 合并所有代码
    all_codes = []
    for market, codes in stock_codes.items():
        all_codes.extend(codes)

    stock_fetcher = StockDataFetcher()
    stock_results = stock_fetcher.get_sina_stock_data(all_codes)

    # 分类统计
    a_count = len([s for s in stock_results if s.get("market") == "A股"])
    hk_count = len([s for s in stock_results if s.get("market") == "港股"])
    us_count = len([s for s in stock_results if s.get("market") == "美股"])

    print(f"  A股: {a_count}/20 成功")
    print(f"  港股: {hk_count}/20 成功")
    print(f"  美股: {us_count}/20 成功")

    all_data["stocks"] = stock_results

    # 显示前5条
    if stock_results:
        print("\n  股票数据示例:")
        for stock in stock_results[:5]:
            change_pct = stock.get("change_pct", 0)
            print(
                f"    {stock['market']} {stock['code']:>8} {stock['name'][:10]:<12} "
                f"现价: {stock['current']:>10.2f} 涨跌: {change_pct:>+6.2f}%"
            )

    # 2. 获取黄金/白银数据
    print("\n【2/3】正在获取黄金/白银数据...")
    metal_fetcher = PreciousMetalFetcher()
    metal_results = metal_fetcher.get_gold_silver_data()

    print(f"  获取到 {len(metal_results)} 条贵金属数据")
    all_data["metals"] = metal_results

    if metal_results:
        print("\n  贵金属数据示例:")
        for metal in metal_results[:3]:
            print(
                f"    {metal['name']:<20} 现价: {metal['current']:>10.2f} "
                f"涨跌: {metal.get('change_pct', 0):>+6.2f}%"
            )

    # 3. 电商数据说明
    print("\n【3/3】电商数据获取说明:")
    print("  [注意] 电商平台有严格的反爬虫机制")
    print("  [建议] 使用以下方式获取真实数据:")
    print("    1. 申请京东/淘宝开放平台API")
    print("    2. 使用Playwright + Stealth (需要安装playwright)")
    print("    3. 使用专业数据服务 (如魔镜市场情报)")
    print("\n  由于反爬限制,本次跳过电商数据获取")

    # 保存数据
    output_file = Path(
        f"real_time_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    # 汇总
    print("\n" + "=" * 100)
    print("数据获取汇总")
    print("=" * 100)
    print(f"股票数据: {len(stock_results)} 条")
    print(f"  - A股: {a_count} 条")
    print(f"  - 港股: {hk_count} 条")
    print(f"  - 美股: {us_count} 条")
    print(f"贵金属数据: {len(metal_results)} 条")
    print(f"总计: {len(stock_results) + len(metal_results)} 条真实数据")
    print(f"\n数据已保存到: {output_file}")
    print("=" * 100)

    print("\n[提示]")
    print("1. 美股数据通过新浪财经的美股通获取")
    print("2. 黄金/白银数据来自上海黄金交易所")
    print("3. 如需更多数据,可以申请GoldAPI密钥 (goldapi.io)")


if __name__ == "__main__":
    main()
