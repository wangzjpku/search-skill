#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright并发爬虫 - 安装检查和使用说明
"""

import sys
import subprocess


def check_installation():
    """检查Playwright安装状态"""
    print("=" * 80)
    print(" " * 25 + "Playwright安装检查")
    print("=" * 80)

    # 检查playwright
    try:
        import playwright

        print("[OK] playwright 已安装")
    except ImportError:
        print("[FAIL] playwright 未安装")
        print("  请运行: pip install playwright")
        return False

    # 检查playwright-stealth
    try:
        import playwright_stealth

        print("[OK] playwright-stealth 已安装")
    except ImportError:
        print("[FAIL] playwright-stealth 未安装")
        print("  请运行: pip install playwright-stealth")
        return False

    # 检查浏览器
    print("\n检查浏览器...")
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            browser.close()
        print("[OK] Chromium浏览器已安装")
    except Exception as e:
        print(f"[FAIL] 浏览器未安装: {e}")
        print("  请运行: playwright install chromium")
        return False

    print("\n" + "=" * 80)
    print("所有依赖已就绪！")
    print("=" * 80)
    print("\n使用说明:")
    print("  1. 运行并发爬虫:")
    print("     python fetch_ecommerce_concurrent.py")
    print("\n  2. 修改并发数:")
    print("     在main()函数中修改 max_concurrent 参数")
    print("\n  3. 查看可视化浏览器:")
    print("     将 headless=True 改为 headless=False")
    print("=" * 80)
    return True


def install_instructions():
    """显示安装说明"""
    instructions = """
================================================================================
                            安装指南
================================================================================

步骤1: 安装Python依赖
---------------------
pip install playwright playwright-stealth

步骤2: 安装浏览器
-----------------
playwright install chromium

(大约需要下载100MB的浏览器文件)

步骤3: 运行爬虫
---------------
python fetch_ecommerce_concurrent.py

================================================================================
                         并发爬虫特性
================================================================================

- 多标签页并发: 同时打开多个页面爬取不同关键词
- 反检测: 使用playwright-stealth绕过反爬机制
- 自动重试: 失败任务自动重试
- 信号量控制: 使用Semaphore控制最大并发数
- 数据保存: 自动保存为JSON格式

================================================================================
                         配置说明
================================================================================

修改 fetch_ecommerce_concurrent.py 中的 main() 函数:

1. 调整并发数:
   scraper = ConcurrentEcommerceScraper(max_concurrent=5)
   # 建议: 普通电脑 3-5, 高配电脑 8-10

2. 启用可视化浏览器:
   scraper = ConcurrentEcommerceScraper(headless=False)
   # 可以看到浏览器窗口，便于调试

3. 添加爬取任务:
   tasks = [
       {"platform": "jd", "keyword": "iPhone", "max_items": 10},
       {"platform": "amazon", "keyword": "laptop", "max_items": 10},
       # 添加更多任务...
   ]

================================================================================
                         注意事项
================================================================================

1. 网络要求: 需要稳定的网络连接
2. 内存要求: 每个标签页约消耗100-200MB内存
3. 反爬风险: 并发过高可能导致IP被封，建议配合代理使用
4. 淘宝限制: 淘宝反爬最强，可能需要登录或使用高级反爬技术
5. 数据延迟: 电商页面加载较慢，每个任务可能需要5-15秒

================================================================================
"""
    print(instructions)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--install":
        install_instructions()
    else:
        success = check_installation()
        if not success:
            print("\n需要安装依赖，运行以下命令:")
            print("  pip install playwright playwright-stealth")
            print("  playwright install chromium")
            print("\n或查看详细安装说明:")
            print("  python check_playwright.py --install")
