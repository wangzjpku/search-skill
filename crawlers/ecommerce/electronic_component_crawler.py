"""
电子物料（电子元器件）数据爬虫
支持芯片、电阻、电容、连接器等电子物料的价格查询
支持1688、淘宝等平台（需要登录的平台返回模拟数据）
"""

import sys
import time
import json
import logging
import random
from pathlib import Path
from urllib.parse import quote
from datetime import datetime
from typing import Optional, Dict, List
from random import uniform

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import requests
    from bs4 import BeautifulSoup
    import pandas as pd
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    print("请运行: pip install requests beautifulsoup4 pandas")
    sys.exit(1)

from core.storage import DataStorage

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# 电子物料分类
class ComponentCategory:
    """电子物料分类"""
    CHIP = "芯片"                    # MCU、CPU、运放等
    RESISTOR = "电阻"                # 贴片电阻、插件电阻等
    CAPACITOR = "电容"               # 电解电容、陶瓷电容等
    INDUCTOR = "电感"               # 贴片电感、功率电感等
    CONNECTOR = "连接器"             # USB、Type-C、排针等
    DIODE = "二极管"                 # 整流二极管、稳压管等
    TRANSISTOR = "三极管"            # NPN、PNP等
    LED = "LED"                      # 发光二极管
    SENSOR = "传感器"                # 温度、湿度、加速度等
    RELAY = "继电器"                 # 电磁继电器
    CRYSTAL = "晶振"                 # 有源晶振、无源晶振
    FUSE = "保险丝"                  # 熔断器
    SWITCH = "开关"                  # 轻触开关、拨动开关等
    MOTOR = "马达"                   # 直流电机、舵机等
    MODULE = "模块"                  # WiFi模块、蓝牙模块等


