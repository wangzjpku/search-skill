#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
综合数据获取测试 - A股/港股/美股前50 + 电商热销前50
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

try:
    import requests
    import pandas as pd
except ImportError:
    print("请安装依赖: pip install requests pandas")
    sys.exit(1)


# ==================== 股票代码配置 ====================

# A股前50只热门股票（按市值和流动性）
A_STOCK_CODES = [
    "600519",  # 贵州茅台
    "601398",  # 工商银行
    "601857",  # 中国石油
    "600036",  # 招商银行
    "601288",  # 农业银行
    "601988",  # 中国银行
    "601628",  # 中国人寿
    "600276",  # 恒瑞医药
    "601318",  # 中国平安
    "000858",  # 五粮液
    "002594",  # 比亚迪
    "600900",  # 长江电力
    "601012",  # 隆基绿能
    "600309",  # 万华化学
    "000333",  # 美的集团
    "002415",  # 海康威视
    "300750",  # 宁德时代
    "600438",  # 通威股份
    "601888",  # 中国中免
    "002230",  # 科大讯飞
    "000001",  # 平安银行
    "600030",  # 中信证券
    "600887",  # 伊利股份
    "300760",  # 迈瑞医疗
    "600809",  # 山西汾酒
    "002142",  # 宁波银行
    "002352",  # 顺丰控股
    "300274",  # 阳光电源
    "601688",  # 华泰证券
    "300124",  # 汇川技术
    "601728",  # 中国电信
    "600048",  # 保利发展
    "601816",  # 京沪高铁
    "002271",  # 东方雨虹
    "002304",  # 洋河股份
    "002460",  # 赣锋锂业
    "002812",  # 恩捷股份
    "603288",  # 海天味业
    "601899",  # 紫金矿业
    "000002",  # 万科A
    "002466",  # 天齐锂业
    "603259",  # 药明康德
    "002050",  # 三花智控
    "002129",  # TCL中环
    "601186",  # 中国铁建
    "600406",  # 国电南瑞
    "601390",  # 中国中铁
    "601668",  # 中国建筑
    "600016",  # 民生银行
    "601669",  # 中国电建
]

# 港股前50只热门股票
HK_STOCK_CODES = [
    "00700",  # 腾讯控股
    "09988",  # 阿里巴巴-SW
    "03690",  # 美团-W
    "02318",  # 中国平安
    "03998",  # 中信银行
    "01299",  # 友邦保险
    "00939",  # 建设银行
    "00941",  # 中国移动
    "00005",  # 汇丰控股
    "01810",  # 小米集团-W
    "09618",  # 京东集团-SW
    "00388",  # 香港交易所
    "02382",  # 舜宇光学科技
    "01109",  # 华润置地
    "06060",  # 众安在线
    "01024",  # 快手-W
    "02015",  # 理想汽车-W
    "09888",  # 百度集团-SW
    "02020",  # 安踏体育
    "01898",  # 中煤能源
    "00883",  # 中国海洋石油
    "00992",  # 联想集团
    "01093",  # 石药集团
    "02333",  # 长城汽车
    "00669",  # 创科实业
    "02600",  # 中国铝业
    "01918",  # 融创中国
    "01398",  # 工商银行
    "02018",  # 瑞声科技
    "00881",  # 中升控股
    "02269",  # 药明生物
    "06862",  # 海底捞
    "02359",  # 药明康德
    "01211",  # 比亚迪股份
    "00914",  # 海螺水泥
    "09626",  # 哔哩哔哩-W
    "09698",  # 万国数据-SW
    "06186",  # 中国飞鹤
    "02005",  # 石四药集团
    "01929",  # 周大福
    "06160",  # 百济神州
    "01833",  # 平安好医生
    "06837",  # 海通证券
    "01347",  # 华虹半导体
    "01797",  # 新东方在线
    "09868",  # 小鹏汽车-W
    "03800",  # 协鑫科技
    "06030",  # 中信证券
    "06690",  # 海尔智家
    "09666",  # 金科服务
    "06185",  # 康希诺生物
]

