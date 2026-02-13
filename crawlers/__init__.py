"""
爬虫模块集合 V0.1.0
支持: 金融、电商、电子元件、社交媒体、雷达芯片价格
"""

from .financial.stock_crawler import StockCrawler
from .ecommerce.product_crawler import EcommerceCrawler
from .ecommerce.electronic_component_crawler import ElectronicComponentCrawler, ComponentCategory
from .social.social_crawler import SocialMediaCrawler
from .anti_crawler import AntiCrawlerBypass, create_anti_crawler
from .config.cookie_manager import CookieManager

__all__ = [
    # 核心爬虫
    "StockCrawler",
    "EcommerceCrawler",
    "ElectronicComponentCrawler",
    "ComponentCategory",
    "SocialMediaCrawler",
    # 反爬虫模块
    "AntiCrawlerBypass",
    "create_anti_crawler",
    # Cookie管理
    "CookieManager",
]

# 版本信息
__version__ = "0.1.0"
