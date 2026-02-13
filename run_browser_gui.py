#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
浏览器爬虫 - 带可视化进度显示
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 修复Windows编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from crawlers.ecommerce.browser_crawler import BrowserCrawler


def run_with_progress():
    """带进度显示的运行"""
    print("=" * 60)
    print("  浏览器爬虫 - 可视化进度版")
    print("=" * 60)
    print()
    print("配置:")
    print("  - 关键词: 耳机")
    print("  - 最大页数: 2")
    print("  - 浏览器: Chromium (可见窗口)")
    print()
    print("-" * 60)
    print("进度显示:")
    print("-" * 60)

    # 创建爬虫
    crawler = BrowserCrawler({
        'keywords': ['耳机'],
        'max_pages': 2,
        'timeout': 30000
    })

    # 开始爬取
    print("\n[1/3] 初始化浏览器...")
    print("[2/3] 正在访问网站并获取数据...")
    print("[3/3] 解析商品信息...")

    products = crawler.crawl('耳机')

    # 显示结果
    print()
    print("=" * 60)
    print(f"  爬取完成! 共获取 {len(products)} 条数据")
    print("=" * 60)

    if products:
        print("\n商品列表:")
        print("-" * 60)
        for i, p in enumerate(products, 1):
            name = p.get('name', '')[:45]
            price = p.get('price', 0)
            platform = p.get('platform', '')
            print(f"  {i:2d}. {name}")
            print(f"       价格: ¥{price:>8.2f}  来源: {platform}")
            print()

    print("-" * 60)
    print("浏览器窗口已打开，您可以手动查看!")
    print("=" * 60)

    return products


if __name__ == "__main__":
    try:
        run_with_progress()
    except KeyboardInterrupt:
        print("\n\n用户中断操作")
    except Exception as e:
        print(f"\n错误: {e}")
