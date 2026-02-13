# 爬虫系统 V0.1.0 发布说明

## 版本信息
- **版本**: 0.1.0
- **日期**: 2026-02-13
- **状态**: Alpha

## 模块列表

### 1. 金融数据爬虫 ✓ (可用)
- **状态**: Working
- **数据源**: 新浪API
- **功能**: A股/港股实时行情
- **示例**:
  ```python
  from crawlers.financial.stock_crawler import StockCrawler
  crawler = StockCrawler()
  stocks = crawler.get_stock_data_sina(['000001', '600519'])
  ```

### 2. 电商数据爬虫
- **状态**: 需要Cookie
- **支持平台**: 京东/淘宝/天猫/拼多多/1688
- **配置Cookie**: `python setup_cookie.py add jd 'cookie_string'`

### 3. 电子元件数据
- **状态**: 模拟数据
- **说明**: 等待真实API或Cookie支持

### 4. 社交媒体数据
- **状态**: 需要Cookie
- **说明**: 微博/知乎等平台需要登录

### 5. 雷达芯片价格数据 ✓ (可用)
- **状态**: 静态数据
- **内容**: 24GHz/60GHz/77GHz毫米波雷达芯片价格
- **数据量**: 9个供应商, 30+产品

## 核心功能

### Cookie配置
```bash
# 查看帮助
python setup_cookie.py guide

# 添加Cookie
python setup_cookie.py add jd "pt_key=xxx;pt_pin=xxx;..."

# 交互式配置
python setup_cookie.py interactive
```

### 反爬虫绕过
```python
from crawlers.anti_crawler import AntiCrawlerBypass

bypass = AntiCrawlerBypass({
    "use_curl_cffi": True,
    "min_delay": 2,
    "max_delay": 4,
})

response = bypass.get(url, session_method="curl_cffi")
```

## 快速开始

```python
# 运行示例
python example.py
```

## 文件结构

```
crawler_system/
├── crawlers/
│   ├── __init__.py          # 模块导出
│   ├── financial/            # 金融爬虫
│   │   └── stock_crawler.py
│   ├── ecommerce/           # 电商爬虫
│   │   ├── product_crawler.py
│   │   ├── electronic_component_crawler.py
│   │   ├── radar_chip_data.py      # 雷达芯片价格
│   │   └── ...
│   ├── social/              # 社交媒体爬虫
│   ├── anti_crawler.py      # 反爬虫绕过
│   └── config/
│       └── cookie_manager.py
├── core/                    # 核心组件
├── tests/                   # 测试
├── version.py               # 版本信息
├── example.py               # 使用示例
└── setup_cookie.py          # Cookie配置工具
```

## 更新日志

### V0.1.0 (2026-02-13)
- 初始版本发布
- 金融数据爬虫 - 新浪API实时数据
- 电商数据爬虫框架 - 需要Cookie
- 电子元件数据 - 模拟数据
- 反爬虫绕过模块
- Cookie配置管理器
- 毫米波雷达芯片价格数据库

## 注意事项

1. 电商平台数据需要登录Cookie才能获取
2. 金融数据API可能因网络问题失败
3. 反爬虫模块需要安装: `pip install curl_cffi cloudscraper`
4. 浏览器自动化需要: `pip install playwright && playwright install chromium`
