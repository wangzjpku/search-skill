# Universal Data Crawler v2.0

通用数据爬虫系统 - 支持金融数据、电商数据、社交媒体数据爬取

## 功能特性

### 1. 金融数据爬虫 (financial)
- **A股市场**: 实时行情、历史K线、个股信息
- **港股市场**: 实时行情、历史数据
- **美股市场**: 实时行情、历史数据
- **板块数据**: 行业板块、概念板块行情
- **市场情绪**: 涨跌停统计
- **数据源**: AKShare (稳定、免费、无需API Key)

### 2. 电商数据爬虫 (ecommerce)
- **京东**: 商品搜索、价格、销量、店铺信息
- **淘宝**: 基础框架（需登录，建议使用Selenium增强）
- **拼多多**: 基础框架
- **反爬策略**: 随机User-Agent、随机延迟、多页爬取

### 3. 社交媒体爬虫 (social)
- **Twitter/X**: 通过Nitter镜像获取推文
- **Reddit**: 公开API获取帖子
- **LinkedIn/Facebook**: 基础框架
- **新闻聚合**: 可扩展新闻API

### 4. 数据存储
- **文件格式**: CSV、JSON、Excel (xlsx)
- **数据库**: SQLite (轻量级，适合旧电脑)
- **日志系统**: 文件日志 + 控制台日志
- **数据监控**: 爬取统计、错误记录

## 系统要求

- **操作系统**: Windows 7/8/10/11
- **内存**: 4GB+ (推荐8GB)
- **磁盘**: 1GB+ 可用空间
- **网络**: 需要网络连接
- **Python**: 3.8+ (仅开发/源码运行时需要)

## 快速开始

### 方式1: 使用打包版本 (推荐)

1. **运行打包脚本** (在开发机器上):
   ```batch
   build.bat
   ```

2. **复制到目标电脑**:
   - 复制 `release\UniversalDataCrawler\` 文件夹

3. **运行**:
   - 双击 `启动爬虫.bat` 运行所有爬虫
   - 或双击 `仅金融数据.bat` / `仅电商数据.bat`

### 方式2: 源码运行

1. **安装依赖**:
   ```bash
   pip install -r requirements.txt
   ```

2. **运行爬虫**:
   ```bash
   python main.py -a        # 运行所有爬虫
   python main.py -f        # 仅运行金融爬虫
   python main.py -e        # 仅运行电商爬虫
   python main.py -s        # 仅运行社交媒体爬虫
   ```

## 配置文件

编辑 `config/config.json`:

```json
{
  "system": {
    "output_dir": "output",
    "log_level": "INFO"
  },
  "financial": {
    "enabled": true,
    "markets": ["A股", "港股", "美股"],
    "stock_codes": ["000001", "000002", "600519"],
    "data_types": ["实时行情", "历史数据", "板块数据"],
    "output_format": ["csv", "json", "xlsx"]
  },
  "ecommerce": {
    "enabled": true,
    "platforms": ["京东"],
    "keywords": ["手机", "耳机"],
    "max_pages": 3
  },
  "social": {
    "enabled": true,
    "platforms": {
      "twitter": {
        "enabled": true,
        "keywords": ["AI", "technology"],
        "max_posts": 30
      },
      "reddit": {
        "enabled": true,
        "keywords": ["investment"],
        "max_posts": 20
      }
    }
  }
}
```

## 输出文件

```
output/
├── financial/
│   ├── stock_data_YYYYMMDD_HHMMSS.csv    # 金融数据CSV
│   ├── stock_data_YYYYMMDD_HHMMSS.json   # 金融数据JSON
│   └── stock_data_YYYYMMDD_HHMMSS.xlsx   # 金融数据Excel
├── ecommerce/
│   ├── products_YYYYMMDD_HHMMSS.csv      # 电商数据CSV
│   └── products_YYYYMMDD_HHMMSS.json     # 电商数据JSON
├── social/
│   ├── social_posts_YYYYMMDD_HHMMSS.csv  # 社交媒体数据CSV
│   └── social_posts_YYYYMMDD_HHMMSS.json # 社交媒体数据JSON
├── logs/
│   └── crawler.log                       # 运行日志
└── data.db                               # SQLite数据库
```

## 数据库结构

### stock_data 表
| 字段 | 说明 |
|------|------|
| code | 股票代码 |
| name | 股票名称 |
| market | 市场类型 (A股/港股/美股) |
| trade_date | 交易日期 |
| open | 开盘价 |
| high | 最高价 |
| low | 最低价 |
| close | 收盘价 |
| volume | 成交量 |

### products 表
| 字段 | 说明 |
|------|------|
| platform | 电商平台 |
| product_id | 商品ID |
| name | 商品名称 |
| price | 当前价格 |
| shop_name | 店铺名称 |
| sales_count | 销量/评论数 |

### social_posts 表
| 字段 | 说明 |
|------|------|
| platform | 社交平台 |
| author | 作者 |
| content | 内容 |
| likes | 点赞数 |
| shares | 转发数 |
| comments | 评论数 |

## 命令行参数

```
main.py [-h] [-a] [-f] [-e] [-s] [-c CONFIG]

