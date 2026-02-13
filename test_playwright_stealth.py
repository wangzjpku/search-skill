#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright完整解决方案
针对京东反爬虫的增强版爬虫
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout


class PlaywrightJDCrawler:
    """京东爬虫 - Playwright增强版"""
    
    def __init__(self, headless=True):
        self.headless = headless
        self.results = []
    
    def crawl_with_stealth(self, keyword="手机", max_items=5):
        """
        使用stealth模式爬取京东
        包含多种反检测技术
        """
        with sync_playwright() as p:
            print("="*70)
            print("Playwright京东爬虫 - 增强版")
            print("="*70)
            print()
            
            # 启动浏览器
            print("[1/6] 启动浏览器...")
            browser = p.chromium.launch(
                headless=self.headless,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                ]
            )
            
            # 创建上下文 - 模拟真实用户环境
            print("[2/6] 配置浏览器上下文...")
            context = browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='zh-CN',
                timezone_id='Asia/Shanghai',
                permissions=['geolocation'],
                color_scheme='light',
            )
            
            # 添加反检测脚本
            context.add_init_script("""
                // 覆盖webdriver标记
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                
                // 添加语言支持
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['zh-CN', 'zh', 'en']
                });
                
                // 添加插件
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [
                        {name: "Chrome PDF Plugin"},
                        {name: "Chrome PDF Viewer"},
                        {name: "Native Client"}
                    ]
                });
                
                // 覆盖权限
                const originalQuery = window.navigator.permissions.query;
                window.navigator.permissions.query = (parameters) => (
                    parameters.name === 'notifications' 
                        ? Promise.resolve({state: Notification.permission})
                        : originalQuery(parameters)
                );
            """)
            
            # 创建页面
            page = context.new_page()
            
            try:
                # 访问京东首页（先建立信任）
                print("[3/6] 访问京东首页...")
                page.goto('https://www.jd.com', wait_until='networkidle', timeout=60000)
                page.wait_for_timeout(2000)
                
                # 搜索商品
                print(f"[4/6] 搜索商品: {keyword}...")
                search_box = page.locator('#key')
                search_box.fill(keyword)
                page.wait_for_timeout(500)
                
                # 点击搜索按钮
                search_btn = page.locator('.button')
                search_btn.click()
                
                # 等待搜索结果
                print("[5/6] 等待搜索结果加载...")
                page.wait_for_load_state('networkidle')
                page.wait_for_timeout(3000)
                
                # 尝试多种选择器
                selectors = [
                    '.gl-item',
                    '#J_goodsList .gl-item',
                    '.goods-item',
                    '[data-sku]',
                ]
                
                products = []
                for selector in selectors:
                    try:
                        products = page.locator(selector).all()
                        if len(products) > 0:
                            print(f"  ✓ 使用选择器 '{selector}' 找到 {len(products)} 个商品")
                            break
                    except Exception:
                        continue
                
                if not products:
                    print("  ✗ 未找到商品，可能触发了反爬虫机制")
                    # 保存截图用于调试
                    page.screenshot(path=f'jd_no_products_{datetime.now().strftime(\"%H%M%S\")}.png')
                    return []
                
                # 提取商品数据
                print(f"[6/6] 提取前 {max_items} 个商品数据...")
                for i, product in enumerate(products[:max_items]):
                    try:
                        # 尝试多种方式获取数据
                        data = {}
                        
                        # 商品名称
                        try:
                            data['name'] = product.locator('.p-name em').first.inner_text()
                        except Exception:
                            try:
                                data['name'] = product.locator('.p-name a').first.get_attribute('title') or ''
                            except Exception:
                                data['name'] = ''
                        
                        # 价格
                        try:
                            data['price'] = product.locator('.p-price i').first.inner_text()
                        except Exception:
                            try:
                                data['price'] = product.locator('.p-price .J_price').first.inner_text()
                            except Exception:
                                data['price'] = '0'
                        
                        # 店铺
                        try:
                            data['shop'] = product.locator('.p-shop a').first.inner_text()
                        except Exception:
                            data['shop'] = ''
                        
                        # 评论
                        try:
                            data['comment'] = product.locator('.p-commit a').first.inner_text()
                        except Exception:
                            data['comment'] = ''
                        
                        data['keyword'] = keyword
                        data['platform'] = '京东'
                        data['crawl_time'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        
                        self.results.append(data)
                        print(f"  [{i+1}] {data['name'][:50]}... - ¥{data['price']}")
                        
                    except Exception as e:
                        print(f"  解析商品 {i+1} 失败: {e}")
                        continue
                
                # 截图
                timestamp = datetime.now().strftime('%H%M%S')
                screenshot_path = f'jd_success_{timestamp}.png'
                page.screenshot(path=screenshot_path, full_page=False)
                print(f"\n✓ 截图已保存: {screenshot_path}")
                
            except PlaywrightTimeout:
                print("  ✗ 页面加载超时")
                page.screenshot(path=f'jd_timeout_{datetime.now().strftime(\"%H%M%S\")}.png')
            except Exception as e:
                print(f"  ✗ 爬取出错: {e}")
                page.screenshot(path=f'jd_error_{datetime.now().strftime(\"%H%M%S\")}.png')
            
            finally:
                browser.close()
                print("\n浏览器已关闭")
        
        return self.results


def main():
    """主函数"""
    print("\n" + "="*70)
    print("Playwright京东爬虫 - 反检测增强版")
    print("="*70)
    print()
    
    keyword = "手机"
    print(f"搜索关键词: {keyword}")
    print()
    
    crawler = PlaywrightJDCrawler(headless=True)
    results = crawler.crawl_with_stealth(keyword, max_items=5)
    
    print()
    print("="*70)
    print("爬取结果")
    print("="*70)
    print()
    
    if results:
        print(f"成功获取 {len(results)} 个商品:\n")
        for i, item in enumerate(results, 1):
            print(f"{i}. {item['name']}")
            print(f"   价格: ¥{item['price']}")
            print(f"   店铺: {item['shop']}")
            print(f"   评论: {item['comment']}")
            print()
        
        # 保存结果
        output_file = f'jd_results_{datetime.now().strftime(\"%Y%m%d_%H%M%S\")}.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"数据已保存到: {output_file}")
        
    else:
        print("✗ 未能获取商品数据")
        print()
        print("可能原因:")
        print("1. 京东反爬虫机制升级")
        print("2. 需要登录才能搜索")
        print("3. IP被限制")
        print("4. 页面结构变化")
        print()
        print("建议:")
        print("- 使用代理IP池")
        print("- 添加登录功能")
        print("- 降低请求频率")
        print("- 使用官方API")
    
    print()
    print("="*70)
    print("测试完成")
    print("="*70)


if __name__ == "__main__":
    main()
