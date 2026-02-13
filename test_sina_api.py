#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
使用开放API获取真实股票数据
新浪财经API - 免费、稳定、无需认证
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


def get_stock_from_sina(code):
    """
    从新浪财经获取单只股票数据
    API: https://hq.sinajs.cn/list=sh600000
    """
    try:
        # 转换股票代码格式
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

        # 解析数据
        data_str = content.split('="')[1].split('"')[0]
        parts = data_str.split(",")

        if len(parts) > 30:
            return {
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
        print(f"获取股票 {code} 失败: {e}")
        return None


def get_multiple_stocks(codes):
    """获取多只股票数据"""
    results = []
    print(f"正在获取 {len(codes)} 只股票数据...")

    for i, code in enumerate(codes):
        print(f"  [{i + 1}/{len(codes)}] 获取 {code}...", end=" ")
        data = get_stock_from_sina(code)
        if data:
            print(f"OK - {data['name']}")
            results.append(data)
        else:
            print("Failed")
        time.sleep(0.5)  # 避免请求过快

    return results


def main():
    """主函数"""
    print("=" * 70)
    print("新浪财经API - 股票数据获取测试")
    print("=" * 70)
    print()

    # 测试股票代码列表 (平安银行、万科A、贵州茅台、五粮液)
    test_codes = ["000001", "000002", "600519", "000858", "600036"]

    print(f"测试股票: {', '.join(test_codes)}")
    print()

    # 获取数据
    results = get_multiple_stocks(test_codes)

    print()
    print("=" * 70)
    print("获取结果")
    print("=" * 70)
    print()

    if results:
        df = pd.DataFrame(results)

        # 显示结果
        print(
            f"{'代码':<10} {'名称':<10} {'现价':<10} {'涨跌':<10} {'成交量':<12} {'日期'}"
        )
        print("-" * 70)

        for _, row in df.iterrows():
            change = row["current"] - row["close"]
            change_pct = (change / row["close"] * 100) if row["close"] != 0 else 0
            change_str = f"{change:+.2f} ({change_pct:+.2f}%)"

            print(
                f"{row['code']:<10} {row['name']:<10} {row['current']:<10.2f} "
                f"{change_str:<15} {row['volume']:<12,} {row['date']}"
            )

        print()
        print(f"成功获取: {len(results)}/{len(test_codes)} 只股票")
        print(f"成功率: {len(results) / len(test_codes) * 100:.1f}%")

        # 保存到文件
        output_file = Path("real_stock_data.json")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"\n数据已保存到: {output_file}")

        # 显示详细信息
        print()
        print("详细数据:")
        print(df.to_string(index=False))

    else:
        print("未能获取任何数据")
        print()
        print("可能原因:")
        print("1. 网络连接问题")
        print("2. 股票代码错误")
        print("3. 非交易时间")

    print()
    print("=" * 70)
    print("测试完成")
    print("=" * 70)
    print()
    print("说明:")
    print("- 新浪财经API是免费的，无需注册")
    print("- 数据是实时的，更新频率约3秒")
    print("- 建议请求间隔0.5秒以上，避免被封")
    print("- 交易时间(9:30-15:00)数据最准确")


if __name__ == "__main__":
    main()
