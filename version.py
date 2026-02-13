"""
爬虫系统版本信息
"""
__version__ = "0.1.0"
__author__ = "Search Project Team"
__description__ = "多源数据爬虫系统 - 支持金融、电商、电子元件、社交媒体数据"
__status__ = "alpha"

# 版本历史
VERSION_HISTORY = {
    "0.1.0": {
        "date": "2026-02-13",
        "features": [
            "金融股票数据爬虫 - 新浪API实时数据",
            "电商数据爬虫框架 - 需要Cookie支持",
            "电子元件数据 - 模拟数据(等待真实API)",
            "反爬虫绕过模块 - curl_cffi/cloudscraper",
            "Cookie配置管理器",
            "毫米波雷达芯片价格数据库",
        ],
        "notes": "初始版本发布"
    }
}

# 模块列表
MODULES = {
    "financial": {
        "name": "金融数据爬虫",
        "status": "working",
        "description": "A股/港股/美股实时行情"
    },
    "ecommerce": {
        "name": "电商数据爬虫",
        "status": "需要Cookie",
        "description": "京东/淘宝/拼多多等平台"
    },
    "electronic": {
        "name": "电子元件数据",
        "status": "模拟数据",
        "description": "芯片/电阻/电容等元件"
    },
    "social": {
        "name": "社交媒体数据",
        "status": "需要Cookie",
        "description": "微博/知乎等平台"
    },
    "radar": {
        "name": "雷达芯片价格",
        "status": "静态数据",
        "description": "毫米波雷达芯片/模块价格"
    }
}


def get_version():
    """获取版本号"""
    return __version__


def get_module_status():
    """获取模块状态"""
    return MODULES
