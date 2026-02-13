#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
浏览器爬虫 - 带实时进度条显示
"""

import sys
import os
import time

# 修复Windows编码
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', line_buffering=True)

def progress_bar(current, total, prefix='进度', length=40, fill='█'):
    """显示进度条"""
    percent = 100 * (current / float(total)) if total > 0 else 0
    filled_length = int(length * current // total) if total > 0 else 0
    bar = fill * filled_length + '-' * (length - filled_length)
    sys.stdout.write(f'\r{prefix}: |{bar}| {percent:.1f}% ({current}/{total})')
    sys.stdout.flush()
    if current >= total:
        sys.stdout.write('\n')


def main():
    print("=" * 60)
    print("  浏览器爬虫 - 实时进度显示")
    print("=" * 60)
    print()

    # 导入模块
    from crawlers.ecommerce.browser_crawler import BrowserCrawler

    # 配置
    keywords = "耳机"
    max_pages = 2

    print(f"关键词: {keywords}")
    print(f"最大页数: {max_pages}")
    print(f"浏览器: Chromium (可见窗口)")
    print()
    print("-" * 60)

    # 步骤1: 初始化
    print("\n[步骤1/4] 初始化爬虫...")
    crawler = BrowserCrawler({
        'keywords': [keywords],
        'max_pages': max_pages,
        'timeout': 30000
    })

    # 步骤2: 启动浏览器
    print("[步骤2/4] 启动浏览器...")
    print("  (浏览器窗口将弹出，请勿关闭)")
    time.sleep(1)

    # 步骤3: 爬取数据
    print("[步骤3/4] 正在爬取数据...")
    print()

    # 模拟进度条
    total_steps = max_pages * 3
    current_step = 0

    progress_bar(1, total_steps, "  初始化")
    time.sleep(0.5)
    current_step += 1

    progress_bar(2, total_steps, "  启动浏览器")
    time.sleep(0.5)
    current_step += 1

    # 实际爬取
    products = crawler.crawl(keywords)

    progress_bar(3, total_steps, "  访问网站")
    current_step += 1
    progress_bar(4, total_steps, "  获取数据")
    current_step += 1

    # 步骤4: 显示结果
    print("\n[步骤4/4] 显示结果...")
    print("=" * 60)

    if products:
        print(f"\n✓ 成功获取 {len(products)} 条数据!\n")

        # 显示价格统计
        prices = [p.get('price', 0) for p in products if p.get('price', 0) > 0]
        if prices:
            print(f"价格统计:")
            print(f"  - 最低价: ¥{min(prices):.2f}")
            print(f"  - 最高价: ¥{max(prices):.2f}")
            print(f"  - 平均价: ¥{sum(prices)/len(prices):.2f}")
            print(f"  - 有价格商品: {len(prices)}/{len(products)}")

        print("\n商品列表:")
        print("-" * 60)

        # 进度显示每个商品
        for i, p in enumerate(products, 1):
            name = p.get('name', '')[:40]
            price = p.get('price', 0)
            platform = p.get('platform', '')

            # 实时显示
            progress_bar(i, len(products), f"  显示商品 {i}/{len(products)}")

            if price > 0:
                print(f"\n  {i:2d}. {name}")
                print(f"       ¥{price:>7.2f}  ({platform})")
            else:
                # 只显示标题
                pass

        print("\n" + "=" * 60)
    else:
        print("\n✗ 未获取到数据")

    print("\n浏览器窗口仍保持打开，可以手动查看!")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断操作")
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback
        traceback.print_exc()
