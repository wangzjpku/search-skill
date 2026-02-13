"""
毫米波雷达芯片产品数据库
数据来源：行业公开信息整理
"""

# 毫米波雷达芯片产品数据
RADAR_CHIPS = {
    # 加特兰微电子 (国内领军企业)
    "calterah": {
        "name": "加特兰微电子",
        "description": "全球首款车规级CMOS 77/79GHz毫米波雷达芯片厂商，累计出货超1900万颗",
        "products": [
            {
                "model": "CAL77S224-AE",
                "type": "77GHz射频前端",
                "channels": "4T4R",
                "application": "前雷达、角雷达",
                "features": "车规级CMOS工艺",
                "price_range": "¥80-120 (批量)",
                "stock": "有货"
            },
            {
                "model": "CAL77S344-AE",
                "type": "77GHz SoC",
                "channels": "4T4R",
                "application": "ADAS雷达",
                "features": "集成DSP处理器",
                "price_range": "¥100-150 (批量)",
                "stock": "有货"
            },
            {
                "model": "Alps-Pro系列",
                "type": "77GHz SoC",
                "channels": "多种配置",
                "application": "前雷达、高性能角雷达",
                "features": "行人探测距离翻倍",
                "price_range": "¥120-180 (批量)",
                "stock": "有货"
            },
            {
                "model": "Kunlun-USRR",
                "type": "60GHz SoC",
                "channels": "6T6R",
                "application": "舱内雷达、脚踢雷达",
                "features": "AiP封装集成天线",
                "price_range": "¥60-90 (批量)",
                "stock": "有货"
            },
            {
                "model": "Lancang-USRR",
                "type": "60GHz SoC",
                "channels": "6T6R",
                "application": "短距雷达",
                "features": "小型化低功耗",
                "price_range": "¥50-80 (批量)",
                "stock": "有货"
            },
            {
                "model": "Dubhe (天枢)",
                "type": "UWB SoC",
                "channels": "2T4R",
                "application": "数字车钥匙、舱内感知",
                "features": "IEEE 802.15.4ab标准、通感融合",
                "price_range": "¥40-70 (批量)",
                "stock": "新品"
            }
        ]
    },

    # 矽杰微电子 (厦门)
    "sicro": {
        "name": "矽杰微电子",
        "description": "国家级专精特新小巨人，覆盖24GHz/60GHz/77GHz全频段",
        "products": [
            {
                "model": "SJM001",
                "type": "24GHz雷达SoC",
                "channels": "单通道",
                "application": "无人机避障、智能家电",
                "features": "高集成度24GHz",
                "price_range": "¥20-35 (批量)",
                "stock": "有货"
            },
            {
                "model": "SJM60X",
                "type": "60GHz雷达芯片",
                "channels": "多种",
                "application": "人体感知、手势识别",
                "features": "室内精准感知",
                "price_range": "¥25-45 (批量)",
                "stock": "有货"
            },
            {
                "model": "SJM77X",
                "type": "77GHz雷达芯片",
                "channels": "多种",
                "application": "车载雷达",
                "features": "车规级",
                "price_range": "¥70-110 (批量)",
                "stock": "有货"
            }
        ]
    },

    # 斯凯瑞利 (北京)
    "skyrise": {
        "name": "斯凯瑞利",
        "description": "全频段毫米波雷达芯片供应商，140GHz/92GHz/77GHz/60GHz/24GHz",
        "products": [
            {
                "model": "SKY17220",
                "type": "77GHz 8T8R",
                "channels": "8T8R",
                "application": "4D成像雷达",
                "features": "ISO 26262 ASIL-B认证",
                "price_range": "¥150-220 (批量)",
                "stock": "有货"
            },
            {
                "model": "SKY17200",
                "type": "77GHz 4T4R",
                "channels": "4T4R",
                "application": "ADAS雷达",
                "features": "车规级",
                "price_range": "¥80-120 (批量)",
                "stock": "有货"
            },
            {
                "model": "SKY24100",
                "type": "24GHz芯片",
                "channels": "多种",
                "application": "工业检测",
                "features": "工业级",
                "price_range": "¥15-30 (批量)",
                "stock": "有货"
            }
        ]
    },

    # 开酷科技
    "kaicong": {
        "name": "开酷科技",
        "description": "毫米波智慧感知芯片",
        "products": [
            {
                "model": "K60213",
                "type": "60GHz雷达SoC",
                "channels": "1T3R",
                "application": "人体存在感知、手势识别",
                "features": "内置AI加速器、5米手势识别",
                "price_range": "¥35-55 (批量)",
                "stock": "新品"
            }
        ]
    },

    # 基琳微
    "kilin": {
        "name": "基琳微",
        "description": "4D毫米波雷达信号处理器芯片",
        "products": [
            {
                "model": "KLM6101",
                "type": "4D雷达信号处理",
                "channels": "16T16R",
                "application": "4D成像雷达",
                "features": "16K点云/帧",
                "price_range": "¥200-300 (批量)",
                "stock": "样品"
            },
            {
                "model": "KLM8101",
                "type": "4D雷达信号处理",
                "channels": "32T32R",
                "application": "高性能4D雷达",
                "features": "32K点云/帧",
                "price_range": "¥300-450 (批量)",
                "stock": "样品"
            }
        ]
    },

    # 消费级/模块 (24GHz最便宜)
    "consumer": {
        "name": "消费级24GHz雷达模块 (成品)",
        "description": "主要用于人体感应、智能家居、无人机避障",
        "products": [
            {
                "model": "LD2402",
                "type": "24GHz人体感应",
                "channels": "单芯片",
                "application": "人体存在检测",
                "features": "7米感应距离, 即插即用",
                "price_range": "¥5.99-8 (单品)",
                "stock": "有货"
            },
            {
                "model": "LD2410S",
                "type": "24GHz超低功耗",
                "channels": "单芯片",
                "application": "电池供电人体感应",
                "features": "8米距离, 100uA超低功耗",
                "price_range": "¥15-20 (单品)",
                "stock": "有货"
            },
            {
                "model": "LD2410B",
                "type": "24GHz蓝牙一体",
                "channels": "单芯片",
                "application": "人体存在检测",
                "features": "6米距离, BLE5.0调参",
                "price_range": "¥18-25 (单品)",
                "stock": "有货"
            },
            {
                "model": "LD2412",
                "type": "24GHz高精度",
                "channels": "单芯片",
                "application": "远距离人体检测",
                "features": "9米距离, 75度探测角",
                "price_range": "¥25-35 (单品)",
                "stock": "有货"
            },
            {
                "model": "LD2450",
                "type": "24GHz轨迹跟踪",
                "channels": "1T2R",
                "application": "多目标轨迹跟踪",
                "features": "6米, 3目标, 手势识别",
                "price_range": "¥28-38 (单品)",
                "stock": "有货"
            },
            {
                "model": "LD2461",
                "type": "24GHz 2T4R",
                "channels": "2T4R",
                "application": "人数统计+轨迹",
                "features": "8米, 5人统计, 方位检测",
                "price_range": "¥45-60 (单品)",
                "stock": "有货"
            },
            {
                "model": "CDM324",
                "type": "24GHz多普勒",
                "channels": "单通道",
                "application": "运动检测/无人机避障",
                "features": "15米距离, 低价",
                "price_range": "¥8-15 (单品)",
                "stock": "有货"
            },
            {
                "model": "FMK24-A",
                "type": "24GHz测距",
                "channels": "收发分离",
                "application": "无人机避障/测距",
                "features": "20米测距, FMCW体制",
                "price_range": "¥30-45 (单品)",
                "stock": "有货"
            },
            {
                "model": "R24BBD1",
                "type": "24GHz生物雷达",
                "channels": "单芯片",
                "application": "生命体征/睡眠监测",
                "features": "呼吸探测, 2.75米",
                "price_range": "¥35-50 (单品)",
                "stock": "有货"
            }
        ]
    },

    # 国际厂商
    "ti": {
        "name": "德州仪器 (TI)",
        "description": "国际知名毫米波雷达芯片供应商",
        "products": [
            {
                "model": "AWR1843",
                "type": "77GHz雷达SoC",
                "channels": "3T4R",
                "application": "短中距雷达",
                "features": "集成DSP和MCU",
                "price_range": "¥100-150 (批量)",
                "stock": "有货"
            },
            {
                "model": "AWR1642",
                "type": "77GHz雷达SoC",
                "channels": "2T4R",
                "application": "短距雷达",
                "features": "集成DSP和MCU",
                "price_range": "¥70-100 (批量)",
                "stock": "有货"
            },
            {
                "model": "AWR2944",
                "type": "77GHz 4D雷达",
                "channels": "4T4R",
                "application": "角雷达",
                "features": "高性能",
                "price_range": "¥120-180 (批量)",
                "stock": "有货"
            }
        ]
    },

    "nxp": {
        "name": "恩智浦 (NXP)",
        "description": "汽车雷达芯片领导者",
        "products": [
            {
                "model": "SJA1105",
                "type": "77GHz雷达芯片",
                "channels": "多通道",
                "application": "前雷达、角雷达",
                "features": "车规级",
                "price_range": "¥90-140 (批量)",
                "stock": "有货"
            },
            {
                "model": "SJA1110",
                "type": "77GHz SoC",
                "channels": "多通道",
                "application": "4D成像雷达",
                "features": "下一代产品",
                "price_range": "¥150-220 (批量)",
                "stock": "有货"
            }
        ]
    },

    "infineon": {
        "name": "英飞凌 (Infineon)",
        "description": "汽车毫米波雷达芯片",
        "products": [
            {
                "model": "BGT24ATR12",
                "type": "24GHz发射器",
                "channels": "单通道",
                "application": "工业雷达",
                "features": "SiGe工艺",
                "price_range": "¥25-40 (批量)",
                "stock": "有货"
            },
            {
                "model": "BGT77MLTR16",
                "type": "77GHz雷达芯片",
                "channels": "多通道",
                "application": "车载雷达",
                "features": "CMOS工艺",
                "price_range": "¥80-120 (批量)",
                "stock": "有货"
            }
        ]
    }
}


