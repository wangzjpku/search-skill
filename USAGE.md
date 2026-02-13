# 爬虫系统 V0.1.0 完整使用手册

## 目录
1. [项目简介](#1-项目简介)
2. [环境配置](#2-环境配置)
3. [模块说明](#3-模块说明)
4. [快速开始](#4-快速开始)
5. [金融数据爬虫](#5-金融数据爬虫)
6. [电商数据爬虫](#6-电商数据爬虫)
7. [雷达芯片价格](#7-雷达芯片价格)
8. [Cookie配置](#8-cookie配置)
9. [反爬虫模块](#9-反爬虫模块)
10. [常见问题](#10-常见问题)

---

## 1. 项目简介

**search-skill** 是一个多源数据爬虫系统，支持：

| 模块 | 状态 | 说明 |
|------|------|------|
| 金融股票数据 | ✅ 可用 | 新浪API实时数据 |
| 电商数据 | ⚠️ 需要Cookie | 京东/淘宝等 |
| 电子元件数据 | ⚠️ 模拟数据 | 等待API |
| 雷达芯片价格 | ✅ 可用 | 静态数据库 |

---

## 2. 环境配置

### 2.1 安装依赖

```bash
pip install -r requirements.txt
```

### 2.2 可选依赖

```bash
# 浏览器自动化 (用于绕过反爬)
pip install playwright
playwright install chromium

# TLS指纹模拟
pip install curl_cffi

# Cloudflare绕过
pip install cloudscraper
```

---

## 3. 模块说明

### 3.1 目录结构

```
crawler_system/
├── crawlers/
│   ├── __init__.py          # 模块导出
│   ├── anti_crawler.py      # 反爬虫绕过
│   ├── config/
│   │   └── cookie_manager.py # Cookie管理
│   ├── financial/
│   │   └── stock_crawler.py # 股票爬虫
│   ├── ecommerce/
│   │   ├── product_crawler.py
│   │   ├── electronic_component_crawler.py
│   │   ├── radar_chip_data.py    # 雷达芯片价格
│   │   └── ...
│   └── social/
│       └── social_crawler.py
├── core/                    # 核心组件
├── tests/                   # 测试
├── version.py              # 版本信息
├── example.py              # 使用示例
└── setup_cookie.py        # Cookie配置
```

### 3.2 版本信息

```python
from version import get_version, get_module_status

print(get_version())  # 0.1.0
print(get_module_status())
```

---

## 4. 快速开始

### 4.1 运行示例

```bash
python example.py
```

输出示例：
```
============================================================
爬虫系统 V0.1.0 使用示例
============================================================

【1. 金融股票数据】
----------------------------------------
  000001 平安银行     ¥10.92
  600519 贵州茅台     ¥1483.21
  601318 中国平安     ¥65.24

【2. Cookie配置状态】
----------------------------------------
  京东: 未配置
  淘宝: 未配置

【3. 反爬虫绕过】
----------------------------------------
  ✓ AntiCrawlerBypass 已就绪

【4. 毫米波雷达芯片价格】
----------------------------------------
  24GHz模块 (最便宜):
    LD2402: ¥5.99-8 (单品)
```

### 4.2 运行主程序

```bash
python main.py
```

---

## 5. 金融数据爬虫

### 5.1 基本用法

```python
from crawlers.financial.stock_crawler import StockCrawler

# 创建爬虫
crawler = StockCrawler()

# 获取实时行情
stocks = crawler.get_stock_data_sina(['000001', '600519', '601318'])

for _, row in stocks.iterrows():
    print(f"{row['code']} {row['name']} ¥{row['price']:.2f}")
```

### 5.2 支持的市场

- **A股**: 000001, 600519 等
- **港股**: 00700, 09988 等
- **美股**: AAPL, MSFT 等

### 5.3 API列表

```python
# 实时行情
crawler.get_stock_data_sina(['股票代码'])

# 历史数据
crawler.get_stock_history('000001', market='A股', start_date='2024-01-01')

# 板块数据
crawler.get_sector_data()

# 市场情绪
crawler.get_market_sentiment()

# 股票列表
crawler.get_a_share_list()    # A股
crawler.get_hk_share_list()   # 港股
crawler.get_us_share_list()   # 美股
```

### 5.4 输出格式

数据保存到 `output/financial/` 目录：
- CSV: `stock_data_20260213_123456.csv`
- JSON: `stock_data_20260213_123456.json`

---

## 6. 电商数据爬虫

### 6.1 状态说明

⚠️ **重要**: 京东、淘宝、拼多多等平台需要登录Cookie才能获取真实数据。

### 6.2 配置Cookie

详见第8节"Cookie配置"

### 6.3 使用示例

```python
from crawlers.ecommerce.jd_crawler_with_cookie import JDCrawlerWithCookie

crawler = JDCrawlerWithCookie()
products = crawler.search("手机", page=1)

for p in products:
    print(f"{p['name']} ¥{p['price']}")
```

### 6.4 支持的平台

| 平台 | 代码 | Cookie必需 |
|------|------|-----------|
| 京东 | jd | 是 |
| 淘宝 | taobao | 是 |
| 天猫 | tmall | 是 |
| 拼多多 | pinduoduo | 是 |
| 1688 | 1688 | 是 |

---

## 7. 雷达芯片价格

### 7.1 使用方法

```python
from crawlers.ecommerce.radar_chip_data import RADAR_CHIPS, print_price_list

# 打印全部价格表
print_price_list()

# 获取特定供应商
calterah = RADAR_CHIPS['calterah']
for product in calterah['products']:
    print(f"{product['model']}: {product['price_range']}")
```

### 7.2 价格表概览

#### 消费级24GHz模块 (最便宜)

| 型号 | 距离 | 价格 |
|------|------|------|
| LD2402 | 7米 | ¥5.99 |
| CDM324 | 15米 | ¥8-15 |
| LD2410S | 8米 | ¥15-20 |
| LD2450 | 6米 | ¥28-38 |

#### 车规级77GHz芯片

| 型号 | 供应商 | 价格(批量) |
|------|--------|-----------|
| CAL77S224-AE | 加特兰 | ¥80-120 |
| AWR1843 | TI | ¥100-150 |
| SKY17220 | 斯凯瑞利 | ¥150-220 |

---

## 8. Cookie配置

### 8.1 为什么需要Cookie

京东、淘宝等平台有反爬机制，需要登录后才能访问商品数据。

### 8.2 获取Cookie步骤

1. **打开浏览器**，访问目标网站并登录
2. 按 `F12` 打开开发者工具
3. 切换到 `Console` 标签
4. 粘贴并回车：
   ```javascript
   copy(document.cookie)
   ```
5. Cookie已复制到剪贴板

### 8.3 配置Cookie

#### 方法1: 命令行

```bash
python setup_cookie.py add jd "粘贴的Cookie"
python setup_cookie.py add taobao "粘贴的Cookie"
```

#### 方法2: 交互式

```bash
python setup_cookie.py interactive
```

#### 方法3: 直接编辑

创建 `crawler_system/config/cookies.json`:

```json
{
    "jd": "pt_key=xxx; pt_pin=xxx; ...",
    "taobao": "cookie2=xxx; _tb_token_=xxx; ..."
}
```

### 8.4 查看Cookie状态

```bash
python setup_cookie.py guide
```

---

## 9. 反爬虫模块

### 9.1 AntiCrawlerBypass

支持多种反爬绕过技术：

```python
from crawlers.anti_crawler import AntiCrawlerBypass

# 创建绕过器
bypass = AntiCrawlerBypass({
    "use_curl_cffi": True,  # TLS指纹
    "min_delay": 2,         # 最小延迟
    "max_delay": 4,         # 最大延迟
})

# 发送请求
response = bypass.get(url, session_method="curl_cffi")
```

### 9.2 支持的方法

| 方法 | 说明 |
|------|------|
| `requests` | 标准requests库 |
| `curl_cffi` | TLS指纹模拟 |
| `cloudscraper` | Cloudflare绕过 |

### 9.3 功能特性

- ✅ 随机User-Agent轮换
- ✅ 随机请求间隔
- ✅ 代理池支持
- ✅ TLS指纹模拟
- ✅ 自动重试

---

## 10. 常见问题

### Q1: 股票数据获取失败？

**A**: 检查网络连接，新浪API可能不稳定。可重试或使用备用API。

### Q2: 电商数据为空？

**A**: 需要配置Cookie，详见第8节。部分平台可能被临时封禁，建议更换IP。

### Q3: 如何定时运行？

**A**: 使用Windows任务计划程序或cron：

```bash
# Windows
schtasks /create /tn "Crawler" /tr "python main.py" /sc daily /st 09:00
```

### Q4: 如何处理验证码？

**A**:
1. 使用Cookie绕过
2. 使用代理IP
3. 使用打码平台（如打码兔）

### Q5: 如何添加新的爬虫？

**A**:
```python
# 在 crawlers/ 下创建新模块
# 继承基本结构
class MyCrawler:
    def __init__(self, config=None):
        self.config = config or {}

    def crawl(self):
        # 实现爬取逻辑
        return data
```

---

## 附录：版本信息

- **版本**: 0.1.0
- **日期**: 2026-02-13
- **状态**: Alpha

### 更新日志

| 版本 | 日期 | 说明 |
|------|------|------|
| 0.1.0 | 2026-02-13 | 初始版本发布 |

---

## 技术支持

如有问题，请提交Issue：
https://github.com/wangzjpku/search-skill/issues

---

**声明**: 本工具仅供学习研究使用，请遵守相关法律法规和目标网站的使用条款。