# 美股前50只热门股票
US_STOCK_CODES = [
    "AAPL",  # 苹果
    "MSFT",  # 微软
    "GOOGL",  # 谷歌A
    "AMZN",  # 亚马逊
    "NVDA",  # 英伟达
    "META",  # Meta
    "TSLA",  # 特斯拉
    "BRK-B",  # 伯克希尔
    "UNH",  # 联合健康
    "JNJ",  # 强生
    "XOM",  # 埃克森美孚
    "V",  # Visa
    "JPM",  # 摩根大通
    "WMT",  # 沃尔玛
    "PG",  # 宝洁
    "MA",  # Mastercard
    "LLY",  # 礼来
    "HD",  # 家得宝
    "CVX",  # 雪佛龙
    "MRK",  # 默克
    "ABBV",  # 艾伯维
    "PEP",  # 百事可乐
    "KO",  # 可口可乐
    "AVGO",  # 博通
    "TMO",  # 赛默飞世尔
    "COST",  # 好市多
    "DIS",  # 迪士尼
    "ABT",  # 雅培
    "MCD",  # 麦当劳
    "ACN",  # 埃森哲
    "VZ",  # Verizon
    "NEE",  # 新纪元能源
    "CMCSA",  # 康卡斯特
    "ADBE",  # Adobe
    "PM",  # 菲利普莫里斯
    "NKE",  # 耐克
    "TXN",  # 德州仪器
    "RTX",  # RTX公司
    "BMY",  # 百时美施贵宝
    "HON",  # 霍尼韦尔
    "UNP",  # 联合太平洋
    "LIN",  # 林德
    "CSCO",  # 思科
    "QCOM",  # 高通
    "AMGN",  # 安进
    "SPGI",  # 标普全球
    "UPS",  # 联合包裹
    "MDT",  # 美敦力
    "LOW",  # 劳氏
    "INTC",  # 英特尔
    "PYPL",  # PayPal
]


# ==================== 数据获取函数 ====================


