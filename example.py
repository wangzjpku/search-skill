#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
爬虫系统 V0.1.0 使用示例
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 修复Windows编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def main():
    print("=" * 60)
    print("爬虫系统 V0.1.0 使用示例")
    print("=" * 60)

    # 1. 金融数据 - 实时股票
    print("\n【1. 金融股票数据】")
    print("-" * 40)
    from crawlers.financial.stock_crawler import StockCrawler

    crawler = StockCrawler()
    stocks = crawler.get_stock_data_sina(['000001', '600519', '601318'])

    if stocks is not None:
        for _, row in stocks.iterrows():
            print(f"  {row['code']} {row['name']:<8} ¥{row['price']:.2f}")
    else:
        print("  获取失败")

    # 2. Cookie配置
    print("\n【2. Cookie配置状态】")
    print("-" * 40)
    from crawlers.config.cookie_manager import CookieManager
    status = CookieManager.list_platforms()
    for name, has in status.items():
        print(f"  {name}: {'已配置' if has else '未配置'}")

    print("\n配置Cookie命令:")
    print("  python setup_cookie.py add jd '你的Cookie'")

    # 3. 反爬虫模块
    print("\n【3. 反爬虫绕过】")
    print("-" * 40)
    from crawlers.anti_crawler import AntiCrawlerBypass
    bypass = AntiCrawlerBypass({"min_delay": 1, "max_delay": 2})
    print("  ✓ AntiCrawlerBypass 已就绪")
    print("  支持: requests, curl_cffi, cloudscraper")

    # 4. 雷达芯片价格
    print("\n【4. 毫米波雷达芯片价格】")
    print("-" * 40)
    from crawlers.ecommerce.radar_chip_data import RADAR_CHIPS

    # 显示最便宜的24GHz模块
    consumer = RADAR_CHIPS.get('consumer', {})
    print("  24GHz模块 (最便宜):")
    for p in consumer.get('products', [])[:3]:
        print(f"    {p['model']}: {p['price_range']}")

    print("\n" + "=" * 60)
    print("更多信息请查看: radar_chip_data.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
