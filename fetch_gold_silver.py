#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
黄金/白银数据获取 - 使用新浪财经上海黄金交易所数据
"""

import requests
import json
from datetime import datetime


def get_shanghai_gold_exchange():
    """
    获取上海黄金交易所实时数据
    新浪财经提供免费的黄金/白银期货数据
    """
    results = []

    # 上海黄金交易所主要合约
    contracts = [
        ("AU0", "黄金T+D", "黄金"),
        ("AG0", "白银T+D", "白银"),
        ("AU2512", "沪金2512", "黄金"),
        ("AG2512", "沪银2512", "白银"),
    ]

    headers = {
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    for code, name, category in contracts:
        try:
            # 新浪财经期货接口 (上海期货交易所使用 nf_ 前缀)
            url = f"https://hq.sinajs.cn/list=nf_{code}"
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = "gbk"

            if '=""' in response.text or len(response.text) < 30:
                # 尝试其他接口
                url = f"https://hq.sinajs.cn/list=hf_{code}"
                response = requests.get(url, headers=headers, timeout=10)
                response.encoding = "gbk"

                if '=""' in response.text or len(response.text) < 30:
                    continue

            # 解析数据
            # 上海期货格式: 合约名称,时间,当前价,最高价,最低价,今开盘,昨日结算,买价,卖价,持仓量,成交量,成交金额,买量,卖量,日增仓,品种代码,品种名称,日期...
            data_part = response.text.split('="')[1].split('"')[0]
            parts = data_part.split(",")

            if len(parts) >= 10:
                try:
                    # 上海期货数据格式
                    current_price = float(parts[2]) if parts[2] else 0
                    high_price = float(parts[3]) if parts[3] else 0
                    low_price = float(parts[4]) if parts[4] else 0
                    open_price = float(parts[5]) if parts[5] else 0
                    close_price = float(parts[6]) if parts[6] else 0
                    buy_price = float(parts[7]) if parts[7] else 0
                    sell_price = float(parts[8]) if parts[8] else 0
                    volume = int(float(parts[10])) if parts[10] else 0

                    # 计算涨跌
                    change = current_price - close_price
                    change_pct = (change / close_price * 100) if close_price else 0

                    results.append(
                        {
                            "market": "贵金属",
                            "category": category,
                            "code": code,
                            "name": name,
                            "current": current_price,
                            "open": open_price,
                            "close": close_price,
                            "high": high_price,
                            "low": low_price,
                            "change": change,
                            "change_pct": change_pct,
                            "buy": buy_price,
                            "sell": sell_price,
                            "volume": volume,
                            "unit": "元/克" if category == "黄金" else "元/千克",
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "time": parts[1] if len(parts) > 1 else "",
                            "source": "上海期货交易所",
                        }
                    )

                    print(
                        f"[OK] {name}: {current_price:.2f} ({change:+.2f}, {change_pct:+.2f}%)"
                    )
                except (ValueError, IndexError) as e:
                    print(f"[SKIP] {name}: 数据解析错误 - {e}")

        except Exception as e:
            print(f"[FAIL] {name}: {e}")

    return results


def get_international_gold():
    """
    获取国际黄金价格
    使用新浪财经的国际黄金数据
    """
    results = []

    # 国际黄金代码 (新浪财经)
    symbols = [
        ("GC", "纽约黄金", "美元/盎司"),
        ("SI", "纽约白银", "美元/盎司"),
    ]

    headers = {
        "Referer": "https://finance.sina.com.cn",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }

    for code, name, unit in symbols:
        try:
            # 新浪财经国际期货接口
            url = f"https://hq.sinajs.cn/list=hf_{code}"
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = "gbk"

            if '=""' in response.text or not response.text.strip():
                # 尝试其他接口
                url = f"https://hq.sinajs.cn/list=nf_{code}0"
                response = requests.get(url, headers=headers, timeout=10)
                response.encoding = "gbk"

            if '=""' in response.text or not response.text.strip():
                continue

            data_part = response.text.split('="')[1].split('"')[0]
            parts = data_part.split(",")

            if len(parts) >= 10:
                # 国际黄金数据格式: 现价,涨跌幅,买价,卖价,最高价,最低价,时间,开盘价,昨收价,成交量...
                category = "黄金" if "金" in name else "白银"
                try:
                    current = float(parts[0]) if parts[0] else 0
                    change_pct = float(parts[1]) if parts[1] else 0
                    buy = float(parts[2]) if parts[2] else 0
                    sell = float(parts[3]) if parts[3] else 0
                    high = float(parts[4]) if parts[4] else 0
                    low = float(parts[5]) if parts[5] else 0
                    time_str = parts[6]  # 时间字符串
                    open_price = float(parts[7]) if parts[7] else 0
                    close_price = float(parts[8]) if parts[8] else 0
                    volume = int(float(parts[9])) if parts[9] else 0

                    results.append(
                        {
                            "market": "贵金属(国际)",
                            "category": category,
                            "code": code,
                            "name": name,
                            "current": current,
                            "change": 0,
                            "change_pct": change_pct,
                            "buy": buy,
                            "sell": sell,
                            "high": high,
                            "low": low,
                            "open": open_price,
                            "close": close_price,
                            "volume": volume,
                            "unit": unit,
                            "date": datetime.now().strftime("%Y-%m-%d"),
                            "time": time_str,
                            "source": "纽约商品交易所(COMEX)",
                        }
                    )

                    print(f"[OK] {name}: {current:.2f} {unit}")
                except ValueError as ve:
                    print(f"[SKIP] {name}: 数据格式错误 - {ve}")

        except Exception as e:
            print(f"[FAIL] {name}: {e}")

    return results


def main():
    """主函数"""
    print("=" * 70)
    print(" " * 20 + "黄金/白银实时数据获取")
    print("=" * 70)
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    print("\n【1/2】上海黄金交易所数据:")
    sge_data = get_shanghai_gold_exchange()

    print("\n【2/2】国际黄金数据:")
    intl_data = get_international_gold()

    all_data = sge_data + intl_data

    # 保存数据
    if all_data:
        output_file = (
            f"gold_silver_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "data": all_data,
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

        print(f"\n数据已保存: {output_file}")

    print("\n" + "=" * 70)
    print(f"总计获取: {len(all_data)} 条数据")
    print("=" * 70)


if __name__ == "__main__":
    main()
