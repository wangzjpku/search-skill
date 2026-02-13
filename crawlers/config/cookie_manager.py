"""
Cookie配置管理器
用于配置电商平台的登录Cookie
"""

import json
import os
from pathlib import Path
from typing import Dict, Optional

# Cookie存储文件
COOKIE_FILE = Path(__file__).parent.parent / "config" / "cookies.json"


class CookieManager:
    """Cookie管理器"""

    # 平台配置
    PLATFORMS = {
        "jd": {
            "name": "京东",
            "domain": ".jd.com",
            "cookie_keys": ["pt_key", "pt_pin", "wskey", "wxsid"]
        },
        "taobao": {
            "name": "淘宝",
            "domain": ".taobao.com",
            "cookie_keys": ["cookie2", "_tb_token_", "isg", "l"]
        },
        "tmall": {
            "name": "天猫",
            "domain": ".tmall.com",
            "cookie_keys": ["cookie2", "_tb_token_", "isg", "tl"]
        },
        "pinduoduo": {
            "name": "拼多多",
            "domain": ".pinduoduo.com",
            "cookie_keys": ["PDD_BM", "webp", "passid"]
        },
        "1688": {
            "name": "1688",
            "domain": ".1688.com",
            "cookie_keys": ["cookie2", "_tb_token_", "isg", "ali_ab"]
        },
        "smzdm": {
            "name": "什么值得买",
            "domain": ".smzdm.com",
            "cookie_keys": ["smzdm_id", "userId", "sess"]
        }
    }

    @classmethod
    def load_cookies(cls) -> Dict[str, str]:
        """加载保存的Cookie"""
        if COOKIE_FILE.exists():
            try:
                with open(COOKIE_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return {}

    @classmethod
    def save_cookies(cls, cookies: Dict[str, str]) -> bool:
        """保存Cookie"""
        COOKIE_FILE.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(COOKIE_FILE, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f"保存Cookie失败: {e}")
            return False

    @classmethod
    def get_cookie_header(cls, platform: str) -> Optional[Dict]:
        """获取指定平台的Cookie请求头"""
        cookies = cls.load_cookies()
        platform_cookies = cookies.get(platform, "")

        if not platform_cookies:
            return None

        # 转换为请求头格式
        return {
            "Cookie": platform_cookies,
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": f"https://{cls.PLATFORMS.get(platform, {}).get('domain', '')}/",
        }

    @classmethod
    def add_cookie(cls, platform: str, cookie_string: str) -> bool:
        """添加Cookie"""
        cookies = cls.load_cookies()
        cookies[platform] = cookie_string
        return cls.save_cookies(cookies)

    @classmethod
    def remove_cookie(cls, platform: str) -> bool:
        """删除Cookie"""
        cookies = cls.load_cookies()
        if platform in cookies:
            del cookies[platform]
            return cls.save_cookies(cookies)
        return False

    @classmethod
    def list_platforms(cls) -> Dict[str, bool]:
        """列出所有平台及其Cookie状态"""
        cookies = cls.load_cookies()
        result = {}
        for platform, config in cls.PLATFORMS.items():
            result[config["name"]] = platform in cookies
        return result


def print_guide():
    """打印配置指南"""
    print("=" * 70)
    print("Cookie配置指南")
    print("=" * 70)

    print("""
【如何获取Cookie】

1. Chrome浏览器获取Cookie:
   - 登录目标网站 (如京东、淘宝)
   - 按 F12 打开开发者工具
   - 切换到 Application(应用) 标签
   - 左侧 Cookies → 选择网站域名
   - 复制所有Cookie值（格式：key=value; key=value...）

2. 简单方法（复制全部Cookie）:
   - 登录网站后
   - 按 F12 → Console(控制台)
   - 粘贴: copy(document.cookie)
   - 回车，Cookie已复制到剪贴板

3. 需要的关键Cookie:

   京东(jd):      pt_key, pt_pin
   淘宝(taobao): cookie2, _tb_token_
   天猫(tmall):  cookie2, _tb_token_
   拼多多(pdd):   PDD_BM, webp
   1688:         cookie2, _tb_token_

【如何配置Cookie】

方法1: 运行配置脚本
   python -c "from crawlers.config.cookie_manager import CookieManager; \\
              CookieManager.add_cookie('jd', '您的Cookie字符串')"

方法2: 直接编辑文件
   打开 crawler_system/config/cookies.json
   添加: {"jd": "pt_key=xxx; pt_pin=xxx; ..."}

【验证Cookie是否有效】
   python -c "from crawlers.config.cookie_manager import CookieManager; \\
              print(CookieManager.list_platforms())"
""")

    print("=" * 70)


if __name__ == "__main__":
    print_guide()

    # 显示当前状态
    print("\n当前Cookie状态:")
    status = CookieManager.list_platforms()
    for name, has_cookie in status.items():
        status_str = "✓ 已配置" if has_cookie else "✗ 未配置"
        print(f"  {name}: {status_str}")