def get_all_chips():
    """获取所有芯片数据"""
    return RADAR_CHIPS


def get_chips_by_vendor(vendor):
    """按供应商获取芯片"""
    return RADAR_CHIPS.get(vendor, {})


def get_chips_by_frequency(freq):
    """按频率获取芯片"""
    result = {}
    for vendor, data in RADAR_CHIPS.items():
        for product in data.get("products", []):
            if freq in product.get("type", ""):
                if vendor not in result:
                    result[vendor] = data
    return result


def print_price_list():
    """打印价格表"""
    print("=" * 80)
    print("毫米波雷达芯片产品价格表")
    print("=" * 80)

    for vendor, data in RADAR_CHIPS.items():
        print(f"\n【{data['name']}】")
        print(f"  简介: {data['description']}")
        print("-" * 60)
        print(f"  {'型号':<18} {'类型':<14} {'通道':<8} {'价格区间':<18} {'状态'}")
        print("-" * 60)

        for p in data.get("products", []):
            model = p.get("model", "")[:16]
            ptype = p.get("type", "")[:12]
            channels = p.get("channels", "")[:6]
            price = p.get("price_range", "")[:16]
            stock = p.get("stock", "")
            print(f"  {model:<18} {ptype:<14} {channels:<8} {price:<18} {stock}")

    print("\n" + "=" * 80)
    print("价格说明: 批量采购价(1000片以上), 实际价格请联系供应商")
    print("=" * 80)


if __name__ == "__main__":
    print_price_list()
