#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright爬虫 - 同步版本
测试京东商品爬取
"""

import sys
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from playwright.sync_api import sync_playwright


def crawl_jd_products(keyword="手机", max_items=5):
    """
    使用Playwright爬取京东商品
    """
    results = []

    with sync_playwright() as p:
        # 启动浏览器
        print("正在启动浏览器...")
        browser = p.chromium.launch(headless=True)

        # 创建上下文 - 模拟真实用户
        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )

        # 添加脚本隐藏webdriver标记
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)

        page = context.new_page()

        try:
            # 访问京东搜索页
            url = f"https://search.jd.com/Search?keyword={keyword}&enc=utf-8"
            print(f"正在访问: {url}")

            page.goto(url, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(3000)

            print("等待商品列表加载...")
            page.wait_for_selector(".gl-item", timeout=15000)

            # 获取所有商品
            products = page.query_selector_all(".gl-item")
            print(f"找到 {len(products)} 个商品，将获取前 {max_items} 个")

            for i, product in enumerate(products[:max_items]):
                try:
                    # 商品名称
                    name_elem = product.query_selector(".p-name a em")
                    name = name_elem.inner_text() if name_elem else ""
                    name = name.strip()

                    # 价格
                    price_elem = product.query_selector(".p-price i")
                    price = price_elem.inner_text() if price_elem else "0"

                    # 店铺
                    shop_elem = product.query_selector(".p-shop a")
                    shop = shop_elem.inner_text() if shop_elem else ""

                    # 评论数
                    commit_elem = product.query_selector(".p-commit a")
                    commit = commit_elem.inner_text() if commit_elem else ""

                    product_data = {
                        "platform": "京东",
                        "keyword": keyword,
                        "name": name[:100],
                        "price": f"¥{price}",
                        "shop_name": shop,
                        "sales": commit,
                        "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }

                    results.append(product_data)
                    print(f"  [{i + 1}] {name[:50]}... - ¥{price}")

                except Exception as e:
                    print(f"  解析商品失败: {e}")
                    continue

            # 截图
            timestamp = datetime.now().strftime("%H%M%S")
            screenshot_path = f"jd_{keyword}_{timestamp}.png"
            page.screenshot(path=screenshot_path, full_page=False)
            print(f"\n页面截图已保存: {screenshot_path}")

        except Exception as e:
            print(f"爬取过程出错: {e}")
            # 错误截图
            error_timestamp = datetime.now().strftime("%H%M%S")
            page.screenshot(path=f"jd_error_{error_timestamp}.png")

        finally:
            browser.close()

    return results


def main():
    """主函数"""
    print("=" * 70)
    print("Playwright爬虫测试 - 京东商品爬取")
    print("=" * 70)
    print()

    keyword = "手机"
    print(f"搜索关键词: {keyword}")
    print()

    try:
        results = crawl_jd_products(keyword, max_items=5)

        print()
        print("=" * 70)
        print("爬取结果")
        print("=" * 70)
        print()

        if results:
            print(f"成功获取 {len(results)} 个商品:\n")

            for i, product in enumerate(results, 1):
                print(f"{i}. {product['name']}")
                print(f"   价格: {product['price']}")
                print(f"   店铺: {product['shop_name']}")
                print(f"   销量: {product['sales']}")
                print()

            # 保存到JSON
            output_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"jd_playwright_{keyword}_{output_timestamp}.json"
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            print(f"数据已保存到: {output_file}")
        else:
            print("未能获取任何商品数据")

    except Exception as e:
        print(f"程序出错: {e}")
        import traceback

        traceback.print_exc()

    print()
    print("=" * 70)
    print("测试完成")
    print("=" * 70)


if __name__ == "__main__":
    main()
