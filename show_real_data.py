#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查看爬取的真实数据结果
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.storage import DataStorage
import pandas as pd


def show_data_summary():
    """显示数据汇总"""
    print("=" * 70)
    print("Universal Data Crawler - 真实数据展示")
    print("=" * 70)
    print()

    storage = DataStorage("output")

    # 1. 股票数据
    print("1. 股票数据 (stock_data)")
    print("-" * 70)
    stock_data = storage.query_data("stock_data", limit=20)
    if len(stock_data) > 0:
        print(f"数据列: {', '.join(stock_data.columns.tolist())}")
        print()
        display_cols = [
            c
            for c in ["code", "name", "market", "open", "close", "volume"]
            if c in stock_data.columns
        ]
        if display_cols:
            print(stock_data[display_cols].head(10).to_string(index=False))
        else:
            print(stock_data.head(5).to_string(index=False))
        print(f"\n总记录数: {len(stock_data)} 条")
    else:
        print("暂无股票数据")
    print()

    # 2. 商品数据
    print("2. 商品数据 (products)")
    print("-" * 70)
    products = storage.query_data("products", limit=20)
    if len(products) > 0:
        print(f"数据列: {', '.join(products.columns.tolist())}")
        print()
        display_cols = [
            c
            for c in ["product_id", "name", "platform", "price", "shop_name"]
            if c in products.columns
        ]
        if display_cols:
            print(products[display_cols].head(10).to_string(index=False))
        else:
            print(products.head(5).to_string(index=False))
        print(f"\n总记录数: {len(products)} 条")
    else:
        print("暂无商品数据")
    print()

    # 3. 社交媒体数据
    print("3. 社交媒体数据 (social_posts)")
    print("-" * 70)
    social = storage.query_data("social_posts", limit=20)
    if len(social) > 0:
        print(f"数据列: {', '.join(social.columns.tolist())}")
        print()
        display_cols = [
            c
            for c in ["platform", "author", "content", "likes", "shares"]
            if c in social.columns
        ]
        if display_cols:
            for idx, row in social.head(5).iterrows():
                print(f"[{row.get('platform', 'N/A')}] {row.get('author', 'Unknown')}")
                content = str(row.get("content", ""))[:100]
                print(f"  {content}...")
                print()
        print(f"总记录数: {len(social)} 条")
    else:
        print("暂无社交媒体数据")
    print()

    # 4. 爬虫执行日志
    print("4. 爬虫执行日志 (crawl_logs)")
    print("-" * 70)
    logs = storage.query_data("crawl_logs", limit=15)
    if len(logs) > 0:
        print(f"{'爬虫类型':<20} {'状态':<10} {'记录数':<10} {'执行时间'}")
        print("-" * 70)
        for idx, row in logs.iterrows():
            crawler_type = str(row.get("crawler_type", "N/A"))[:18]
            status = str(row.get("status", "N/A"))[:8]
            records = str(row.get("records_count", 0))
            start_time = str(row.get("start_time", "N/A"))[:19]
            print(f"{crawler_type:<20} {status:<10} {records:<10} {start_time}")
        print(f"\n总记录数: {len(logs)} 条")
    else:
        print("暂无日志数据")
    print()

    # 5. 生成的文件
    print("5. 生成的数据文件")
    print("-" * 70)
    output_dir = Path("output")

    for subdir in ["financial", "ecommerce", "social", "reports"]:
        dir_path = output_dir / subdir
        if dir_path.exists():
            files = list(dir_path.glob("*"))
            if files:
                print(f"\n{subdir}/ 目录:")
                # 按修改时间排序，显示最新的5个
                files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                for f in files[:5]:
                    size = f.stat().st_size
                    size_str = (
                        f"{size / 1024:.1f} KB" if size > 1024 else f"{size} bytes"
                    )
                    print(f"  - {f.name} ({size_str})")

    print()
    print("=" * 70)
    print("数据展示完成")
    print("=" * 70)


if __name__ == "__main__":
    show_data_summary()
