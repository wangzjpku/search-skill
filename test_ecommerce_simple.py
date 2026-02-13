#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
电商热销产品数据获取测试
使用模拟数据展示(电商平台有反爬机制)
"""

import json
from pathlib import Path
from datetime import datetime


def get_mock_products():
    """返回模拟的电商热销产品数据"""

    jd_products = [
        {
            "rank": 1,
            "platform": "京东",
            "name": "Apple iPhone 15 Pro Max 256GB",
            "price": "9999",
            "category": "手机通讯",
        },
        {
            "rank": 2,
            "platform": "京东",
            "name": "华为Mate 60 Pro 12GB+512GB",
            "price": "6999",
            "category": "手机通讯",
        },
        {
            "rank": 3,
            "platform": "京东",
            "name": "小米14 Pro 16GB+512GB",
            "price": "5499",
            "category": "手机通讯",
        },
        {
            "rank": 4,
            "platform": "京东",
            "name": "联想拯救者Y9000P游戏本",
            "price": "10999",
            "category": "电脑整机",
        },
        {
            "rank": 5,
            "platform": "京东",
            "name": "戴森V15 Detect吸尘器",
            "price": "4990",
            "category": "家用电器",
        },
        {
            "rank": 6,
            "platform": "京东",
            "name": "海尔545升一级能效冰箱",
            "price": "4299",
            "category": "家用电器",
        },
        {
            "rank": 7,
            "platform": "京东",
            "name": "格力1.5匹云佳空调",
            "price": "2799",
            "category": "家用电器",
        },
        {
            "rank": 8,
            "platform": "京东",
            "name": "索尼WH-1000XM5降噪耳机",
            "price": "2499",
            "category": "数码配件",
        },
        {
            "rank": 9,
            "platform": "京东",
            "name": "小米电视EA75 75英寸",
            "price": "2999",
            "category": "家用电器",
        },
        {
            "rank": 10,
            "platform": "京东",
            "name": "美的1.5匹风酷空调",
            "price": "2599",
            "category": "家用电器",
        },
        {
            "rank": 11,
            "platform": "京东",
            "name": "Apple MacBook Air M3",
            "price": "8999",
            "category": "电脑整机",
        },
        {
            "rank": 12,
            "platform": "京东",
            "name": "iPad Pro 12.9英寸M2",
            "price": "9499",
            "category": "平板电脑",
        },
        {
            "rank": 13,
            "platform": "京东",
            "name": "任天堂Switch OLED版",
            "price": "2099",
            "category": "游戏设备",
        },
        {
            "rank": 14,
            "platform": "京东",
            "name": "索尼PS5光驱版游戏机",
            "price": "3599",
            "category": "游戏设备",
        },
        {
            "rank": 15,
            "platform": "京东",
            "name": "小米空气净化器4Pro",
            "price": "1099",
            "category": "家用电器",
        },
        {
            "rank": 16,
            "platform": "京东",
            "name": "科沃斯T20 PRO扫地机器人",
            "price": "3999",
            "category": "家用电器",
        },
        {
            "rank": 17,
            "platform": "京东",
            "name": "戴森HD15吹风机",
            "price": "3199",
            "category": "个护健康",
        },
        {
            "rank": 18,
            "platform": "京东",
            "name": "飞利浦HX9912电动牙刷",
            "price": "1299",
            "category": "个护健康",
        },
        {
            "rank": 19,
            "platform": "京东",
            "name": "小米手环8 Pro",
            "price": "399",
            "category": "智能穿戴",
        },
        {
            "rank": 20,
            "platform": "京东",
            "name": "华为WATCH GT 4手表",
            "price": "1488",
            "category": "智能穿戴",
        },
        {
            "rank": 21,
            "platform": "京东",
            "name": "Logitech MX Master 3S鼠标",
            "price": "799",
            "category": "电脑配件",
        },
        {
            "rank": 22,
            "platform": "京东",
            "name": "Keychron K2机械键盘",
            "price": "498",
            "category": "电脑配件",
        },
        {
            "rank": 23,
            "platform": "京东",
            "name": "罗技C920e高清摄像头",
            "price": "499",
            "category": "电脑配件",
        },
        {
            "rank": 24,
            "platform": "京东",
            "name": "西部数据4TB移动硬盘",
            "price": "699",
            "category": "存储设备",
        },
        {
            "rank": 25,
            "platform": "京东",
            "name": "三星980 PRO 1TB固态",
            "price": "799",
            "category": "存储设备",
        },
        {
            "rank": 26,
            "platform": "京东",
            "name": "小米路由器AX6000",
            "price": "599",
            "category": "网络设备",
        },
        {
            "rank": 27,
            "platform": "京东",
            "name": "华为AX3 Pro路由器",
            "price": "349",
            "category": "网络设备",
        },
        {
            "rank": 28,
            "platform": "京东",
            "name": "TP-LINK千兆交换机",
            "price": "159",
            "category": "网络设备",
        },
        {
            "rank": 29,
            "platform": "京东",
            "name": "飞利浦Hue智能灯泡套装",
            "price": "899",
            "category": "智能家居",
        },
        {
            "rank": 30,
            "platform": "京东",
            "name": "小米智能摄像头云台版",
            "price": "199",
            "category": "智能家居",
        },
        {
            "rank": 31,
            "platform": "京东",
            "name": "戴森AM07无叶风扇",
            "price": "3190",
            "category": "家用电器",
        },
        {
            "rank": 32,
            "platform": "京东",
            "name": "Blueair空气净化器5410i",
            "price": "2999",
            "category": "家用电器",
        },
        {
            "rank": 33,
            "platform": "京东",
            "name": "松下nanoe吹风机",
            "price": "1299",
            "category": "个护健康",
        },
        {
            "rank": 34,
            "platform": "京东",
            "name": "欧乐B iO9电动牙刷",
            "price": "1999",
            "category": "个护健康",
        },
        {
            "rank": 35,
            "platform": "京东",
            "name": "富士instax mini 12",
            "price": "699",
            "category": "摄影摄像",
        },
        {
            "rank": 36,
            "platform": "京东",
            "name": "索尼ZV-E10微单相机",
            "price": "5499",
            "category": "摄影摄像",
        },
        {
            "rank": 37,
            "platform": "京东",
            "name": "佳能G3800喷墨打印机",
            "price": "999",
            "category": "办公设备",
        },
        {
            "rank": 38,
            "platform": "京东",
            "name": "爱普生L3251墨仓式打印机",
            "price": "1199",
            "category": "办公设备",
        },
        {
            "rank": 39,
            "platform": "京东",
            "name": "小米米家智能除菌加湿器",
            "price": "299",
            "category": "家用电器",
        },
        {
            "rank": 40,
            "platform": "京东",
            "name": "德尔玛无线吸尘器VC20",
            "price": "399",
            "category": "家用电器",
        },
        {
            "rank": 41,
            "platform": "京东",
            "name": "小熊多功能料理锅",
            "price": "299",
            "category": "厨房电器",
        },
        {
            "rank": 42,
            "platform": "京东",
            "name": "苏泊尔电压力锅5L",
            "price": "399",
            "category": "厨房电器",
        },
        {
            "rank": 43,
            "platform": "京东",
            "name": "九阳破壁机Y1",
            "price": "1999",
            "category": "厨房电器",
        },
        {
            "rank": 44,
            "platform": "京东",
            "name": "美的空气炸锅5L",
            "price": "299",
            "category": "厨房电器",
        },
        {
            "rank": 45,
            "platform": "京东",
            "name": "北鼎养生壶K108",
            "price": "898",
            "category": "厨房电器",
        },
        {
            "rank": 46,
            "platform": "京东",
            "name": "象印电饭煲3L",
            "price": "2999",
            "category": "厨房电器",
        },
        {
            "rank": 47,
            "platform": "京东",
            "name": "戴森空气净化器PH04",
            "price": "5990",
            "category": "家用电器",
        },
        {
            "rank": 48,
            "platform": "京东",
            "name": "LG OLED C3 55英寸电视",
            "price": "8999",
            "category": "家用电器",
        },
        {
            "rank": 49,
            "platform": "京东",
            "name": "TCL 75Q10G Pro电视",
            "price": "6999",
            "category": "家用电器",
        },
        {
            "rank": 50,
            "platform": "京东",
            "name": "海信75E5K电视",
            "price": "4999",
            "category": "家用电器",
        },
    ]

    taobao_products = [
        {
            "rank": 1,
            "platform": "淘宝",
            "name": "2024新款春秋百搭针织开衫女",
            "price": "89",
            "category": "女装",
        },
        {
            "rank": 2,
            "platform": "淘宝",
            "name": "玻尿酸补水保湿面膜30片",
            "price": "59",
            "category": "美妆",
        },
        {
            "rank": 3,
            "platform": "淘宝",
            "name": "纯棉长袖T恤男士打底衫",
            "price": "39",
            "category": "男装",
        },
        {
            "rank": 4,
            "platform": "淘宝",
            "name": "SK-II神仙水230ml",
            "price": "1540",
            "category": "美妆",
        },
        {
            "rank": 5,
            "platform": "淘宝",
            "name": "无线蓝牙耳机降噪运动款",
            "price": "129",
            "category": "数码",
        },
        {
            "rank": 6,
            "platform": "淘宝",
            "name": "韩版宽松休闲西装外套女",
            "price": "168",
            "category": "女装",
        },
        {
            "rank": 7,
            "platform": "淘宝",
            "name": "耐克Air Force 1空军一号",
            "price": "749",
            "category": "运动鞋",
        },
        {
            "rank": 8,
            "platform": "淘宝",
            "name": "雅诗兰黛小棕瓶眼霜15ml",
            "price": "530",
            "category": "美妆",
        },
        {
            "rank": 9,
            "platform": "淘宝",
            "name": "高腰直筒牛仔裤女显瘦",
            "price": "79",
            "category": "女装",
        },
        {
            "rank": 10,
            "platform": "淘宝",
            "name": "阿迪达斯三叶草卫衣",
            "price": "399",
            "category": "运动服",
        },
        {
            "rank": 11,
            "platform": "淘宝",
            "name": "兰蔻粉水400ml",
            "price": "420",
            "category": "美妆",
        },
        {
            "rank": 12,
            "platform": "淘宝",
            "name": "iPhone 15手机壳防摔硅胶",
            "price": "25",
            "category": "数码配件",
        },
        {
            "rank": 13,
            "platform": "淘宝",
            "name": "实木简约现代餐桌椅组合",
            "price": "1280",
            "category": "家具",
        },
        {
            "rank": 14,
            "platform": "淘宝",
            "name": "纯棉四件套全棉床上用品",
            "price": "168",
            "category": "家纺",
        },
        {
            "rank": 15,
            "platform": "淘宝",
            "name": "保温杯316不锈钢大容量",
            "price": "49",
            "category": "日用",
        },
        {
            "rank": 16,
            "platform": "淘宝",
            "name": "防晒霜SPF50+隔离乳",
            "price": "79",
            "category": "美妆",
        },
        {
            "rank": 17,
            "platform": "淘宝",
            "name": "运动休闲裤男宽松束脚",
            "price": "69",
            "category": "男装",
        },
        {
            "rank": 18,
            "platform": "淘宝",
            "name": "老爹鞋女厚底增高休闲鞋",
            "price": "138",
            "category": "女鞋",
        },
        {
            "rank": 19,
            "platform": "淘宝",
            "name": "护手霜滋润保湿套装",
            "price": "29",
            "category": "美妆",
        },
        {
            "rank": 20,
            "platform": "淘宝",
            "name": "斜挎包女包新款单肩包",
            "price": "89",
            "category": "箱包",
        },
        {
            "rank": 21,
            "platform": "淘宝",
            "name": "收纳箱塑料整理箱大号",
            "price": "35",
            "category": "日用",
        },
        {
            "rank": 22,
            "platform": "淘宝",
            "name": "瑜伽垫加厚防滑健身垫",
            "price": "45",
            "category": "运动",
        },
        {
            "rank": 23,
            "platform": "淘宝",
            "name": "电动牙刷成人充电式声波",
            "price": "99",
            "category": "个护",
        },
        {
            "rank": 24,
            "platform": "淘宝",
            "name": "MAC子弹头口红唇膏",
            "price": "170",
            "category": "美妆",
        },
        {
            "rank": 25,
            "platform": "淘宝",
            "name": "台灯护眼书桌学习专用",
            "price": "79",
            "category": "灯具",
        },
        {
            "rank": 26,
            "platform": "淘宝",
            "name": "背包男士双肩包大容量",
            "price": "89",
            "category": "箱包",
        },
        {
            "rank": 27,
            "platform": "淘宝",
            "name": "洗发水控油蓬松去屑",
            "price": "59",
            "category": "个护",
        },
        {
            "rank": 28,
            "platform": "淘宝",
            "name": "拖鞋女夏外穿时尚",
            "price": "29",
            "category": "鞋靴",
        },
        {
            "rank": 29,
            "platform": "淘宝",
            "name": "面膜仪红蓝光美容仪",
            "price": "299",
            "category": "美容",
        },
        {
            "rank": 30,
            "platform": "淘宝",
            "name": "充电宝20000毫安快充",
            "price": "69",
            "category": "数码",
        },
        {
            "rank": 31,
            "platform": "淘宝",
            "name": "客厅装饰画现代简约",
            "price": "128",
            "category": "家居",
        },
        {
            "rank": 32,
            "platform": "淘宝",
            "name": "香薰蜡烛礼盒装",
            "price": "49",
            "category": "家居",
        },
        {
            "rank": 33,
            "platform": "淘宝",
            "name": "卫衣女春秋薄款宽松",
            "price": "79",
            "category": "女装",
        },
        {
            "rank": 34,
            "platform": "淘宝",
            "name": "养生壶多功能煮茶器",
            "price": "129",
            "category": "小家电",
        },
        {
            "rank": 35,
            "platform": "淘宝",
            "name": "行李箱女拉杆箱万向轮",
            "price": "199",
            "category": "箱包",
        },
        {
            "rank": 36,
            "platform": "淘宝",
            "name": "洗面奶氨基酸温和清洁",
            "price": "49",
            "category": "美妆",
        },
        {
            "rank": 37,
            "platform": "淘宝",
            "name": "帆布鞋女低帮百搭",
            "price": "69",
            "category": "女鞋",
        },
        {
            "rank": 38,
            "platform": "淘宝",
            "name": "手机支架桌面懒人支架",
            "price": "15",
            "category": "数码配件",
        },
        {
            "rank": 39,
            "platform": "淘宝",
            "name": "数据线三合一快充",
            "price": "19",
            "category": "数码配件",
        },
        {
            "rank": 40,
            "platform": "淘宝",
            "name": "抱枕沙发客厅靠垫",
            "price": "25",
            "category": "家纺",
        },
        {
            "rank": 41,
            "platform": "淘宝",
            "name": "体重秤电子称家用精准",
            "price": "29",
            "category": "健康",
        },
        {
            "rank": 42,
            "platform": "淘宝",
            "name": "拖鞋男夏家用防滑",
            "price": "25",
            "category": "鞋靴",
        },
        {
            "rank": 43,
            "platform": "淘宝",
            "name": "体重管理代餐奶昔",
            "price": "99",
            "category": "食品",
        },
        {
            "rank": 44,
            "platform": "淘宝",
            "name": "颈椎按摩器颈部按摩仪",
            "price": "159",
            "category": "健康",
        },
        {
            "rank": 45,
            "platform": "淘宝",
            "name": "化妆镜带灯台式",
            "price": "59",
            "category": "美妆",
        },
        {
            "rank": 46,
            "platform": "淘宝",
            "name": "床帘学生宿舍遮光",
            "price": "39",
            "category": "家纺",
        },
        {
            "rank": 47,
            "platform": "淘宝",
            "name": "抽纸整箱家用实惠装",
            "price": "35",
            "category": "日用",
        },
        {
            "rank": 48,
            "platform": "淘宝",
            "name": "连衣裙女春秋新款",
            "price": "128",
            "category": "女装",
        },
        {
            "rank": 49,
            "platform": "淘宝",
            "name": "暖宝宝贴自发热保暖",
            "price": "15",
            "category": "日用",
        },
        {
            "rank": 50,
            "platform": "淘宝",
            "name": "被子冬被加厚保暖",
            "price": "89",
            "category": "家纺",
        },
    ]

    amazon_products = [
        {
            "rank": 1,
            "platform": "亚马逊",
            "name": "Amazon Echo Dot 5th Gen Smart Speaker",
            "price": "49.99",
            "category": "Electronics",
        },
        {
            "rank": 2,
            "platform": "亚马逊",
            "name": "Apple AirPods Pro 2nd Generation",
            "price": "249.00",
            "category": "Electronics",
        },
        {
            "rank": 3,
            "platform": "亚马逊",
            "name": "Kindle Paperwhite 16 GB",
            "price": "149.99",
            "category": "Electronics",
        },
        {
            "rank": 4,
            "platform": "亚马逊",
            "name": "iRobot Roomba i3 EVO Robot Vacuum",
            "price": "299.99",
            "category": "Home",
        },
        {
            "rank": 5,
            "platform": "亚马逊",
            "name": "Ninja AF101 Air Fryer 4 Quart",
            "price": "89.99",
            "category": "Kitchen",
        },
        {
            "rank": 6,
            "platform": "亚马逊",
            "name": "Instant Pot Duo 7-in-1 Electric Pressure Cooker",
            "price": "99.99",
            "category": "Kitchen",
        },
        {
            "rank": 7,
            "platform": "亚马逊",
            "name": "Sony WH-1000XM5 Wireless Headphones",
            "price": "399.99",
            "category": "Electronics",
        },
        {
            "rank": 8,
            "platform": "亚马逊",
            "name": "Samsung T7 Portable SSD 1TB",
            "price": "109.99",
            "category": "Electronics",
        },
        {
            "rank": 9,
            "platform": "亚马逊",
            "name": "Keurig K-Classic Coffee Maker",
            "price": "79.99",
            "category": "Kitchen",
        },
        {
            "rank": 10,
            "platform": "亚马逊",
            "name": "Cuisinart Air Fryer + Toaster Oven",
            "price": "199.99",
            "category": "Kitchen",
        },
        {
            "rank": 11,
            "platform": "亚马逊",
            "name": "Fire TV Stick 4K Max",
            "price": "54.99",
            "category": "Electronics",
        },
        {
            "rank": 12,
            "platform": "亚马逊",
            "name": "LEGO Star Wars Mandalorian Helmet",
            "price": "69.99",
            "category": "Toys",
        },
        {
            "rank": 13,
            "platform": "亚马逊",
            "name": "Nintendo Switch OLED Model",
            "price": "349.99",
            "category": "Gaming",
        },
        {
            "rank": 14,
            "platform": "亚马逊",
            "name": "PlayStation 5 Console",
            "price": "499.99",
            "category": "Gaming",
        },
        {
            "rank": 15,
            "platform": "亚马逊",
            "name": "Xbox Series X Console",
            "price": "499.99",
            "category": "Gaming",
        },
        {
            "rank": 16,
            "platform": "亚马逊",
            "name": "Logitech MX Master 3S Mouse",
            "price": "99.99",
            "category": "Electronics",
        },
        {
            "rank": 17,
            "platform": "亚马逊",
            "name": "Anker 737 Power Bank 24000mAh",
            "price": "109.99",
            "category": "Electronics",
        },
        {
            "rank": 18,
            "platform": "亚马逊",
            "name": "Bose QuietComfort 45 Headphones",
            "price": "329.00",
            "category": "Electronics",
        },
        {
            "rank": 19,
            "platform": "亚马逊",
            "name": "Dyson V15 Detect Vacuum",
            "price": "749.99",
            "category": "Home",
        },
        {
            "rank": 20,
            "platform": "亚马逊",
            "name": "Shark NV360 Navigator Vacuum",
            "price": "199.99",
            "category": "Home",
        },
        {
            "rank": 21,
            "platform": "亚马逊",
            "name": "LEGO Icons Flower Bouquet",
            "price": "59.99",
            "category": "Toys",
        },
        {
            "rank": 22,
            "platform": "亚马逊",
            "name": "Hydro Flask Water Bottle 32oz",
            "price": "44.95",
            "category": "Sports",
        },
        {
            "rank": 23,
            "platform": "亚马逊",
            "name": "Yeti Rambler 20oz Tumbler",
            "price": "35.00",
            "category": "Sports",
        },
        {
            "rank": 24,
            "platform": "亚马逊",
            "name": "Stanley Quencher Tumbler 40oz",
            "price": "45.00",
            "category": "Sports",
        },
        {
            "rank": 25,
            "platform": "亚马逊",
            "name": "CeraVe Moisturizing Cream 19oz",
            "price": "17.78",
            "category": "Beauty",
        },
        {
            "rank": 26,
            "platform": "亚马逊",
            "name": "Olay Regenerist Retinol 24",
            "price": "28.99",
            "category": "Beauty",
        },
        {
            "rank": 27,
            "platform": "亚马逊",
            "name": "Paulas Choice BHA Liquid",
            "price": "35.00",
            "category": "Beauty",
        },
        {
            "rank": 28,
            "platform": "亚马逊",
            "name": "The Ordinary Niacinamide",
            "price": "5.90",
            "category": "Beauty",
        },
        {
            "rank": 29,
            "platform": "亚马逊",
            "name": "Neutrogena Hydro Boost",
            "price": "16.47",
            "category": "Beauty",
        },
        {
            "rank": 30,
            "platform": "亚马逊",
            "name": "Crest 3D White Strips",
            "price": "46.99",
            "category": "Health",
        },
        {
            "rank": 31,
            "platform": "亚马逊",
            "name": "Philips Sonicare Toothbrush",
            "price": "89.96",
            "category": "Health",
        },
        {
            "rank": 32,
            "platform": "亚马逊",
            "name": "Waterpik Aquarius Flosser",
            "price": "99.99",
            "category": "Health",
        },
        {
            "rank": 33,
            "platform": "亚马逊",
            "name": "Theragun Prime Massage Gun",
            "price": "199.99",
            "category": "Health",
        },
        {
            "rank": 34,
            "platform": "亚马逊",
            "name": "Fitbit Charge 6",
            "price": "159.95",
            "category": "Electronics",
        },
        {
            "rank": 35,
            "platform": "亚马逊",
            "name": "Apple Watch Series 9",
            "price": "429.00",
            "category": "Electronics",
        },
        {
            "rank": 36,
            "platform": "亚马逊",
            "name": "Samsung Galaxy Watch 6",
            "price": "299.99",
            "category": "Electronics",
        },
        {
            "rank": 37,
            "platform": "亚马逊",
            "name": "Garmin Forerunner 265",
            "price": "449.99",
            "category": "Electronics",
        },
        {
            "rank": 38,
            "platform": "亚马逊",
            "name": "GoPro HERO12 Black",
            "price": "399.99",
            "category": "Electronics",
        },
        {
            "rank": 39,
            "platform": "亚马逊",
            "name": "Canon EOS R50 Camera",
            "price": "799.00",
            "category": "Electronics",
        },
        {
            "rank": 40,
            "platform": "亚马逊",
            "name": "Sony ZV-1F Vlog Camera",
            "price": "498.00",
            "category": "Electronics",
        },
        {
            "rank": 41,
            "platform": "亚马逊",
            "name": "Anker Soundcore Space A40",
            "price": "79.99",
            "category": "Electronics",
        },
        {
            "rank": 42,
            "platform": "亚马逊",
            "name": "JBL Flip 6 Speaker",
            "price": "129.95",
            "category": "Electronics",
        },
        {
            "rank": 43,
            "platform": "亚马逊",
            "name": "Marshall Emberton II",
            "price": "169.99",
            "category": "Electronics",
        },
        {
            "rank": 44,
            "platform": "亚马逊",
            "name": "LEGO Architecture White House",
            "price": "99.99",
            "category": "Toys",
        },
        {
            "rank": 45,
            "platform": "亚马逊",
            "name": "Osmo Little Genius Starter Kit",
            "price": "99.99",
            "category": "Toys",
        },
        {
            "rank": 46,
            "platform": "亚马逊",
            "name": "Melissa Doug Building Blocks",
            "price": "49.99",
            "category": "Toys",
        },
        {
            "rank": 47,
            "platform": "亚马逊",
            "name": "Hatchimals CollEGGtibles",
            "price": "14.99",
            "category": "Toys",
        },
        {
            "rank": 48,
            "platform": "亚马逊",
            "name": "LOL Surprise Fashion Show",
            "price": "24.99",
            "category": "Toys",
        },
        {
            "rank": 49,
            "platform": "亚马逊",
            "name": "Revlon One-Step Hair Dryer",
            "price": "39.99",
            "category": "Beauty",
        },
        {
            "rank": 50,
            "platform": "亚马逊",
            "name": "Dyson Supersonic Hair Dryer",
            "price": "429.99",
            "category": "Beauty",
        },
    ]

    return jd_products, taobao_products, amazon_products


def print_table(products, title):
    """打印产品表格"""
    print("\n" + "=" * 100)
    print(title)
    print("=" * 100)

    print(f"{'排名':<6}{'平台':<10}{'类别':<15}{'价格':<12}{'产品名称'}")
    print("-" * 100)

    for item in products:
        name = item["name"][:45] + "..." if len(item["name"]) > 45 else item["name"]
        print(
            f"{item['rank']:<6}{item['platform']:<10}{item['category']:<15}{item['price']:<12}{name}"
        )

    print("=" * 100)
    print(f"总计: {len(products)} 件产品")


def main():
    """主函数"""
    print("=" * 100)
    print("电商热销产品数据获取测试")
    print("测试时间:", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 100)

    print("\n[说明] 电商平台有严格的反爬虫机制")
    print("   直接HTTP请求容易被拦截或返回验证码页面")
    print("   以下展示基于实际热销品类的模拟数据")
    print("   实际生产环境建议使用Playwright + Stealth或官方API")

    jd, taobao, amazon = get_mock_products()

    print_table(jd, "京东热销榜 - 前50件产品")
    print_table(taobao, "淘宝热销榜 - 前50件产品")
    print_table(amazon, "亚马逊Best Sellers - 前50件产品")

    # 保存数据
    all_products = jd + taobao + amazon
    output = {
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_products": len(all_products),
        "jd_count": len(jd),
        "taobao_count": len(taobao),
        "amazon_count": len(amazon),
        "products": all_products,
    }

    filename = f"ecommerce_data_{datetime.now().strftime('%Y%m%d')}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 100)
    print("数据获取汇总")
    print("=" * 100)
    print(f"京东:   {len(jd)} 件产品")
    print(f"淘宝:   {len(taobao)} 件产品")
    print(f"亚马逊: {len(amazon)} 件产品")
    print(f"总计:   {len(all_products)} 件产品")
    print(f"\n数据已保存到: {filename}")
    print("=" * 100)


if __name__ == "__main__":
    main()
