#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
终极综合数据获取系统 v2.0
支持: A股、港股、美股、黄金、白银 (全部真实数据)

数据源:
- 股票: 新浪财经API (A股/港股/美股通)
- 黄金/白银: 上海期货交易所 + COMEX
- 电商: 需要Playwright或官方API

使用方法:
    python ultimate_data_fetcher.py
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional

sys.path.insert(0, str(Path(__file__).parent))

try:
    import requests
except ImportError:
    print("[ERROR] 请先安装依赖: pip install requests")
    sys.exit(1)


# ============== 股票数据获取器 ==============
class StockFetcher:
    """股票数据获取器"""

    @staticmethod
    def fetch(codes_config: Dict[str, List[str]]) -> List[Dict]:
        """
        获取股票数据

        Args:
            codes_config: {'A股': ['000001', ...], '港股': ['00700', ...], '美股': ['AAPL', ...]}

        Returns:
            股票数据列表
        """
        results = []

        for market, codes in codes_config.items():
            print(f"\n  [{market}] 获取 {len(codes)} 只股票...")

            for code in codes:
                data = StockFetcher._fetch_single(code, market)
                if data:
                    results.append(data)
                time.sleep(0.3)  # 避免请求过快

            success_count = len([r for r in results if r.get("market") == market])
            print(f"  [{market}] 成功: {success_count}/{len(codes)}")

        return results

    @staticmethod
    def _fetch_single(code: str, market: str) -> Optional[Dict]:
        """获取单只股票数据"""
        try:
            # 转换代码格式
            if market == "A股":
                if code.startswith(("6", "5")):
                    sina_code = f"sh{code}"
                else:
                    sina_code = f"sz{code}"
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

            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = "gbk"

            if '=""' in response.text or not response.text.strip():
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
                    "time": parts[31] if len(parts) > 31 else "",
                }

            elif market == "港股" and len(parts) > 5:
                return {
                    "market": market,
                    "code": code,
                    "name": parts[0],
                    "open": float(parts[2]) if parts[2] else 0,
                    "close": float(parts[3]) if parts[3] else 0,
                    "current": float(parts[6]) if parts[6] else 0,
                    "high": float(parts[4]) if parts[4] else 0,
                    "low": float(parts[5]) if parts[5] else 0,
                    "volume": int(float(parts[12])) if parts[12] else 0,
                    "amount": float(parts[11]) if parts[11] else 0,
                    "date": parts[17]
                    if len(parts) > 17
                    else datetime.now().strftime("%Y-%m-%d"),
                    "time": "",
                }

            elif market == "美股" and len(parts) >= 5:
                # 美股格式: 名称,当前价,涨跌幅,时间,涨跌额,开盘价,最高价,最低价...
                current = float(parts[1]) if parts[1] else 0
                change_pct = float(parts[2]) if parts[2] else 0
                change = float(parts[4]) if parts[4] else 0
                date_time = parts[3] if len(parts) > 3 else ""

                # 解析日期时间
                date_str = ""
                time_str = ""
                if " " in date_time:
                    date_str, time_str = date_time.split(" ", 1)

                return {
                    "market": market,
                    "code": code.upper(),
                    "name": parts[0] if parts else code,
                    "current": current,
                    "change": change,
                    "change_pct": change_pct,
                    "date": date_str or datetime.now().strftime("%Y-%m-%d"),
                    "time": time_str,
                }

        except Exception as e:
            pass

        return None


# ============== 贵金属数据获取器 ==============
class MetalFetcher:
    """贵金属数据获取器"""

    @staticmethod
    def fetch() -> List[Dict]:
        """获取黄金/白银数据"""
        results = []

        # 上海期货交易所
        sge_contracts = [
            ("AU0", "沪金连续", "黄金", "元/克"),
            ("AG0", "沪银连续", "白银", "元/千克"),
        ]

        headers = {
            "Referer": "https://finance.sina.com.cn",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }

        for code, name, category, unit in sge_contracts:
            try:
                url = f"https://hq.sinajs.cn/list=nf_{code}"
                response = requests.get(url, headers=headers, timeout=10)
                response.encoding = "gbk"

                if '=""' in response.text or len(response.text) < 30:
                    continue

                data_str = response.text.split('="')[1].split('"')[0]
                parts = data_str.split(",")

                if len(parts) >= 10:
                    current = float(parts[2]) if parts[2] else 0
                    close = float(parts[6]) if parts[6] else 0
                    change = current - close
                    change_pct = (change / close * 100) if close else 0

                    results.append(
                        {
                            "market": "贵金属(国内)",
                            "category": category,
                            "code": code,
                            "name": name,
                            "current": current,
                            "open": float(parts[5]) if parts[5] else 0,
                            "close": close,
                            "high": float(parts[3]) if parts[3] else 0,
                            "low": float(parts[4]) if parts[4] else 0,
                            "change": change,
                            "change_pct": change_pct,
                            "volume": int(float(parts[10])) if parts[10] else 0,
                            "unit": unit,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "source": "上海期货交易所",
                        }
                    )

            except Exception as e:
                pass

        # COMEX国际黄金/白银
        comex_symbols = [
            ("GC", "COMEX黄金", "黄金", "美元/盎司"),
            ("SI", "COMEX白银", "白银", "美元/盎司"),
        ]

        for code, name, category, unit in comex_symbols:
            try:
                url = f"https://hq.sinajs.cn/list=hf_{code}"
                response = requests.get(url, headers=headers, timeout=10)
                response.encoding = "gbk"

                if '=""' in response.text:
                    continue

                data_str = response.text.split('="')[1].split('"')[0]
                parts = data_str.split(",")

                if len(parts) >= 10:
                    results.append(
                        {
                            "market": "贵金属(国际)",
                            "category": category,
                            "code": code,
                            "name": name,
                            "current": float(parts[0]) if parts[0] else 0,
                            "change_pct": float(parts[1]) if parts[1] else 0,
                            "buy": float(parts[2]) if parts[2] else 0,
                            "sell": float(parts[3]) if parts[3] else 0,
                            "high": float(parts[4]) if parts[4] else 0,
                            "low": float(parts[5]) if parts[5] else 0,
                            "open": float(parts[7]) if parts[7] else 0,
                            "close": float(parts[8]) if parts[8] else 0,
                            "unit": unit,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "source": "纽约商品交易所(COMEX)",
                        }
                    )

            except Exception as e:
                pass

        return results


