#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
获取100只热门股票数据 - A股/港股/美股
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


# ============== 股票代码配置 ==============
STOCK_CODES = {
    "A股": [
        # 金融股
        "000001",
        "000002",
        "600036",
        "601398",
        "601288",
        "601988",
        "601628",
        "601318",
        # 科技股
        "002230",
        "002415",
        "002594",
        "300750",
        "601012",
        "600438",
        "002460",
        "002466",
        # 消费股
        "600519",
        "000858",
        "600887",
        "002304",
        "603288",
        "600809",
        "000333",
        "002142",
        # 医药股
        "600276",
        "300760",
        "603259",
        "000538",
        "600436",
        "300003",
        "002007",
        "300122",
        # 新能源
        "300274",
        "601888",
        "002812",
        "002271",
        "600048",
        "002352",
        "601816",
        "600900",
        # 制造业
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
        "601857",
        "601899",
        "002304",
        "603259",
    ],
    "港股": [
        # 科技股
        "00700",
        "09988",
        "01810",
        "09618",
        "09888",
        "01024",
        "02015",
        "09868",
        # 金融股
        "02318",
        "01299",
        "00939",
        "00941",
        "01398",
        "00005",
        "02382",
        "06060",
        # 消费股
        "03690",
        "02020",
        "09688",
        "01929",
        "06862",
        "09999",
        "09633",
        "09868",
        # 地产股
        "01109",
        "01918",
        "00688",
        "01177",
        "03333",
        "02007",
        "00656",
        "00881",
        # 能源股
        "00883",
        "01898",
        "03800",
        "01171",
        "00857",
        "02357",
        "02899",
        "00386",
        # 其他
        "00388",
        "02359",
        "02269",
        "01211",
        "01833",
        "06160",
        "01347",
        "01797",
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
        # 科技巨头
        "AAPL",
        "MSFT",
        "GOOGL",
        "AMZN",
        "META",
        "NVDA",
        "TSLA",
        "NFLX",
        # 半导体
        "AMD",
        "INTC",
        "AVGO",
        "QCOM",
        "MU",
        "TXN",
        "AMAT",
        "LRCX",
        # 软件服务
        "CRM",
        "ADBE",
        "ORCL",
        "SAP",
        "ZM",
        "SHOP",
        "SNOW",
        "UBER",
        # 金融股
        "JPM",
        "BAC",
        "WFC",
        "GS",
        "MS",
        "V",
        "MA",
        "AXP",
        # 中概股
        "BABA",
        "JD",
        "PDD",
        "BIDU",
        "NTES",
        "TCEHY",
        "LI",
        "NIO",
        # 消费股
        "WMT",
        "COST",
        "HD",
        "MCD",
        "SBUX",
        "NKE",
        "LULU",
        "TGT",
        # 医药股
        "JNJ",
        "PFE",
        "UNH",
        "ABBV",
        "MRK",
        "LLY",
        "TMO",
        "ABT",
        # 其他
        "DIS",
        "COIN",
        "PYPL",
        "SQ",
        "ROKU",
        "PLTR",
        "SOFI",
        "LCID",
    ],
}


class StockFetcher:
    """股票数据获取器"""

    @staticmethod
    def fetch_single(code: str, market: str) -> Optional[Dict]:
        """获取单只股票数据"""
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
                return {
                    "market": market,
                    "code": code.upper(),
                    "name": parts[0],
                    "current": float(parts[1]) if parts[1] else 0,
                    "change_pct": float(parts[2]) if parts[2] else 0,
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "time": "",
                }
        except Exception as e:
            pass
        return None

    @staticmethod
    def fetch_all() -> List[Dict]:
        """获取所有股票数据"""
        results = []

        for market, codes in STOCK_CODES.items():
            print(f"\n  [{market}] 获取 {len(codes)} 只股票...")
            success = 0

            for code in codes:
                data = StockFetcher.fetch_single(code, market)
                if data:
                    results.append(data)
                    success += 1
                time.sleep(0.2)  # 避免请求过快

            print(f"  [{market}] 成功: {success}/{len(codes)}")

        return results


def main():
    """主函数"""
    print("=" * 100)
    print(" " * 35 + "热门股票数据获取 (前100名)")
    print("=" * 100)
    print(f"运行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    # 获取股票数据
    print("\n【1/2】正在获取股票数据...")
    stock_results = StockFetcher.fetch_all()

    # 分类统计
    a_count = len([s for s in stock_results if s.get("market") == "A股"])
    hk_count = len([s for s in stock_results if s.get("market") == "港股"])
    us_count = len([s for s in stock_results if s.get("market") == "美股"])

    # 保存数据
    all_data = {
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "stocks": stock_results,
        "summary": {
            "total": len(stock_results),
            "a_shares": a_count,
            "hk_stocks": hk_count,
            "us_stocks": us_count,
        },
    }

    output_file = Path(f"top100_stocks_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_data, f, ensure_ascii=False, indent=2)

    # 汇总输出
    print("\n" + "=" * 100)
    print("股票数据获取汇总")
    print("=" * 100)
    print(f"A股数据:   {a_count:3d} 只")
    print(f"港股数据:   {hk_count:3d} 只")
    print(f"美股数据:   {us_count:3d} 只")
    print(f"总计:       {len(stock_results):3d} 只")
    print("=" * 100)
    print(f"数据已保存: {output_file}")
    print("=" * 100)

    # 显示部分数据
    print("\n【数据示例】")
    print("\nA股涨幅前5:")
    a_stocks = [s for s in stock_results if s.get("market") == "A股"]
    a_sorted = sorted(
        a_stocks, key=lambda x: x.get("current", 0) - x.get("close", 0), reverse=True
    )
    for stock in a_sorted[:5]:
        change = stock["current"] - stock["close"]
        change_pct = (change / stock["close"] * 100) if stock["close"] else 0
        print(
            f"  {stock['code']} {stock['name'][:8]:<10} {stock['current']:>10.2f} ({change_pct:>+6.2f}%)"
        )

    print("\n美股前5:")
    us_stocks = [s for s in stock_results if s.get("market") == "美股"]
    for stock in us_stocks[:5]:
        print(
            f"  {stock['code']:<6} {stock['name'][:10]:<12} {stock['current']:>10.2f}"
        )

    return stock_results


if __name__ == "__main__":
    main()
