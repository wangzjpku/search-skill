#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Cookie配置脚本
用于快速配置电商平台的登录Cookie
"""

import sys
import os

# 修复Windows控制台编码问题
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 确保可以导入模块
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from crawlers.config.cookie_manager import CookieManager, print_guide


def main():
    print("\n" + "=" * 70)
    print("Cookie配置工具")
    print("=" * 70)

    # 显示当前状态
    print("\n当前Cookie状态:")
    status = CookieManager.list_platforms()
    for name, has_cookie in status.items():
        status_str = "✓ 已配置" if has_cookie else "✗ 未配置"
        print(f"  {name}: {status_str}")

    # 显示可用平台
    print("\n支持的平台:")
    for platform, config in CookieManager.PLATFORMS.items():
        print(f"  - {config['name']} ({platform})")

    print("\n" + "-" * 70)
    print("使用说明:")
    print("-" * 70)
    print("""
方法1: 命令行添加Cookie
    python setup_cookie.py add jd "pt_key=xxx;pt_pin=xxx;..."

方法2: 交互式添加
    python setup_cookie.py interactive

方法3: 查看配置指南
    python setup_cookie.py guide
""")

    # 解析命令行参数
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()

        if command == "add" and len(sys.argv) >= 4:
            platform = sys.argv[2]
            cookie_string = sys.argv[3]

            if CookieManager.add_cookie(platform, cookie_string):
                print(f"\n✓ 成功添加 {platform} 的Cookie")
            else:
                print(f"\n✗ 添加Cookie失败")

        elif command == "interactive":
            print("\n" + "=" * 70)
            print("交互式Cookie配置")
            print("=" * 70)

            print("\n支持的平台:")
            for platform, config in CookieManager.PLATFORMS.items():
                print(f"  {platform}: {config['name']}")

            platform = input("\n请输入平台代码 (如 jd): ").strip()
            if platform in CookieManager.PLATFORMS:
                print(f"\n请输入{CookieManager.PLATFORMS[platform]['name']}的Cookie字符串:")
                print("(在浏览器登录后，按F12→Console→输入copy(document.cookie))")
                cookie_string = input("Cookie: ").strip()

                if cookie_string:
                    if CookieManager.add_cookie(platform, cookie_string):
                        print(f"\n✓ 成功添加 {platform} 的Cookie!")
                    else:
                        print("\n✗ 添加失败")
                else:
                    print("\n✗ Cookie不能为空")
            else:
                print(f"\n✗ 无效的平台代码: {platform}")

        elif command == "guide":
            print_guide()

        elif command == "clear" and len(sys.argv) >= 3:
            platform = sys.argv[2]
            if CookieManager.remove_cookie(platform):
                print(f"\n✓ 已删除 {platform} 的Cookie")
            else:
                print(f"\n✗ 删除失败")

        else:
            print("未知命令")
    else:
        # 显示帮助
        print_guide()


if __name__ == "__main__":
    main()