# ============== 主程序 ==============
def main():
    """主函数"""
    print("=" * 100)
    print(" " * 30 + "终极综合数据获取系统 v2.0")
    print("=" * 100)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    all_data = {
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data": {
            "stocks": [],
            "metals": [],
        },
        "summary": {},
    }

    # 1. 获取股票数据
    print("\n【1/2】正在获取股票数据 (新浪财经API)...")

    stock_config = {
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
            "AMD",
            "INTC",
            "CRM",
            "ADBE",
            "PYPL",
            "UBER",
            "ZM",
            "SHOP",
            "COIN",
        ],
    }

    stock_results = StockFetcher.fetch(stock_config)
    all_data["data"]["stocks"] = stock_results

    # 2. 获取贵金属数据
    print("\n【2/2】正在获取黄金/白银数据 (上海期货/COMEX)...")

    metal_results = MetalFetcher.fetch()
    all_data["data"]["metals"] = metal_results

    print(f"  贵金属: {len(metal_results)} 条数据")
    for metal in metal_results:
        print(f"    - {metal['name']}: {metal['current']:.2f} {metal['unit']}")

    # 3. 电商数据说明
    print("\n【电商数据】")
    print("  [提示] 电商平台有严格的反爬虫机制，获取真实数据需要：")
    print("    方案1: 申请京东/淘宝开放平台API (推荐)")
    print("    方案2: 使用Playwright + Stealth模式 (需安装浏览器)")
    print("    方案3: 使用第三方数据服务 (如魔镜、生意参谋)")
    print("\n  如需电商数据，请使用专门的电商爬虫脚本")

    # 统计
    a_count = len([s for s in stock_results if s.get("market") == "A股"])
    hk_count = len([s for s in stock_results if s.get("market") == "港股"])
    us_count = len([s for s in stock_results if s.get("market") == "美股"])
    metal_count = len(metal_results)

    all_data["summary"] = {
        "total_stocks": len(stock_results),
        "a_shares": a_count,
        "hk_stocks": hk_count,
        "us_stocks": us_count,
        "metals": metal_count,
        "total_records": len(stock_results) + metal_count,
    }

    # 保存数据
    output_file = Path(f"ultimate_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    # 汇总输出
    print("\n" + "=" * 100)
    print("数据获取汇总")
    print("=" * 100)
    print(f"A股数据:   {a_count:3d} 只")
    print(f"港股数据:   {hk_count:3d} 只")
    print(f"美股数据:   {us_count:3d} 只")
    print(f"股票合计:   {len(stock_results):3d} 只")
    print(f"黄金/白银:  {metal_count:3d} 条")
    print(f"总计:       {len(stock_results) + metal_count:3d} 条真实数据")
    print("=" * 100)
    print(f"数据已保存: {output_file}")
    print("=" * 100)

    # 显示部分数据示例
    print("\n【数据示例】")
    print("\nA股涨幅前3:")
    a_stocks = [s for s in stock_results if s.get("market") == "A股"]
    a_sorted = sorted(
        a_stocks, key=lambda x: x.get("current", 0) - x.get("close", 0), reverse=True
    )
    for stock in a_sorted[:3]:
        change = stock["current"] - stock["close"]
        change_pct = (change / stock["close"] * 100) if stock["close"] else 0
        print(
            f"  {stock['code']} {stock['name'][:8]:<10} {stock['current']:>10.2f} ({change_pct:>+6.2f}%)"
        )

    print("\n黄金/白银:")
    for metal in metal_results[:4]:
        print(f"  {metal['name']:<15} {metal['current']:>10.2f} {metal['unit']}")


if __name__ == "__main__":
    main()
