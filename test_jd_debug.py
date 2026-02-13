#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright测试 - 先查看页面结构
"""

from playwright.sync_api import sync_playwright
from datetime import datetime


def test_jd_page():
    with sync_playwright() as p:
        print("启动浏览器...")
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        )

        page = context.new_page()

        try:
            print("访问京东搜索页...")
            page.goto(
                "https://search.jd.com/Search?keyword=手机",
                wait_until="domcontentloaded",
                timeout=60000,
            )

            print("等待页面加载...")
            page.wait_for_timeout(5000)

            # 截图查看页面
            timestamp = datetime.now().strftime("%H%M%S")
            screenshot_file = f"jd_page_{timestamp}.png"
            page.screenshot(path=screenshot_file, full_page=True)
            print(f"页面截图已保存: {screenshot_file}")

            # 获取页面标题
            title = page.title()
            print(f"页面标题: {title}")

            # 检查是否有商品
            # 尝试多个可能的选择器
            selectors = [
                ".gl-item",
                ".gl-warp .gl-item",
                "[data-sku]",
                ".goods-item",
                ".item",
            ]

            for selector in selectors:
                try:
                    count = page.locator(selector).count()
                    print(f"选择器 '{selector}': 找到 {count} 个元素")
                except Exception:
                    print(f"选择器 '{selector}': 不可用")

            # 保存HTML
            html_content = page.content()
            with open(f"jd_page_{timestamp}.html", "w", encoding="utf-8") as f:
                f.write(html_content[:50000])  # 只保存前50000字符
            print(f"页面HTML已保存: jd_page_{timestamp}.html")

        except Exception as e:
            print(f"错误: {e}")

        finally:
            browser.close()
            print("浏览器已关闭")


if __name__ == "__main__":
    test_jd_page()
