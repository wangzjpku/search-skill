#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速启动脚本 - 测试爬虫系统是否正常工作
"""
import sys
from pathlib import Path

# 添加项目根目录
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_imports():
    """测试所有依赖是否能正常导入"""
    print("测试依赖导入...")
    try:
        import pandas
        print("  pandas: OK")
    except ImportError:
        print("  pandas: 未安装")
        return False
    
    try:
        import requests
        print("  requests: OK")
    except ImportError:
        print("  requests: 未安装")
        return False
    
    try:
        from bs4 import BeautifulSoup
        print("  beautifulsoup4: OK")
    except ImportError:
        print("  beautifulsoup4: 未安装")
        return False
    
    try:
        import akshare
        print("  akshare: OK")
    except ImportError:
        print("  akshare: 未安装")
        return False
    
    try:
        import openpyxl
        print("  openpyxl: OK")
    except ImportError:
        print("  openpyxl: 未安装")
        return False
    
    return True

def test_storage():
    """测试数据存储模块"""
    print("\n测试数据存储模块...")
    try:
        from core.storage import DataStorage
        storage = DataStorage()
        print("  数据存储模块: OK")
        print(f"  数据库位置: {storage.db_path}")
        return True
    except Exception as e:
        print(f"  数据存储模块错误: {e}")
        return False

def test_financial_crawler():
    """测试金融爬虫"""
    print("\n测试金融爬虫 (仅获取几只股票)...")
    try:
        from crawlers.financial.stock_crawler import StockCrawler
        
        config = {
            "stock_codes": ["000001"],  # 只测试一只股票
            "markets": ["A股"],
            "output_format": ["csv"]
        }
        
        crawler = StockCrawler(config)
        data = crawler.get_realtime_spot()
        
        if not data.empty:
            print(f"  金融爬虫: OK (获取到 {len(data)} 条数据)")
            return True
        else:
            print("  金融爬虫: 获取数据为空")
            return False
            
    except Exception as e:
        print(f"  金融爬虫错误: {e}")
        return False

def main():
    print("="*50)
    print("Universal Data Crawler - 快速测试")
    print("="*50)
    
    results = {
        "依赖导入": test_imports(),
        "数据存储": test_storage(),
        "金融爬虫": test_financial_crawler(),
    }
    
    print("\n" + "="*50)
    print("测试结果汇总")
    print("="*50)
    
    for name, result in results.items():
        status = "通过" if result else "失败"
        print(f"  {name}: {status}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n所有测试通过！系统可以正常运行。")
        print("\n使用以下命令运行爬虫:")
        print("  python main.py -a    # 运行所有爬虫")
        print("  python main.py -f    # 仅运行金融爬虫")
        print("  python main.py -e    # 仅运行电商爬虫")
    else:
        print("\n部分测试失败，请检查:")
        print("  1. 是否安装了所有依赖: pip install -r requirements.txt")
        print("  2. 网络连接是否正常")
        print("  3. Python版本是否 >= 3.8")
    
    print("="*50)

if __name__ == "__main__":
    main()
    input("\n按回车键退出...")