选项:
  -h, --help            显示帮助信息
  -a, --all             运行所有爬虫 (默认)
  -f, --financial       仅运行金融数据爬虫
  -e, --ecommerce       仅运行电商数据爬虫
  -s, --social          仅运行社交媒体爬虫
  -c CONFIG, --config CONFIG
                        指定配置文件路径
```

## 项目结构

```
crawler_system/
├── config/
│   └── config.json                 # 配置文件
├── core/
│   ├── __init__.py
│   ├── storage.py                  # 数据存储管理
│   └── logger.py                   # 日志系统
├── crawlers/
│   ├── financial/
│   │   └── stock_crawler.py        # 金融爬虫
│   ├── ecommerce/
│   │   └── product_crawler.py      # 电商爬虫
│   └── social/
│       └── social_crawler.py       # 社交媒体爬虫
├── tools/
│   └── quick_start.py              # 快速测试工具
├── output/                         # 输出目录
├── main.py                         # 主程序
├── build.bat                       # 打包脚本
├── requirements.txt                # Python依赖
└── README.md                       # 本文档
```

## 开发指南

### 添加新的数据源

1. 在 `crawlers/` 下创建新的爬虫模块
2. 继承基类并实现 `run_full_crawl()` 方法
3. 在 `main.py` 中注册新爬虫
4. 在 `config.json` 中添加配置项

### 示例: 添加新爬虫

```python
# crawlers/custom/my_crawler.py
from core.storage import DataStorage

class MyCrawler:
    def __init__(self, config):
        self.config = config
        self.storage = DataStorage()
    
    def run_full_crawl(self):
        # 实现爬取逻辑
        data = [...]
        self.storage.save_custom_data(data)
        return True
```

## 常见问题

### Q: 爬取速度太慢？
A: 系统在代码中内置了延迟以避免被封。可在 `config.json` 中调整 `request_delay` 参数。

### Q: 某些平台爬取失败？
A: 
- 检查网络连接
- 目标网站可能更新了反爬机制
- 社交媒体平台建议使用官方API

### Q: 如何定时运行？
A: 使用Windows任务计划程序:
1. 创建基本任务
2. 设置触发器（每天/每周）
3. 操作选择 `启动爬虫.bat`

### Q: 数据文件在哪里？
A: 所有数据保存在 `output/` 目录:
- CSV/JSON/Excel 文件可直接用Excel或文本编辑器打开
- SQLite数据库可用 [DB Browser for SQLite](https://sqlitebrowser.org/) 打开

## 法律声明

本工具仅供学习研究使用，请遵守以下准则:

1. **遵守robots.txt**: 尊重目标网站的爬虫协议
2. **控制请求频率**: 系统已内置延迟，请勿修改过短
3. **数据使用**: 仅用于个人学习，不得商用
4. **隐私保护**: 不爬取个人敏感信息

## 技术支持

### 依赖问题
```bash
# 如果安装依赖失败，尝试升级pip
python -m pip install --upgrade pip

# 重新安装依赖
pip install -r requirements.txt --force-reinstall
```

### 打包问题
```bash
# 如果打包失败，清理缓存后重试
rmdir /s /q build dist
pip install pyinstaller --force-reinstall
build.bat
```

### 运行问题
检查日志文件 `output/logs/crawler.log` 获取详细错误信息。

## 更新日志

### v2.0.0 (2024-02)
- 新增多平台支持 (Twitter, Reddit)
- 增强反爬策略 (随机User-Agent、随机延迟)
- 新增日志系统和监控功能
- 优化打包配置，支持Win7+
- 新增板块数据、市场情绪数据

### v1.0.0 (2024-02)
- 初始版本发布
- 支持金融、电商、社交媒体三大模块
- 支持CSV/JSON/Excel/SQLite多种格式

## 许可证

MIT License - 仅供学习研究使用

---

**注意**: 使用本工具即表示您同意遵守相关法律法规和目标网站的使用条款。开发者不对任何滥用行为负责。
