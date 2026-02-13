#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Playwright爬虫示例 - 使用真实浏览器绕过反爬虫
测试电商网站数据采集
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

# Playwright爬虫类
class PlaywrightCrawler:
    """基于Playwright的爬虫 - 模拟真实浏览器行为"""
    
    def __init__(self, headless=True):
        self.headless = headless
        self.data = []
    
    async def crawl_jd_products(self, keyword="手机", max_pages=1):
        """
        爬取京东商品数据
        使用Playwright模拟真实浏览器
        """
        from playwright.async_api import async_playwright
        
        results = []
        
        async with async_playwright() as p:
            # 启动浏览器
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            )
            
            # 添加脚本防止检测
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """)
            
            page = await context.new_page()
            
            try:
                # 访问京东搜索页面
                search_url = f"https://search.jd.com/Search?keyword={keyword}&enc=utf-8"
                print(f"正在访问: {search_url}")
                
                await page.goto(search_url, wait_until='networkidle', timeout=60000)
                await page.wait_for_timeout(3000)  # 等待页面完全加载
                
                # 等待商品列表加载
                await page.wait_for_selector('.gl-item', timeout=10000)
                
                # 提取商品数据
                products = await page.query_selector_all('.gl-item')
                print(f"找到 {len(products)} 个商品")
                
                for product in products[:10]:  # 只取前10个
                    try:
                        # 商品标题
                        title_elem = await product.query_selector('.p-name a')
                        title = await title_elem.inner_text() if title_elem else ''
                        title = title.strip().replace('\n', ' ')
                        
                        # 价格
                        price_elem = await product.query_selector('.p-price .J_price')
                        price = await price_elem.inner_text() if price_elem else ''
                        
                        # 店铺
                        shop_elem = await product.query_selector('.p-shop a')
                        shop = await shop_elem.inner_text() if shop_elem else ''
                        
                        # 销量
                        commit_elem = await product.query_selector('.p-commit a')
                        commit = await commit_elem.inner_text() if commit_elem else ''
                        
                        # 链接
                        link_elem = await product.query_selector('.p-name a')
                        link = await link_elem.get_attribute('href') if link_elem else ''
                        if link and not link.startswith('http'):
                            link = 'https:' + link
                        
                        product_data = {
                            'platform': '京东',
                            'keyword': keyword,
                            'name': title[:100],
                            'price': price,
                            'shop_name': shop,
                            'sales': commit,
                            'url': link,
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        }
                        
                        results.append(product_data)
                        print(f"  ✓ 已获取: {title[:50]}...")
                        
                    except Exception as e:
                        print(f"  ✗ 解析商品失败: {e}")
                        continue
                
                # 截图保存
                await page.screenshot(path=f'jd_search_{keyword}.png', full_page=True)
                print(f"截图已保存: jd_search_{keyword}.png")
                
            except Exception as e:
                print(f"爬取失败: {e}")
                await page.screenshot(path=f'jd_error_{keyword}.png')
            
            finally:
                await browser.close()
        
        return results
    
    async def crawl_taobao_products(self, keyword="耳机", max_pages=1):
        """
        爬取淘宝商品数据
        注意：淘宝有严格的反爬虫机制
        """
        from playwright.async_api import async_playwright
        
        results = []
        
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=self.headless)
            context = await browser.new_context(
                viewport={'width': 1920, 'height': 1080}
            )
            
            page = await context.new_page()
            
            try:
                # 淘宝需要登录，这里使用搜索页面
                search_url = f"https://s.taobao.com/search?q={keyword}"
                print(f"正在访问: {search_url}")
                
                await page.goto(search_url, wait_until='networkidle', timeout=60000)
                await page.wait_for_timeout(5000)
                
                # 等待商品加载
                await page.wait_for_selector('.item', timeout=10000)
                
                # 提取数据
                products = await page.query_selector_all('.item')
                print(f"找到 {len(products)} 个商品")
                
                for product in products[:5]:
                    try:
                        title_elem = await product.query_selector('.title')
                        title = await title_elem.inner_text() if title_elem else ''
                        
                        price_elem = await product.query_selector('.price')
                        price = await price_elem.inner_text() if price_elem else ''
                        
                        results.append({
                            'platform': '淘宝',
                            'keyword': keyword,
                            'name': title,
                            'price': price,
                            'crawl_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                        })
                        
                    except Exception as e:
                        continue
                
            except Exception as e:
                print(f"淘宝爬取失败: {e}")
            
            finally:
                await browser.close()
        
        return results


# 同步包装函数
def crawl_with_playwright(site='jd', keyword='手机'):
    """
    使用Playwright爬取电商数据
    
    Args:
        site: 'jd' 或 'taobao'
        keyword: 搜索关键词
    """
    import asyncio
    
    crawler = PlaywrightCrawler(headless=True)  # headless=False可以看到浏览器窗口
    
    async def main():
        if site == 'jd':
            results = await crawler.crawl_jd_products(keyword)
        elif site == 'taobao':
            results = await crawler.crawl_taobao_products(keyword)
        else:
            print(f"不支持的网站: {site}")
            return []
        
        return results
    
    return asyncio.run(main())


if __name__ == "__main__":
    print("="*70)
    print("Playwright爬虫测试 - 模拟真实浏览器")
    print("="*70)
    print()
    
    # 测试京东
    print("测试1: 京东商品搜索 (关键词: 手机)")
    print("-"*70)
    
    try:
        results = crawl_with_playwright('jd', '手机')
        
        print()
        print(f"成功获取 {len(results)} 个商品")
        print()
        
        # 显示结果
        for i, product in enumerate(results[:5], 1):
            print(f"{i}. {product['name'][:60]}")
            print(f"   价格: {product['price']} | 店铺: {product['shop_name']} | 销量: {product['sales']}")
            print()
        
        # 保存到JSON
        output_file = f'jd_products_{keyword}_{datetime.now().strftime(\"%Y%m%d_%H%M%S\")}.json'
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        
        print(f"数据已保存到: {output_file}")
        
    except Exception as e:
        print(f"测试失败: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    print("="*70)
    print("测试完成")
    print("="*70)
    print()
    print("说明:")
    print("- Playwright模拟真实Chrome浏览器")
    print("- 可以绕过大部分反爬虫检测")
    print("- 支持JavaScript动态页面")
    print("- 支持截图、点击、滚动等操作")
    print("- 注意: 仍需要遵守网站的robots.txt和使用条款")