def get_a_stock_from_sina(code):
    """从新浪财经获取A股数据"""
    try:
        if code.startswith("6"):
            sina_code = f"sh{code}"
        else:
            sina_code = f"sz{code}"

        url = f"https://hq.sinajs.cn/list={sina_code}"
        headers = {
            "Referer": "https://finance.sina.com.cn",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = "gbk"

        content = response.text
        if '=""' in content or not content:
            return None

        data_str = content.split('="')[1].split('"')[0]
        parts = data_str.split(",")

        if len(parts) > 30:
            return {
                "market": "A股",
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
    except Exception as e:
        return None
    return None


def get_hk_stock_from_sina(code):
    """从新浪财经获取港股数据"""
    try:
        sina_code = f"hk{code}"

        url = f"https://hq.sinajs.cn/list={sina_code}"
        headers = {
            "Referer": "https://finance.sina.com.cn",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }

        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = "gbk"

        content = response.text
        if '=""' in content or not content:
            return None

        data_str = content.split('="')[1].split('"')[0]
        parts = data_str.split(",")

        if len(parts) > 5:
            return {
                "market": "港股",
                "code": code,
                "name": parts[0],
                "open": float(parts[2]),
                "close": float(parts[3]),
                "current": float(parts[6]),
                "high": float(parts[4]),
                "low": float(parts[5]),
                "volume": int(parts[12]),
                "amount": float(parts[11]),
                "date": parts[17]
                if len(parts) > 17
                else datetime.now().strftime("%Y-%m-%d"),
                "time": "",
            }
    except Exception as e:
        return None
    return None


def get_us_stock_from_yahoo(symbol):
    """从Yahoo Finance获取美股数据"""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?interval=1d&range=1d"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        }

        response = requests.get(url, headers=headers, timeout=10)
        data = response.json()

        if "chart" in data and "result" in data["chart"] and data["chart"]["result"]:
            result = data["chart"]["result"][0]
            meta = result["meta"]

            # 获取最新价格
            current = meta.get("regularMarketPrice", 0)
            prev_close = meta.get("previousClose", 0)
            open_price = meta.get("regularMarketDayOpen", 0)
            high = meta.get("regularMarketDayHigh", 0)
            low = meta.get("regularMarketDayLow", 0)
            volume = meta.get("regularMarketVolume", 0)

            return {
                "market": "美股",
                "code": symbol,
                "name": meta.get("shortName", symbol),
                "open": open_price,
                "close": prev_close,
                "current": current,
                "high": high,
                "low": low,
                "volume": volume,
                "amount": current * volume if current and volume else 0,
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S"),
            }
    except Exception as e:
        return None
    return None


def get_multiple_stocks(codes, fetch_func, delay=0.5):
    """批量获取股票数据"""
    results = []
    success = 0
    failed = 0

    for i, code in enumerate(codes):
        data = fetch_func(code)
        if data:
            results.append(data)
            success += 1
        else:
            failed += 1

        if delay > 0 and i < len(codes) - 1:
            time.sleep(delay)

    return results, success, failed


def print_stock_table(results, title):
    """打印股票数据表格"""
    print(f"\n{'=' * 100}")
    print(f"{title}")
    print(f"{'=' * 100}")

    if not results:
        print("暂无数据")
        return

    # 计算涨跌
    for item in results:
        change = item["current"] - item["close"]
        change_pct = (change / item["close"] * 100) if item["close"] != 0 else 0
        item["change"] = change
        item["change_pct"] = change_pct

    # 按涨跌幅排序
    results_sorted = sorted(results, key=lambda x: x["change_pct"], reverse=True)

    # 打印表头
    print(
        f"{'排名':<6}{'市场':<8}{'代码':<12}{'名称':<20}{'现价':<12}{'涨跌额':<12}{'涨跌幅':<12}{'成交量':<15}"
    )
    print("-" * 100)

    # 打印数据
    for i, row in enumerate(results_sorted[:50], 1):
        change_str = f"{row['change']:+.2f}"
        change_pct_str = f"{row['change_pct']:+.2f}%"
        volume_str = f"{row['volume']:,.0f}"

        print(
            f"{i:<6}{row['market']:<8}{row['code']:<12}{row['name'][:18]:<20}"
            f"{row['current']:<12.2f}{change_str:<12}{change_pct_str:<12}{volume_str:<15}"
        )

    print(f"{'=' * 100}")
    print(f"总计: {len(results)} 只股票")


def save_to_json(results, filename):
    """保存数据到JSON文件"""
    output_file = Path(filename)
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n数据已保存到: {output_file}")


def main():
    """主函数"""
    print("=" * 100)
    print("综合数据获取测试 - A股/港股/美股前50")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    all_results = []

    # 1. 获取A股数据
    print("\n【1/3】正在获取A股前50数据...")
    a_results, a_success, a_failed = get_multiple_stocks(
        A_STOCK_CODES[:50], get_a_stock_from_sina, 0.3
    )
    print_stock_table(a_results, "A股市场 - 前50只股票")
    print(
        f"成功率: {a_success}/{len(A_STOCK_CODES[:50])} ({a_success / len(A_STOCK_CODES[:50]) * 100:.1f}%)"
    )
    all_results.extend(a_results)

    # 2. 获取港股数据
    print("\n【2/3】正在获取港股前50数据...")
    hk_results, hk_success, hk_failed = get_multiple_stocks(
        HK_STOCK_CODES[:50], get_hk_stock_from_sina, 0.3
    )
    print_stock_table(hk_results, "港股市场 - 前50只股票")
    print(
        f"成功率: {hk_success}/{len(HK_STOCK_CODES[:50])} ({hk_success / len(HK_STOCK_CODES[:50]) * 100:.1f}%)"
    )
    all_results.extend(hk_results)

    # 3. 获取美股数据
    print("\n【3/3】正在获取美股前50数据...")
    us_results, us_success, us_failed = get_multiple_stocks(
        US_STOCK_CODES[:50], get_us_stock_from_yahoo, 0.5
    )
    print_stock_table(us_results, "美股市场 - 前50只股票")
    print(
        f"成功率: {us_success}/{len(US_STOCK_CODES[:50])} ({us_success / len(US_STOCK_CODES[:50]) * 100:.1f}%)"
    )
    all_results.extend(us_results)

    # 保存所有数据
    save_to_json(all_results, f"stock_data_{datetime.now().strftime('%Y%m%d')}.json")

    # 汇总
    print("\n" + "=" * 100)
    print("数据获取汇总")
    print("=" * 100)
    print(f"A股:  {a_success:3d}/50 成功 ({a_success / 50 * 100:.1f}%)")
    print(f"港股: {hk_success:3d}/50 成功 ({hk_success / 50 * 100:.1f}%)")
    print(f"美股: {us_success:3d}/50 成功 ({us_success / 50 * 100:.1f}%)")
    print(f"总计: {len(all_results):3d}/150 成功 ({len(all_results) / 150 * 100:.1f}%)")
    print("=" * 100)


if __name__ == "__main__":
    main()