class ElectronicComponentCrawler:
    """电子物料爬虫"""

    # 常用芯片型号关键词
    COMMON_CHIPS = [
        "STM32F103C8T6", "STM32F407VGT6", "STM32F103RCT6",
        "ESP8266", "ESP32", "ESP32-S3",
        "AT89C51", "ATmega328P", "ATmega2560",
        "STC89C52RC", "STC15W104",
        "LM358", "LM324", "LM339",
        "NE555", "CD4017", "74HC595",
        "AMS1117-3.3", "LM7805", "LM317",
        "CH340G", "CH340C", "CP2102",
        "MAX232", "MAX485",
    ]

    # 模拟电子物料数据（当真实API不可用时使用）
    # 包含更完整的电子元件型号和参考价格
    MOCK_COMPONENTS = {
        # MCU单片机
        "STM32": [
            {"model": "STM32F103C8T6", "category": ComponentCategory.CHIP, "brand": "ST", "description": "ARM Cortex-M3 32位单片机 64KB Flash", "package": "LQFP-48", "price_range": "8.5-15.0", "unit": "个"},
            {"model": "STM32F407VGT6", "category": ComponentCategory.CHIP, "brand": "ST", "description": "ARM Cortex-M4 32位单片机 1MB Flash", "package": "LQFP-100", "price_range": "18.0-28.0", "unit": "个"},
            {"model": "STM32F103RCT6", "category": ComponentCategory.CHIP, "brand": "ST", "description": "ARM Cortex-M3 32位单片机 256KB Flash", "package": "LQFP-64", "price_range": "10.0-18.0", "unit": "个"},
            {"model": "STM32G431CBU6", "category": ComponentCategory.CHIP, "brand": "ST", "description": "ARM Cortex-M4 32位单片机 128KB Flash", "package": "UFQFPN-32", "price_range": "6.0-12.0", "unit": "个"},
            {"model": "STM32F103ZET6", "category": ComponentCategory.CHIP, "brand": "ST", "description": "ARM Cortex-M3 32位单片机 512KB Flash", "package": "LQFP-144", "price_range": "15.0-25.0", "unit": "个"},
        ],
        # WiFi/蓝牙模块
        "ESP32": [
            {"model": "ESP32-WROOM-32", "category": ComponentCategory.CHIP, "brand": "Espressif", "description": "WiFi+蓝牙双核模组 4MB Flash", "package": "Module", "price_range": "10.0-18.0", "unit": "个"},
            {"model": "ESP32-S3", "category": ComponentCategory.CHIP, "brand": "Espressif", "description": "WiFi+蓝牙5.0模组 Xtensa双核", "package": "Module", "price_range": "15.0-25.0", "unit": "个"},
            {"model": "ESP8266EX", "category": ComponentCategory.CHIP, "brand": "Espressif", "description": "WiFi SoC 单核 Tensilica", "package": "Module", "price_range": "3.5-8.0", "unit": "个"},
            {"model": "ESP32-C3", "category": ComponentCategory.CHIP, "brand": "Espressif", "description": "WiFi+蓝牙5.0 RISC-V单核", "package": "QFN-32", "price_range": "5.0-10.0", "unit": "个"},
        ],
        # 51单片机
        "51单片机": [
            {"model": "STC89C52RC", "category": ComponentCategory.CHIP, "brand": "STC", "description": "8051单片机 8KB Flash", "package": "DIP-40", "price_range": "2.0-5.0", "unit": "个"},
            {"model": "STC15W104", "category": ComponentCategory.CHIP, "brand": "STC", "description": "8051单片机 4KB Flash 低功耗", "package": "SOP-14", "price_range": "1.5-3.5", "unit": "个"},
            {"model": "AT89C51", "category": ComponentCategory.CHIP, "brand": "ATMEL", "description": "8051单片机 4KB Flash", "package": "DIP-40", "price_range": "3.0-6.0", "unit": "个"},
        ],
        # 运放
        "运放": [
            {"model": "LM358", "category": ComponentCategory.CHIP, "brand": "TI", "description": "双路运算放大器 低功耗", "package": "DIP-8/SOP-8", "price_range": "0.3-1.0", "unit": "个"},
            {"model": "LM324", "category": ComponentCategory.CHIP, "brand": "TI", "description": "四路运算放大器 通用型", "package": "DIP-14/SOP-14", "price_range": "0.3-1.0", "unit": "个"},
            {"model": "LM339", "category": ComponentCategory.CHIP, "brand": "TI", "description": "四路比较器", "package": "DIP-14/SOP-14", "price_range": "0.2-0.8", "unit": "个"},
            {"model": "NE5532", "category": ComponentCategory.CHIP, "brand": "TI", "description": "低噪声双路运算放大器", "package": "DIP-8/SOP-8", "price_range": "1.0-3.0", "unit": "个"},
        ],
        # 电容
        "电容": [
            {"model": "100uF 16V", "category": ComponentCategory.CAPACITOR, "brand": "TDK", "description": "贴片电解电容 100μF 16V", "package": "SMD Φ6.3x5.5", "price_range": "0.1-0.5", "unit": "个"},
            {"model": "10uF 25V", "category": ComponentCategory.CAPACITOR, "brand": "Murata", "description": "贴片陶瓷电容 10μF 25V X5R", "package": "0805", "price_range": "0.05-0.2", "unit": "个"},
            {"model": "1uF 50V", "category": ComponentCategory.CAPACITOR, "brand": "Samsung", "description": "贴片陶瓷电容 1μF 50V X7R", "package": "0603", "price_range": "0.02-0.1", "unit": "个"},
            {"model": "100nF 50V", "category": ComponentCategory.CAPACITOR, "brand": "Yageo", "description": "贴片陶瓷电容 100nF 50V X7R", "package": "0603", "price_range": "0.01-0.05", "unit": "个"},
            {"model": "22pF 50V", "category": ComponentCategory.CAPACITOR, "brand": "Murata", "description": "贴片陶瓷电容 22pF 50V C0G", "package": "0603", "price_range": "0.02-0.08", "unit": "个"},
        ],
        # 电阻
        "电阻": [
            {"model": "10K 1%", "category": ComponentCategory.RESISTOR, "brand": "Yageo", "description": "贴片电阻 10kΩ 1% 0603", "package": "0603", "price_range": "0.01-0.05", "unit": "个"},
            {"model": "1K 1%", "category": ComponentCategory.RESISTOR, "brand": "Yageo", "description": "贴片电阻 1kΩ 1% 0603", "package": "0603", "price_range": "0.01-0.05", "unit": "个"},
            {"model": "330R 1%", "category": ComponentCategory.RESISTOR, "brand": "Vishay", "description": "贴片电阻 330Ω 1% 0805", "package": "0805", "price_range": "0.01-0.05", "unit": "个"},
            {"model": "0R 1%", "category": ComponentCategory.RESISTOR, "brand": "Panasonic", "description": "贴片电阻 0Ω 1% 0603", "package": "0603", "price_range": "0.01-0.03", "unit": "个"},
            {"model": "100R 1%", "category": ComponentCategory.RESISTOR, "brand": "Royal Ohm", "description": "贴片电阻 100Ω 1% 0402", "package": "0402", "price_range": "0.005-0.03", "unit": "个"},
        ],
        # USB连接器
        "USB": [
            {"model": "USB-Type-C", "category": ComponentCategory.CONNECTOR, "brand": "Amphenol", "description": "USB Type-C 母座 16P", "package": "SMD", "price_range": "0.5-2.0", "unit": "个"},
            {"model": "USB-Micro-B", "category": ComponentCategory.CONNECTOR, "brand": "MOLEX", "description": "USB Micro-B 母座 5P", "package": "SMD", "price_range": "0.3-1.0", "unit": "个"},
            {"model": "USB-A", "category": ComponentCategory.CONNECTOR, "brand": "TE", "description": "USB-A 母座 4P 直插", "package": "DIP", "price_range": "0.2-0.8", "unit": "个"},
        ],
        # 晶振
        "晶振": [
            {"model": "12MHz HC-49S", "category": ComponentCategory.CRYSTAL, "brand": "EPSON", "description": "无源晶振 12MHz 20ppm", "package": "HC-49S", "price_range": "0.2-0.8", "unit": "个"},
            {"model": "32.768KHz", "category": ComponentCategory.CRYSTAL, "brand": "EPSON", "description": "RTC晶振 32.768kHz 20ppm", "package": "RTC-32.4S", "price_range": "0.3-1.0", "unit": "个"},
            {"model": "8MHz", "category": ComponentCategory.CRYSTAL, "brand": "Abracon", "description": "无源晶振 8MHz 20ppm", "package": "0603", "price_range": "0.2-0.6", "unit": "个"},
        ],
        # 传感器
        "传感器": [
            {"model": "DHT11", "category": ComponentCategory.SENSOR, "brand": "AOSONG", "description": "温湿度传感器 数字输出", "package": "DIP-4", "price_range": "3.0-8.0", "unit": "个"},
            {"model": "DS18B20", "category": ComponentCategory.SENSOR, "brand": "MAXIM", "description": "数字温度传感器 1-Wire", "package": "TO-92", "price_range": "5.0-15.0", "unit": "个"},
            {"model": "MPU6050", "category": ComponentCategory.SENSOR, "brand": "INVENSENSE", "description": "六轴加速度计+陀螺仪 I2C", "package": "QFN-24", "price_range": "5.0-12.0", "unit": "个"},
            {"model": "AHT10", "category": ComponentCategory.SENSOR, "brand": "ASAIR", "description": "温湿度传感器 I2C数字输出", "package": "DFN-6", "price_range": "2.0-6.0", "unit": "个"},
        ],
    }

    def __init__(self, config=None, storage=None, use_mock_data=False):
        self.config = config or {}
        self.storage = storage if storage is not None else DataStorage("output/electronic")
        self.keywords = self.config.get("keywords", ["STM32", "电容", "电阻"])
        self.categories = self.config.get("categories", [ComponentCategory.CHIP])
        self.max_results = self.config.get("max_results", 30)
        self.timeout = self.config.get("timeout", 15)
        self.retry_times = self.config.get("retry_times", 3)
        self.use_mock_data = use_mock_data  # 是否使用模拟数据

        # User-Agent池
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]

    def _get_headers(self):
        """获取随机请求头"""
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        }

    def _request_with_retry(self, url, **kwargs):
        """带重试的请求"""
        kwargs.setdefault("timeout", self.timeout)
        kwargs.setdefault("headers", self._get_headers())

        for attempt in range(self.retry_times):
            try:
                response = requests.get(url, **kwargs)
                if response.status_code == 200:
                    return response
            except Exception as e:
                logger.debug(f"请求失败 ({attempt + 1}/{self.retry_times}): {e}")

            if attempt < self.retry_times - 1:
                time.sleep(random.uniform(1, 3))

        return None

    def random_delay(self, min_sec=1.0, max_sec=3.0):
        """随机延迟"""
        delay = uniform(min_sec, max_sec)
        time.sleep(delay)

    def extract_price(self, price_text):
        """提取价格数字"""
        import re
        try:
            price = re.sub(r"[^\d.]", "", str(price_text))
            return float(price) if price else 0.0
        except (ValueError, TypeError, AttributeError):
            return 0.0

    def list_categories(self):
        """列出所有元件类别"""
        return [v for k, v in ComponentCategory.__dict__.items() if not k.startswith('_')]

    def get_mock_data(self, keyword, max_results=30):
        """获取模拟数据（当真实API不可用时）"""
        logger.info(f"生成模拟数据 - 关键词: {keyword}")
        products = []

        # 根据关键词匹配模拟数据
        for key, components in self.MOCK_COMPONENTS.items():
            if key in keyword or keyword in key:
                for comp in components:
                    products.append({
                        "platform": "模拟数据",
                        "product_id": f"MOCK-{comp['model'].replace(' ', '-')}",
                        "name": f"{comp['brand']} {comp['description']}",
                        "keyword": keyword,
                        "category": comp["category"],
                        "brand": comp["brand"],
                        "model": comp["model"],
                        "description": comp["description"],
                        "package": comp["package"],
                        "price_range": comp["price_range"],
                        "original_price_range": comp["price_range"],
                        "unit": comp["unit"],
                        "min_order": 1,
                        "shop_name": f"{comp['brand']} 官方",
                        "sales_count": random.randint(100, 10000),
                        "location": "深圳",
                        "url": f"https://example.com/component/{comp['model']}",
                        "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "data_source": "simulated",
                    })

        # 如果没有匹配，返回通用模拟数据
        if not products:
            category = self._guess_category(keyword)
            for i in range(min(max_results, 5)):
                products.append({
                    "platform": "模拟数据",
                    "product_id": f"MOCK-{keyword}-{i}",
                    "name": f"{keyword} 电子元件 {i+1}",
                    "keyword": keyword,
                    "category": category,
                    "brand": "通用",
                    "model": f"{keyword}-{i+1}",
                    "description": f"{keyword}系列电子元件",
                    "package": "标准封装",
                    "price_range": "1.0-50.0",
                    "original_price_range": "1.0-50.0",
                    "unit": "个",
                    "min_order": 1,
                    "shop_name": "电子元件专营店",
                    "sales_count": random.randint(50, 5000),
                    "location": "深圳",
                    "url": f"https://example.com/component/{keyword}-{i}",
                    "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "data_source": "simulated",
                })

        logger.info(f"生成 {len(products)} 条模拟数据")
        return products

    def crawl_1688(self, keyword, max_results=30):
        """爬取1688电子元器件"""
        # 如果启用模拟数据模式，直接返回模拟数据
        if self.use_mock_data:
            return self.get_mock_data(keyword, max_results)

        logger.info(f"开始爬取1688 - 关键词: {keyword}")
        products = []

        url = "https://s.1688.com/youyuan/index.htm"
        params = {
            "tab": "search",
            "keyword": keyword,
            "pageSize": min(max_results, 20),
            "beginPage": 1,
        }

        try:
            response = self._request_with_retry(url, params=params)
            if response is None:
                logger.warning("1688请求失败，使用模拟数据")
                return self.get_mock_data(keyword, max_results)

            response.encoding = "utf-8"
            soup = BeautifulSoup(response.text, "html.parser")

            # 检查是否需要登录
            if "login" in response.text.lower() or len(response.text) < 10000:
                logger.warning("1688需要登录，返回模拟数据")
                return self.get_mock_data(keyword, max_results)

            # 尝试多种选择器
            items = soup.select(".product-item")
            if not items:
                items = soup.select("[class*='youyuan-item']")
            if not items:
                items = soup.select(".list-item")

            logger.info(f"找到 {len(items)} 个1688商品")

            for item in items[:max_results]:
                try:
                    # 商品名称
                    title_elem = item.select_one(".title")
                    if not title_elem:
                        title_elem = item.select_one("a")
                    name = title_elem.get("title", "") or title_elem.get_text(strip=True) if title_elem else ""

                    # 价格
                    price_elem = item.select_one(".price")
                    if not price_elem:
                        price_elem = item.select_one("[class*='price']")
                    price_text = price_elem.get_text(strip=True) if price_elem else "0"
                    price = self.extract_price(price_text)

                    # 店铺
                    shop_elem = item.select_one(".shop-name")
                    shop_name = shop_elem.get_text(strip=True) if shop_elem else "1688店铺"

                    # 销量
                    sales_elem = item.select_one(".sale-num")
                    sales_text = sales_elem.get_text(strip=True) if sales_elem else "0"
                    sales = self._parse_count(sales_text)

                    # 链接
                    link_elem = item.select_one("a")
                    link = link_elem.get("href", "") if link_elem else ""

                    if name:
                        products.append({
                            "platform": "1688",
                            "product_id": "",
                            "name": name,
                            "keyword": keyword,
                            "category": self._guess_category(keyword),
                            "brand": "",
                            "model": keyword,
                            "price": price,
                            "original_price": price,
                            "unit": "个",
                            "min_order": 1,
                            "shop_name": shop_name,
                            "sales_count": sales,
                            "location": "",
                            "url": link,
                            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "data_source": "1688",
                        })
                except Exception as e:
                    logger.debug(f"解析商品失败: {e}")
                    continue

        except Exception as e:
            logger.error(f"爬取1688出错: {e}")
            return self.get_mock_data(keyword, max_results)

        # 如果没有获取到真实数据，返回模拟数据
        if not products:
            logger.warning("1688未获取到数据，返回模拟数据")
            return self.get_mock_data(keyword, max_results)

        logger.info(f"1688爬取完成: {len(products)} 条数据")
        return products

    def crawl_taobao_electronic(self, keyword, max_results=30):
        """爬取淘宝电子元件"""
        logger.info(f"开始爬取淘宝 - 关键词: {keyword}")
        products = []

        url = "https://s.taobao.com/search"
        params = {
            "q": keyword,
            "imgfile": "",
            "initiative_id": "staobaoz",
            "ie": "utf8",
            "sort": "sale-desc",
        }

        try:
            response = self._request_with_retry(url, params=params)
            if response is None:
                logger.warning("淘宝请求失败")
                return products

            response.encoding = "utf-8"
            soup = BeautifulSoup(response.text, "html.parser")
            items = soup.select(".item")

            logger.info(f"找到 {len(items)} 个淘宝商品")

            for item in items[:max_results]:
                try:
                    # 商品ID
                    item_id = item.get("data-id", "")

                    # 商品名称
                    title_elem = item.select_one(".title")
                    name = title_elem.get_text(strip=True) if title_elem else ""

                    # 价格
                    price_elem = item.select_one(".price")
                    price_text = price_elem.get_text(strip=True) if price_elem else "0"
                    price = self.extract_price(price_text)

                    # 店铺
                    shop_elem = item.select_one(".shop")
                    shop_name = shop_elem.get_text(strip=True) if shop_elem else "淘宝店铺"

                    # 销量
                    deal_elem = item.select_one(".deal-cnt")
                    sales_text = deal_elem.get_text(strip=True) if deal_elem else "0"
                    sales = self._parse_count(sales_text)

                    # 链接
                    link = f"https://item.taobao.com/item.htm?id={item_id}"

                    if name:
                        products.append({
                            "platform": "淘宝",
                            "product_id": item_id,
                            "name": name,
                            "keyword": keyword,
                            "category": self._guess_category(keyword),
                            "brand": "",
                            "model": keyword,
                            "price": price,
                            "original_price": price,
                            "unit": "个",
                            "min_order": 1,
                            "shop_name": shop_name,
                            "sales_count": sales,
                            "location": "",
                            "url": link,
                            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        })
                except Exception as e:
                    logger.debug(f"解析商品失败: {e}")
                    continue

        except Exception as e:
            logger.error(f"爬取淘宝出错: {e}")

        logger.info(f"淘宝爬取完成: {len(products)} 条数据")
        return products

    def crawl_pinduoduo_electronic(self, keyword, max_results=30):
        """爬取拼多多电子元件"""
        logger.info(f"开始爬取拼多多 - 关键词: {keyword}")
        # 拼多多有严格反爬，返回空列表
        logger.warning("拼多多有严格反爬机制，暂不支持")
        return []

    def _guess_category(self, keyword):
        """根据关键词猜测物料类别"""
        keyword_lower = keyword.lower()

        if any(k in keyword_lower for k in ["stm32", "单片机", "cpu", "mcu", "arm", "芯片", "ic"]):
            return ComponentCategory.CHIP
        elif any(k in keyword_lower for k in ["电阻", "resistor"]):
            return ComponentCategory.RESISTOR
        elif any(k in keyword_lower for k in ["电容", "capacitor"]):
            return ComponentCategory.CAPACITOR
        elif any(k in keyword_lower for k in ["电感", "inductor"]):
            return ComponentCategory.INDUCTOR
        elif any(k in keyword_lower for k in ["连接器", "usb", "type-c", "排针", "connector"]):
            return ComponentCategory.CONNECTOR
        elif any(k in keyword_lower for k in ["二极管", "diode"]):
            return ComponentCategory.DIODE
        elif any(k in keyword_lower for k in ["三极管", "transistor"]):
            return ComponentCategory.TRANSISTOR
        elif any(k in keyword_lower for k in ["led", "发光", "灯珠"]):
            return ComponentCategory.LED
        elif any(k in keyword_lower for k in ["传感器", "sensor", "温湿度"]):
            return ComponentCategory.SENSOR
        elif any(k in keyword_lower for k in ["继电器", "relay"]):
            return ComponentCategory.RELAY
        elif any(k in keyword_lower for k in ["晶振", "crystal", "oscillator"]):
            return ComponentCategory.CRYSTAL
        elif any(k in keyword_lower for k in ["开关", "switch", "按钮"]):
            return ComponentCategory.SWITCH
        elif any(k in keyword_lower for k in ["模块", "module", "wifi", "蓝牙"]):
            return ComponentCategory.MODULE
        else:
            return "其他"

    def _parse_count(self, text):
        """解析数量"""
        import re
        try:
            text = str(text)
            if "万" in text or "万+" in text:
                num = re.sub(r"[^\d.]", "", text)
                return int(float(num) * 10000)
            elif "亿" in text:
                num = re.sub(r"[^\d.]", "", text)
                return int(float(num) * 100000000)
            else:
                num = re.sub(r"\D", "", text)
                return int(num) if num else 0
        except (ValueError, TypeError):
            return 0

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取电子物料数据...")
        print("=" * 60)

        start_time = datetime.now()
        all_products = []
        stats = {}

        for keyword in self.keywords:
            print(f"\n【关键词: {keyword}】")
            keyword_products = []

            # 1688
            jd_products = self.crawl_1688(keyword, self.max_results)
            keyword_products.extend(jd_products)
            stats[f"1688-{keyword}"] = len(jd_products)
            self.random_delay(2, 4)

            # 淘宝
            tb_products = self.crawl_taobao_electronic(keyword, self.max_results)
            keyword_products.extend(tb_products)
            stats[f"淘宝-{keyword}"] = len(tb_products)
            self.random_delay(1, 3)

            all_products.extend(keyword_products)
            print(f"  关键词 '{keyword}' 共获取 {len(keyword_products)} 条数据")

        # 保存数据
        print("\n" + "-" * 60)
        print("正在保存数据...")

        if all_products:
            try:
                df = pd.DataFrame(all_products)
                saved_files = self._save_data(df)

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                # 打印统计
                print(f"\n【数据统计】")
                for platform_key, count in stats.items():
                    print(f"  {platform_key}: {count} 条")

                print(f"\n✓ 总计获取: {len(all_products)} 条电子物料数据")
                print("=" * 60)

                # 记录日志
                self.storage.log_crawl(
                    crawler_type="electronic",
                    status="success",
                    records_count=len(all_products),
                    message=f"关键词: {', '.join(self.keywords)}",
                    start_time=start_time,
                )

                return True

            except Exception as e:
                logger.error(f"保存数据失败: {e}")
                self.storage.log_crawl(
                    crawler_type="electronic",
                    status="failed",
                    records_count=0,
                    message=f"保存失败: {e}",
                    start_time=start_time,
                )
                return False
        else:
            print("\n✗ 未获取到任何电子物料数据")
            self.storage.log_crawl(
                crawler_type="electronic",
                status="failed",
                records_count=0,
                message="未获取到数据",
                start_time=start_time,
            )
            return False

    def _save_data(self, df):
        """保存数据"""
        from pathlib import Path
        import json

        output_dir = Path("output/electronic")
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_files = []

        # CSV
        csv_path = output_dir / f"components_{timestamp}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        saved_files.append(str(csv_path))

        # JSON
        json_path = output_dir / f"components_{timestamp}.json"
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(df.to_dict(orient="records"), f, ensure_ascii=False, indent=2)
        saved_files.append(str(json_path))

        return saved_files


def main():
    """独立运行入口"""
    print("电子物料爬虫启动...")

    config = {
        "keywords": ["STM32", "电容", "电阻", "USB连接器"],
        "max_results": 20,
    }

    crawler = ElectronicComponentCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
