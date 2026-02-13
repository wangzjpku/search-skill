#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
京东商品数据 - 模拟数据生成器
用于开发和测试环境，无需实际爬取

使用方法:
    from crawlers.ecommerce.jd_mock_data import generate_jd_products

    products = generate_jd_products(keyword="iPhone 15", count=50)
"""

import random
from datetime import datetime
from typing import List, Dict

# 商品类别和价格范围
PRODUCT_CATEGORIES = {
    "手机": {
        "brands": ["Apple", "华为", "小米", "OPPO", "vivo", "荣耀", "三星", "一加"],
        "models": [
            "iPhone 15",
            "iPhone 15 Pro",
            "Mate 60",
            "P60",
            "小米14",
            "小米14 Pro",
            "Find X7",
            "X100",
            "Magic 6",
            "S24",
        ],
        "price_range": (2999, 12999),
    },
    "耳机": {
        "brands": ["Apple", "索尼", "BOSE", "小米", "华为", "JBL", "森海塞尔"],
        "models": [
            "AirPods Pro 2",
            "WF-1000XM5",
            "QuietComfort",
            "FreeBuds",
            "SoundSport",
            "Momentum",
        ],
        "price_range": (199, 2499),
    },
    "智能手表": {
        "brands": ["Apple", "华为", "小米", "OPPO", "三星", "Garmin"],
        "models": [
            "Watch Series 9",
            "Watch GT 4",
            "Watch 4",
            "Galaxy Watch 6",
            "Fenix 7",
        ],
        "price_range": (999, 5999),
    },
    "笔记本电脑": {
        "brands": ["Apple", "联想", "戴尔", "惠普", "华硕", "华为", "小米"],
        "models": [
            "MacBook Air",
            "MacBook Pro",
            "ThinkPad",
            "XPS",
            "MateBook",
            "RedmiBook",
        ],
        "price_range": (3999, 24999),
    },
    "平板电脑": {
        "brands": ["Apple", "华为", "小米", "联想", "三星"],
        "models": ["iPad Pro", "iPad Air", "MatePad", "小米平板", "Tab S9"],
        "price_range": (1999, 10999),
    },
}

# 店铺名称
SHOP_NAMES = [
    "京东自营",
    "官方旗舰店",
    "品牌旗舰店",
    "数码专营店",
    "电器商城",
    "手机专营店",
    "数码广场",
    "科技旗舰店",
]

# 商品标签
PRODUCT_TAGS = ["自营", "品牌旗舰", "京东物流", "次日达", "免运费", "新品", "热销"]


def generate_product_name(keyword: str) -> str:
    """生成商品名称"""
    # 根据关键词选择类别
    category = None
    for cat, info in PRODUCT_CATEGORIES.items():
        if cat in keyword or any(k in keyword for k in [cat]):
            category = info
            break

    if not category:
        # 默认使用手机类别
        category = PRODUCT_CATEGORIES["手机"]

    brand = random.choice(category["brands"])
    model = random.choice(category["models"])

    # 添加随机后缀
    suffixes = ["官方标配", "全网通", "5G版", "新品", "现货速发", "送好礼"]
    suffix = random.choice(suffixes) if random.random() > 0.5 else ""

    specs = [
        f"{random.choice([128, 256, 512, 1024])}GB",
        random.choice(["黑色", "白色", "蓝色", "金色", "紫色"]),
    ]
    spec_str = " ".join(specs[: random.randint(1, 2)])

    name = f"{brand} {model} {spec_str}"
    if suffix:
        name += f" {suffix}"

    return name


def generate_price(price_range: tuple) -> float:
    """生成价格"""
    min_price, max_price = price_range
    # 生成更真实的价格（通常以9结尾）
    price = random.randint(min_price, max_price)
    # 将价格调整为以9或99结尾
    if price > 1000:
        price = (price // 100) * 100 + 99
    else:
        price = (price // 10) * 10 + 9
    return float(price)


def generate_original_price(price: float) -> float:
    """生成原价（通常比现价高）"""
    markup = random.uniform(1.1, 1.3)
    original = price * markup
    # 调整为整数
    return round(original, 0)


def generate_discount(price: float, original: float) -> str:
    """生成折扣信息"""
    if original <= price:
        return ""
    discount_rate = price / original
    if discount_rate >= 0.95:
        return ""
    elif discount_rate >= 0.9:
        return "9折"
    elif discount_rate >= 0.8:
        return f"{int(discount_rate * 10)}折"
    else:
        return f"{int(discount_rate * 100)}折"


def generate_sales_count() -> int:
    """生成销量"""
    # 销量通常呈幂律分布
    base = random.randint(1, 1000)
    if random.random() < 0.1:  # 10% 是热销
        base = random.randint(10000, 100000)
    elif random.random() < 0.3:  # 30% 卖得不错
        base = random.randint(1000, 10000)
    return base


def generate_product_id() -> str:
    """生成商品ID"""
    return f"{random.randint(10000000000, 99999999999)}"


def generate_jd_products(keyword: str, count: int = 50) -> List[Dict]:
    """
    生成京东商品模拟数据

    Args:
        keyword: 搜索关键词
        count: 生成数量

    Returns:
        商品列表
    """
    products = []

    # 确定价格范围
    price_range = (1000, 10000)
    for cat, info in PRODUCT_CATEGORIES.items():
        if cat in keyword:
            price_range = info["price_range"]
            break

    for i in range(count):
        name = generate_product_name(keyword)
        price = generate_price(price_range)
        original_price = generate_original_price(price)
        discount = generate_discount(price, original_price)

        product = {
            "platform": "京东",
            "product_id": generate_product_id(),
            "name": name,
            "keyword": keyword,
            "price": price,
            "original_price": original_price,
            "discount": discount,
            "category": keyword,
            "shop_name": random.choice(SHOP_NAMES),
            "sales_count": generate_sales_count(),
            "rating": round(random.uniform(4.0, 5.0), 1),
            "tags": "|".join(random.sample(PRODUCT_TAGS, random.randint(1, 3))),
            "url": f"https://item.jd.com/{generate_product_id()}.html",
            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        products.append(product)

    # 按销量排序
    products.sort(key=lambda x: x["sales_count"], reverse=True)

    return products


def generate_jd_mock_response(keywords: List[str], max_items: int = 50) -> List[Dict]:
    """
    生成京东搜索模拟响应

    Args:
        keywords: 关键词列表
        max_items: 每个关键词最大数量

    Returns:
        商品列表
    """
    all_products = []

    for keyword in keywords:
        # 每个关键词生成随机数量
        count = random.randint(max_items // 2, max_items)
        products = generate_jd_products(keyword, count)
        all_products.extend(products)

    return all_products


def main():
    """测试数据生成"""
    print("=" * 60)
    print("京东商品模拟数据生成器")
    print("=" * 60)

    keywords = ["iPhone 15", "华为手机", "无线耳机"]

    for keyword in keywords:
        print(f"\n【关键词: {keyword}】")
        products = generate_jd_products(keyword, count=10)

        print(f"生成 {len(products)} 个商品:")
        for i, p in enumerate(products[:5], 1):
            print(f"  {i}. [{p['product_id']}] {p['name'][:40]}...")
            print(
                f"     价格: ¥{p['price']} | 销量: {p['sales_count']} | 店铺: {p['shop_name']}"
            )

    print(f"\n{'=' * 60}")
    print("说明: 以上数据为模拟数据，用于开发和测试")
    print("实际生产环境需要使用登录后的真实爬取")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
