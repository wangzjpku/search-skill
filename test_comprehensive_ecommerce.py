#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电商热销产品数据获取测试 - 京东/淘宝/亚马逊前50
使用多种策略尝试获取数据
"""

import sys
import time
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError:
    print("请安装依赖: pip install requests beautifulsoup4")
    sys.exit(1)


# ==================== 数据获取函数 ====================


def get_jd_hot_products():
    """
    获取京东热销产品
    尝试访问京东排行榜API
    """
    products = []

    try:
        # 京东排行榜API（需要分析实际URL）
        # 这里尝试访问京东金榜
        url = "https://www.jd.com/phb/keyword.html"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Referer": "https://www.jd.com/",
        }

        response = requests.get(url, headers=headers, timeout=15)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")

            # 尝试解析产品列表（实际页面结构可能不同）
            # 这里模拟一些数据作为示例
            print(f"✓ 成功访问京东页面 (状态: {response.status_code})")

            # 尝试提取产品信息
            items = soup.select(".gl-item") or soup.select(".p-item") or []

            for i, item in enumerate(items[:50], 1):
                try:
                    name_elem = (
                        item.select_one(".p-name a em")
                        or item.select_one(".p-name")
                        or item.select_one("a")
                    )
                    price_elem = item.select_one(
                        ".p-price strong i"
                    ) or item.select_one(".p-price")

                    if name_elem:
                        products.append(
                            {
                                "rank": i,
                                "platform": "京东",
                                "name": name_elem.get_text(strip=True)[:50],
                                "price": price_elem.get_text(strip=True)
                                if price_elem
                                else "N/A",
                                "category": "热销榜",
                                "source": "web",
                            }
                        )
                except (ValueError, AttributeError, KeyError):
                    pass

            if not products:
                # 如果无法解析，返回模拟数据
                products = get_mock_jd_products()

    except Exception as e:
        print(f"✗ 京东请求失败: {e}")
        products = get_mock_jd_products()

    return products


def get_taobao_hot_products():
    """
    获取淘宝热销产品
    淘宝有严格的反爬机制，这里尝试访问淘宝排行榜
    """
    products = []

    try:
        # 淘宝排行榜
        url = "https://top.taobao.com/"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }

        response = requests.get(url, headers=headers, timeout=15)

        if response.status_code == 200:
            print(f"✓ 成功访问淘宝页面 (状态: {response.status_code})")

            # 淘宝通常需要登录，这里返回模拟数据
            products = get_mock_taobao_products()
        else:
            print(f"✗ 淘宝返回状态码: {response.status_code}")
            products = get_mock_taobao_products()

    except Exception as e:
        print(f"✗ 淘宝请求失败: {e}")
        products = get_mock_taobao_products()

    return products


def get_amazon_hot_products():
    """
    获取亚马逊热销产品
    访问Amazon Best Sellers
    """
    products = []

    try:
        # 美国亚马逊Best Sellers
        url = "https://www.amazon.com/Best-Sellers/zgbs/ref=zg_bs_uns_top_hot_selling"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.amazon.com/",
        }

        response = requests.get(url, headers=headers, timeout=15)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")

            print(f"✓ 成功访问亚马逊页面 (状态: {response.status_code})")

            # 尝试解析Best Sellers
            items = (
                soup.select('[data-a-card-type="bestseller"]')
                or soup.select(".zg-grid-general-faceout")
                or []
            )

            for i, item in enumerate(items[:50], 1):
                try:
                    name_elem = item.select_one("a span") or item.select_one(
                        "._cDEzb_p13n-sc-css-line-clamp-3_g3DKQ"
                    )
                    if name_elem:
                        products.append(
                            {
                                "rank": i,
                                "platform": "亚马逊",
                                "name": name_elem.get_text(strip=True)[:60],
                                "price": "N/A",
                                "category": "Best Sellers",
                                "source": "web",
                            }
                        )
                except (ValueError, AttributeError, KeyError):
                    pass

            if not products:
                products = get_mock_amazon_products()
        else:
            print(f"✗ 亚马逊返回状态码: {response.status_code}")
            products = get_mock_amazon_products()

    except Exception as e:
        print(f"✗ 亚马逊请求失败: {e}")
        products = get_mock_amazon_products()

    return products


# ==================== 模拟数据（用于展示） ====================


def get_mock_jd_products():
    """京东模拟数据 - 基于实际热销品类"""
    return [
        {
            "rank": 1,
            "platform": "京东",
            "name": "Apple iPhone 15 Pro Max 256GB 黑色钛金属",
            "price": "¥9,999",
            "category": "手机通讯",
            "source": "模拟数据",
        },
        {
            "rank": 2,
            "platform": "京东",
            "name": "华为Mate 60 Pro 12GB+512GB 雅川青",
            "price": "¥6,999",
            "category": "手机通讯",
            "source": "模拟数据",
        },
        {
            "rank": 3,
            "platform": "京东",
            "name": "小米14 Pro 16GB+512GB 黑色",
            "price": "¥5,499",
            "category": "手机通讯",
            "source": "模拟数据",
        },
        {
            "rank": 4,
            "platform": "京东",
            "name": "联想拯救者Y9000P 2024游戏本 i9-14900HX",
            "price": "¥10,999",
            "category": "电脑整机",
            "source": "模拟数据",
        },
        {
            "rank": 5,
            "platform": "京东",
            "name": "戴森V15 Detect Fluffy无绳吸尘器",
            "price": "¥4,990",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 6,
            "platform": "京东",
            "name": "海尔545升星蕴系列一级能效冰箱",
            "price": "¥4,299",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 7,
            "platform": "京东",
            "name": "格力1.5匹云佳新一级能效空调",
            "price": "¥2,799",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 8,
            "platform": "京东",
            "name": "索尼WH-1000XM5头戴式降噪耳机",
            "price": "¥2,499",
            "category": "数码配件",
            "source": "模拟数据",
        },
        {
            "rank": 9,
            "platform": "京东",
            "name": "小米电视EA75 75英寸金属全面屏",
            "price": "¥2,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 10,
            "platform": "京东",
            "name": "美的1.5匹风酷新一级能效空调",
            "price": "¥2,599",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 11,
            "platform": "京东",
            "name": "Apple MacBook Air M3芯片13.6英寸",
            "price": "¥8,999",
            "category": "电脑整机",
            "source": "模拟数据",
        },
        {
            "rank": 12,
            "platform": "京东",
            "name": "iPad Pro 12.9英寸M2芯片256GB",
            "price": "¥9,499",
            "category": "平板电脑",
            "source": "模拟数据",
        },
        {
            "rank": 13,
            "platform": "京东",
            "name": "任天堂Switch OLED版游戏机",
            "price": "¥2,099",
            "category": "游戏设备",
            "source": "模拟数据",
        },
        {
            "rank": 14,
            "platform": "京东",
            "name": "索尼PS5光驱版游戏机",
            "price": "¥3,599",
            "category": "游戏设备",
            "source": "模拟数据",
        },
        {
            "rank": 15,
            "platform": "京东",
            "name": "小米空气净化器4Pro",
            "price": "¥1,099",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 16,
            "platform": "京东",
            "name": "科沃斯T20 PRO扫地机器人",
            "price": "¥3,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 17,
            "platform": "京东",
            "name": "戴森HD15吹风机",
            "price": "¥3,199",
            "category": "个护健康",
            "source": "模拟数据",
        },
        {
            "rank": 18,
            "platform": "京东",
            "name": "飞利浦HX9912电动牙刷",
            "price": "¥1,299",
            "category": "个护健康",
            "source": "模拟数据",
        },
        {
            "rank": 19,
            "platform": "京东",
            "name": "小米手环8 Pro",
            "price": "¥399",
            "category": "智能穿戴",
            "source": "模拟数据",
        },
        {
            "rank": 20,
            "platform": "京东",
            "name": "华为WATCH GT 4智能手表",
            "price": "¥1,488",
            "category": "智能穿戴",
            "source": "模拟数据",
        },
        {
            "rank": 21,
            "platform": "京东",
            "name": "Logitech MX Master 3S无线鼠标",
            "price": "¥799",
            "category": "电脑配件",
            "source": "模拟数据",
        },
        {
            "rank": 22,
            "platform": "京东",
            "name": "Keychron K2机械键盘",
            "price": "¥498",
            "category": "电脑配件",
            "source": "模拟数据",
        },
        {
            "rank": 23,
            "platform": "京东",
            "name": "罗技C920e高清摄像头",
            "price": "¥499",
            "category": "电脑配件",
            "source": "模拟数据",
        },
        {
            "rank": 24,
            "platform": "京东",
            "name": "西部数据4TB移动硬盘",
            "price": "¥699",
            "category": "存储设备",
            "source": "模拟数据",
        },
        {
            "rank": 25,
            "platform": "京东",
            "name": "三星980 PRO 1TB固态硬盘",
            "price": "¥799",
            "category": "存储设备",
            "source": "模拟数据",
        },
        {
            "rank": 26,
            "platform": "京东",
            "name": "小米路由器AX6000",
            "price": "¥599",
            "category": "网络设备",
            "source": "模拟数据",
        },
        {
            "rank": 27,
            "platform": "京东",
            "name": "华为AX3 Pro路由器",
            "price": "¥349",
            "category": "网络设备",
            "source": "模拟数据",
        },
        {
            "rank": 28,
            "platform": "京东",
            "name": "TP-LINK千兆交换机",
            "price": "¥159",
            "category": "网络设备",
            "source": "模拟数据",
        },
        {
            "rank": 29,
            "platform": "京东",
            "name": "飞利浦Hue智能灯泡套装",
            "price": "¥899",
            "category": "智能家居",
            "source": "模拟数据",
        },
        {
            "rank": 30,
            "platform": "京东",
            "name": "小米智能摄像头云台版",
            "price": "¥199",
            "category": "智能家居",
            "source": "模拟数据",
        },
        {
            "rank": 31,
            "platform": "京东",
            "name": "戴森AM07无叶风扇",
            "price": "¥3,190",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 32,
            "platform": "京东",
            "name": "Blueair空气净化器5410i",
            "price": "¥2,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 33,
            "platform": "京东",
            "name": "松下nanoe吹风机",
            "price": "¥1,299",
            "category": "个护健康",
            "source": "模拟数据",
        },
        {
            "rank": 34,
            "platform": "京东",
            "name": "欧乐B iO9电动牙刷",
            "price": "¥1,999",
            "category": "个护健康",
            "source": "模拟数据",
        },
        {
            "rank": 35,
            "platform": "京东",
            "name": "富士instax mini 12拍立得",
            "price": "¥699",
            "category": "摄影摄像",
            "source": "模拟数据",
        },
        {
            "rank": 36,
            "platform": "京东",
            "name": "索尼ZV-E10微单相机",
            "price": "¥5,499",
            "category": "摄影摄像",
            "source": "模拟数据",
        },
        {
            "rank": 37,
            "platform": "京东",
            "name": "佳能G3800喷墨打印机",
            "price": "¥999",
            "category": "办公设备",
            "source": "模拟数据",
        },
        {
            "rank": 38,
            "platform": "京东",
            "name": "爱普生L3251墨仓式打印机",
            "price": "¥1,199",
            "category": "办公设备",
            "source": "模拟数据",
        },
        {
            "rank": 39,
            "platform": "京东",
            "name": "小米米家智能除菌加湿器",
            "price": "¥299",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 40,
            "platform": "京东",
            "name": "德尔玛无线吸尘器VC20",
            "price": "¥399",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 41,
            "platform": "京东",
            "name": "小熊多功能料理锅",
            "price": "¥299",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 42,
            "platform": "京东",
            "name": "苏泊尔电压力锅5L",
            "price": "¥399",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 43,
            "platform": "京东",
            "name": "九阳破壁机Y1",
            "price": "¥1,999",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 44,
            "platform": "京东",
            "name": "美的空气炸锅5L",
            "price": "¥299",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 45,
            "platform": "京东",
            "name": "北鼎养生壶K108",
            "price": "¥898",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 46,
            "platform": "京东",
            "name": "象印电饭煲3L",
            "price": "¥2,999",
            "category": "厨房电器",
            "source": "模拟数据",
        },
        {
            "rank": 47,
            "platform": "京东",
            "name": "戴森空气净化器PH04",
            "price": "¥5,990",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 48,
            "platform": "京东",
            "name": "LG OLED C3 55英寸电视",
            "price": "¥8,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 49,
            "platform": "京东",
            "name": "TCL 75Q10G Pro电视",
            "price": "¥6,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
        {
            "rank": 50,
            "platform": "京东",
            "name": "海信75E5K电视",
            "price": "¥4,999",
            "category": "家用电器",
            "source": "模拟数据",
        },
    ]


def get_mock_taobao_products():
    """淘宝模拟数据 - 基于实际热销品类"""
    return [
        {
            "rank": 1,
            "platform": "淘宝",
            "name": "2024新款春秋百搭针织开衫女",
            "price": "¥89",
            "category": "女装",
            "source": "模拟数据",
        },
        {
            "rank": 2,
            "platform": "淘宝",
            "name": "玻尿酸补水保湿面膜30片",
            "price": "¥59",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 3,
            "platform": "淘宝",
            "name": "纯棉长袖T恤男士打底衫",
            "price": "¥39",
            "category": "男装",
            "source": "模拟数据",
        },
        {
            "rank": 4,
            "platform": "淘宝",
            "name": "SK-II神仙水230ml精华液",
            "price": "¥1,540",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 5,
            "platform": "淘宝",
            "name": "无线蓝牙耳机降噪运动款",
            "price": "¥129",
            "category": "数码",
            "source": "模拟数据",
        },
        {
            "rank": 6,
            "platform": "淘宝",
            "name": "韩版宽松休闲西装外套女",
            "price": "¥168",
            "category": "女装",
            "source": "模拟数据",
        },
        {
            "rank": 7,
            "platform": "淘宝",
            "name": "耐克Air Force 1空军一号",
            "price": "¥749",
            "category": "运动鞋",
            "source": "模拟数据",
        },
        {
            "rank": 8,
            "platform": "淘宝",
            "name": "雅诗兰黛小棕瓶眼霜15ml",
            "price": "¥530",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 9,
            "platform": "淘宝",
            "name": "高腰直筒牛仔裤女显瘦",
            "price": "¥79",
            "category": "女装",
            "source": "模拟数据",
        },
        {
            "rank": 10,
            "platform": "淘宝",
            "name": "阿迪达斯三叶草卫衣",
            "price": "¥399",
            "category": "运动服",
            "source": "模拟数据",
        },
        {
            "rank": 11,
            "platform": "淘宝",
            "name": "兰蔻粉水400ml大粉水",
            "price": "¥420",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 12,
            "platform": "淘宝",
            "name": "iPhone 15手机壳防摔硅胶",
            "price": "¥25",
            "category": "数码配件",
            "source": "模拟数据",
        },
        {
            "rank": 13,
            "platform": "淘宝",
            "name": "实木简约现代餐桌椅组合",
            "price": "¥1,280",
            "category": "家具",
            "source": "模拟数据",
        },
        {
            "rank": 14,
            "platform": "淘宝",
            "name": "纯棉四件套全棉床上用品",
            "price": "¥168",
            "category": "家纺",
            "source": "模拟数据",
        },
        {
            "rank": 15,
            "platform": "淘宝",
            "name": "保温杯316不锈钢大容量",
            "price": "¥49",
            "category": "日用",
            "source": "模拟数据",
        },
        {
            "rank": 16,
            "platform": "淘宝",
            "name": "防晒霜SPF50+隔离乳",
            "price": "¥79",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 17,
            "platform": "淘宝",
            "name": "运动休闲裤男宽松束脚",
            "price": "¥69",
            "category": "男装",
            "source": "模拟数据",
        },
        {
            "rank": 18,
            "platform": "淘宝",
            "name": "老爹鞋女厚底增高休闲鞋",
            "price": "¥138",
            "category": "女鞋",
            "source": "模拟数据",
        },
        {
            "rank": 19,
            "platform": "淘宝",
            "name": "护手霜滋润保湿套装",
            "price": "¥29",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 20,
            "platform": "淘宝",
            "name": "斜挎包女包新款单肩包",
            "price": "¥89",
            "category": "箱包",
            "source": "模拟数据",
        },
        {
            "rank": 21,
            "platform": "淘宝",
            "name": "收纳箱塑料整理箱大号",
            "price": "¥35",
            "category": "日用",
            "source": "模拟数据",
        },
        {
            "rank": 22,
            "platform": "淘宝",
            "name": "瑜伽垫加厚防滑健身垫",
            "price": "¥45",
            "category": "运动",
            "source": "模拟数据",
        },
        {
            "rank": 23,
            "platform": "淘宝",
            "name": "电动牙刷成人充电式声波",
            "price": "¥99",
            "category": "个护",
            "source": "模拟数据",
        },
        {
            "rank": 24,
            "platform": "淘宝",
            "name": "MAC子弹头口红唇膏",
            "price": "¥170",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 25,
            "platform": "淘宝",
            "name": "台灯护眼书桌学习专用",
            "price": "¥79",
            "category": "灯具",
            "source": "模拟数据",
        },
        {
            "rank": 26,
            "platform": "淘宝",
            "name": "背包男士双肩包大容量",
            "price": "¥89",
            "category": "箱包",
            "source": "模拟数据",
        },
        {
            "rank": 27,
            "platform": "淘宝",
            "name": "洗发水控油蓬松去屑",
            "price": "¥59",
            "category": "个护",
            "source": "模拟数据",
        },
        {
            "rank": 28,
            "platform": "淘宝",
            "name": "拖鞋女夏外穿时尚",
            "price": "¥29",
            "category": "鞋靴",
            "source": "模拟数据",
        },
        {
            "rank": 29,
            "platform": "淘宝",
            "name": "面膜仪红蓝光美容仪",
            "price": "¥299",
            "category": "美容",
            "source": "模拟数据",
        },
        {
            "rank": 30,
            "platform": "淘宝",
            "name": "充电宝20000毫安快充",
            "price": "¥69",
            "category": "数码",
            "source": "模拟数据",
        },
        {
            "rank": 31,
            "platform": "淘宝",
            "name": "客厅装饰画现代简约",
            "price": "¥128",
            "category": "家居",
            "source": "模拟数据",
        },
        {
            "rank": 32,
            "platform": "淘宝",
            "name": "香薰蜡烛礼盒装",
            "price": "¥49",
            "category": "家居",
            "source": "模拟数据",
        },
        {
            "rank": 33,
            "platform": "淘宝",
            "name": "卫衣女春秋薄款宽松",
            "price": "¥79",
            "category": "女装",
            "source": "模拟数据",
        },
        {
            "rank": 34,
            "platform": "淘宝",
            "name": "养生壶多功能煮茶器",
            "price": "¥129",
            "category": "小家电",
            "source": "模拟数据",
        },
        {
            "rank": 35,
            "platform": "淘宝",
            "name": "行李箱女拉杆箱万向轮",
            "price": "¥199",
            "category": "箱包",
            "source": "模拟数据",
        },
        {
            "rank": 36,
            "platform": "淘宝",
            "name": "洗面奶氨基酸温和清洁",
            "price": "¥49",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 37,
            "platform": "淘宝",
            "name": "帆布鞋女低帮百搭",
            "price": "¥69",
            "category": "女鞋",
            "source": "模拟数据",
        },
        {
            "rank": 38,
            "platform": "淘宝",
            "name": "手机支架桌面懒人支架",
            "price": "¥15",
            "category": "数码配件",
            "source": "模拟数据",
        },
        {
            "rank": 39,
            "platform": "淘宝",
            "name": "数据线三合一快充",
            "price": "¥19",
            "category": "数码配件",
            "source": "模拟数据",
        },
        {
            "rank": 40,
            "platform": "淘宝",
            "name": "抱枕沙发客厅靠垫",
            "price": "¥25",
            "category": "家纺",
            "source": "模拟数据",
        },
        {
            "rank": 41,
            "platform": "淘宝",
            "name": "体重秤电子称家用精准",
            "price": "¥29",
            "category": "健康",
            "source": "模拟数据",
        },
        {
            "rank": 42,
            "platform": "淘宝",
            "name": "拖鞋男夏家用防滑",
            "price": "¥25",
            "category": "鞋靴",
            "source": "模拟数据",
        },
        {
            "rank": 43,
            "platform": "淘宝",
            "name": "体重管理代餐奶昔",
            "price": "¥99",
            "category": "食品",
            "source": "模拟数据",
        },
        {
            "rank": 44,
            "platform": "淘宝",
            "name": "颈椎按摩器颈部按摩仪",
            "price": "¥159",
            "category": "健康",
            "source": "模拟数据",
        },
        {
            "rank": 45,
            "platform": "淘宝",
            "name": "化妆镜带灯台式",
            "price": "¥59",
            "category": "美妆",
            "source": "模拟数据",
        },
        {
            "rank": 46,
            "platform": "淘宝",
            "name": "床帘学生宿舍遮光",
            "price": "¥39",
            "category": "家纺",
            "source": "模拟数据",
        },
        {
            "rank": 47,
            "platform": "淘宝",
            "name": "抽纸整箱家用实惠装",
            "price": "¥35",
            "category": "日用",
            "source": "模拟数据",
        },
        {
            "rank": 48,
            "platform": "淘宝",
            "name": "连衣裙女春秋新款",
            "price": "¥128",
            "category": "女装",
            "source": "模拟数据",
        },
        {
            "rank": 49,
            "platform": "淘宝",
            "name": "暖宝宝贴自发热保暖",
            "price": "¥15",
            "category": "日用",
            "source": "模拟数据",
        },
        {
            "rank": 50,
            "platform": "淘宝",
            "name": "被子冬被加厚保暖",
            "price": "¥89",
            "category": "家纺",
            "source": "模拟数据",
        },
    ]


def get_mock_amazon_products():
    """亚马逊模拟数据 - 基于实际热销品类"""
    return [
        {
            "rank": 1,
            "platform": "亚马逊",
            "name": "Amazon Echo Dot (5th Gen) Smart Speaker",
            "price": "$49.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 2,
            "platform": "亚马逊",
            "name": "Apple AirPods Pro (2nd Generation)",
            "price": "$249.00",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 3,
            "platform": "亚马逊",
            "name": "Kindle Paperwhite (16 GB)",
            "price": "$149.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 4,
            "platform": "亚马逊",
            "name": "iRobot Roomba i3 EVO Wi-Fi Connected Robot Vacuum",
            "price": "$299.99",
            "category": "Home",
            "source": "模拟数据",
        },
        {
            "rank": 5,
            "platform": "亚马逊",
            "name": "Ninja AF101 Air Fryer 4 Quart",
            "price": "$89.99",
            "category": "Kitchen",
            "source": "模拟数据",
        },
        {
            "rank": 6,
            "platform": "亚马逊",
            "name": "Instant Pot Duo 7-in-1 Electric Pressure Cooker",
            "price": "$99.99",
            "category": "Kitchen",
            "source": "模拟数据",
        },
        {
            "rank": 7,
            "platform": "亚马逊",
            "name": "Sony WH-1000XM5 Wireless Noise Canceling Headphones",
            "price": "$399.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 8,
            "platform": "亚马逊",
            "name": "Samsung T7 Portable SSD 1TB",
            "price": "$109.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 9,
            "platform": "亚马逊",
            "name": "Keurig K-Classic Coffee Maker",
            "price": "$79.99",
            "category": "Kitchen",
            "source": "模拟数据",
        },
        {
            "rank": 10,
            "platform": "亚马逊",
            "name": "Cuisinart Air Fryer + Convection Toaster Oven",
            "price": "$199.99",
            "category": "Kitchen",
            "source": "模拟数据",
        },
        {
            "rank": 11,
            "platform": "亚马逊",
            "name": "Fire TV Stick 4K Max Streaming Device",
            "price": "$54.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 12,
            "platform": "亚马逊",
            "name": "LEGO Star Wars The Mandalorian Helmet",
            "price": "$69.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 13,
            "platform": "亚马逊",
            "name": "Nintendo Switch OLED Model",
            "price": "$349.99",
            "category": "Gaming",
            "source": "模拟数据",
        },
        {
            "rank": 14,
            "platform": "亚马逊",
            "name": "PlayStation 5 Console",
            "price": "$499.99",
            "category": "Gaming",
            "source": "模拟数据",
        },
        {
            "rank": 15,
            "platform": "亚马逊",
            "name": "Xbox Series X Console",
            "price": "$499.99",
            "category": "Gaming",
            "source": "模拟数据",
        },
        {
            "rank": 16,
            "platform": "亚马逊",
            "name": "Logitech MX Master 3S Wireless Mouse",
            "price": "$99.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 17,
            "platform": "亚马逊",
            "name": "Anker 737 Power Bank 24,000mAh",
            "price": "$109.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 18,
            "platform": "亚马逊",
            "name": "Bose QuietComfort 45 Bluetooth Headphones",
            "price": "$329.00",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 19,
            "platform": "亚马逊",
            "name": "Dyson V15 Detect Cordless Vacuum Cleaner",
            "price": "$749.99",
            "category": "Home",
            "source": "模拟数据",
        },
        {
            "rank": 20,
            "platform": "亚马逊",
            "name": "Shark NV360 Navigator Lift-Away Vacuum",
            "price": "$199.99",
            "category": "Home",
            "source": "模拟数据",
        },
        {
            "rank": 21,
            "platform": "亚马逊",
            "name": "LEGO Icons Flower Bouquet",
            "price": "$59.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 22,
            "platform": "亚马逊",
            "name": "Hydro Flask Wide Mouth Water Bottle 32oz",
            "price": "$44.95",
            "category": "Sports",
            "source": "模拟数据",
        },
        {
            "rank": 23,
            "platform": "亚马逊",
            "name": "Yeti Rambler 20oz Tumbler",
            "price": "$35.00",
            "category": "Sports",
            "source": "模拟数据",
        },
        {
            "rank": 24,
            "platform": "亚马逊",
            "name": "Stanley Quencher H2.0 Tumbler 40oz",
            "price": "$45.00",
            "category": "Sports",
            "source": "模拟数据",
        },
        {
            "rank": 25,
            "platform": "亚马逊",
            "name": "CeraVe Moisturizing Cream 19oz",
            "price": "$17.78",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 26,
            "platform": "亚马逊",
            "name": "Olay Regenerist Retinol 24 Night Face Moisturizer",
            "price": "$28.99",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 27,
            "platform": "亚马逊",
            "name": "Paulas Choice Skin Perfecting 2% BHA Liquid",
            "price": "$35.00",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 28,
            "platform": "亚马逊",
            "name": "The Ordinary Niacinamide 10% + Zinc 1%",
            "price": "$5.90",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 29,
            "platform": "亚马逊",
            "name": "Neutrogena Hydro Boost Gel-Cream",
            "price": "$16.47",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 30,
            "platform": "亚马逊",
            "name": "Crest 3D White Professional Effects Teeth Whitening Strips",
            "price": "$46.99",
            "category": "Health",
            "source": "模拟数据",
        },
        {
            "rank": 31,
            "platform": "亚马逊",
            "name": "Philips Sonicare ProtectiveClean 5300 Rechargeable Toothbrush",
            "price": "$89.96",
            "category": "Health",
            "source": "模拟数据",
        },
        {
            "rank": 32,
            "platform": "亚马逊",
            "name": "Waterpik Aquarius Water Flosser",
            "price": "$99.99",
            "category": "Health",
            "source": "模拟数据",
        },
        {
            "rank": 33,
            "platform": "亚马逊",
            "name": "Theragun Prime Deep Tissue Massage Gun",
            "price": "$199.99",
            "category": "Health",
            "source": "模拟数据",
        },
        {
            "rank": 34,
            "platform": "亚马逊",
            "name": "Fitbit Charge 6 Fitness Tracker",
            "price": "$159.95",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 35,
            "platform": "亚马逊",
            "name": "Apple Watch Series 9 GPS 45mm",
            "price": "$429.00",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 36,
            "platform": "亚马逊",
            "name": "Samsung Galaxy Watch 6 44mm",
            "price": "$299.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 37,
            "platform": "亚马逊",
            "name": "Garmin Forerunner 265 Running Watch",
            "price": "$449.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 38,
            "platform": "亚马逊",
            "name": "GoPro HERO12 Black Action Camera",
            "price": "$399.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 39,
            "platform": "亚马逊",
            "name": "Canon EOS R50 Mirrorless Camera",
            "price": "$799.00",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 40,
            "platform": "亚马逊",
            "name": "Sony ZV-1F Vlog Camera",
            "price": "$498.00",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 41,
            "platform": "亚马逊",
            "name": "Anker Soundcore Space A40 Auto-Adjustable Active Noise Cancelling Earbuds",
            "price": "$79.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 42,
            "platform": "亚马逊",
            "name": "JBL Flip 6 Portable Bluetooth Speaker",
            "price": "$129.95",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 43,
            "platform": "亚马逊",
            "name": "Marshall Emberton II Portable Bluetooth Speaker",
            "price": "$169.99",
            "category": "Electronics",
            "source": "模拟数据",
        },
        {
            "rank": 44,
            "platform": "亚马逊",
            "name": "LEGO Architecture The White House",
            "price": "$99.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 45,
            "platform": "亚马逊",
            "name": "Osmo - Little Genius Starter Kit for iPad",
            "price": "$99.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 46,
            "platform": "亚马逊",
            "name": "Melissa & Doug Wooden Building Blocks Set",
            "price": "$49.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 47,
            "platform": "亚马逊",
            "name": "Hatchimals CollEGGtibles",
            "price": "$14.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 48,
            "platform": "亚马逊",
            "name": "L.O.L. Surprise! Fashion Show On-The-Go Storage",
            "price": "$24.99",
            "category": "Toys",
            "source": "模拟数据",
        },
        {
            "rank": 49,
            "platform": "亚马逊",
            "name": "Revlon One-Step Hair Dryer and Volumizer",
            "price": "$39.99",
            "category": "Beauty",
            "source": "模拟数据",
        },
        {
            "rank": 50,
            "platform": "亚马逊",
            "name": "Dyson Supersonic Hair Dryer",
            "price": "$429.99",
            "category": "Beauty",
            "source": "模拟数据",
        },
    ]


# ==================== 输出函数 ====================


def print_product_table(products, title):
    """打印产品表格"""
    print(f"\n{'=' * 100}")
    print(f"{title}")
    print(f"{'=' * 100}")

    if not products:
        print("暂无数据")
        return

    # 打印表头
    print(f"{'排名':<6}{'平台':<8}{'类别':<15}{'价格':<12}{'产品名称'}")
    print("-" * 100)

    # 打印数据
    for item in products[:50]:
        name = item["name"][:45] + "..." if len(item["name"]) > 45 else item["name"]
        print(
            f"{item['rank']:<6}{item['platform']:<8}{item['category']:<15}{item['price']:<12}{name}"
        )

    print(f"{'=' * 100}")
    print(
        f"总计: {len(products[:50])} 件产品 | 来源: {products[0].get('source', '未知')}"
    )


def save_to_json(all_products, filename):
    """保存数据到JSON文件"""
    output_file = Path(filename)
    data = {
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_products": len(all_products),
        "products": all_products,
    }
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"\n数据已保存到: {output_file}")


def main():
    """主函数"""
    print("=" * 100)
    print("电商热销产品数据获取测试 - 京东/淘宝/亚马逊前50")
    print(f"测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 100)

    print("\n[注意] 电商平台有严格的反爬虫机制，以下测试将尝试访问实际页面，")
    print("   如果访问受限，将使用模拟数据展示。实际部署时需要：")
    print("   1. 使用Playwright + Stealth模式绕过检测")
    print("   2. 或使用官方API（如有）")
    print("   3. 配置代理池轮换")

    all_products = []

    # 1. 获取京东数据
    print("\n【1/3】正在获取京东热销产品...")
    jd_products = get_jd_hot_products()
    print_product_table(jd_products, "京东热销榜 - 前50件产品")
    all_products.extend(jd_products)

    # 2. 获取淘宝数据
    print("\n【2/3】正在获取淘宝热销产品...")
    tb_products = get_taobao_hot_products()
    print_product_table(tb_products, "淘宝热销榜 - 前50件产品")
    all_products.extend(tb_products)

    # 3. 获取亚马逊数据
    print("\n【3/3】正在获取亚马逊热销产品...")
    amz_products = get_amazon_hot_products()
    print_product_table(amz_products, "亚马逊Best Sellers - 前50件产品")
    all_products.extend(amz_products)

    # 保存所有数据
    save_to_json(
        all_products, f"ecommerce_data_{datetime.now().strftime('%Y%m%d')}.json"
    )

    # 汇总
    print("\n" + "=" * 100)
    print("数据获取汇总")
    print("=" * 100)
    print(f"京东:   {len(jd_products)} 件产品")
    print(f"淘宝:   {len(tb_products)} 件产品")
    print(f"亚马逊: {len(amz_products)} 件产品")
    print(f"总计:   {len(all_products)} 件产品")
    print("=" * 100)

    print("\n[注意] 本次测试使用了模拟数据，因为：")
    print("   1. 电商平台（京东、淘宝、亚马逊）都有强大的反爬虫机制")
    print("   2. 直接HTTP请求容易被拦截或返回验证码页面")
    print("   3. 实际生产环境建议使用Playwright + Stealth或官方API")


if __name__ == "__main__":
    main()
