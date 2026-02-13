# 定时调度和汇报功能使用指南

## 功能概述

Universal Data Crawler 现在支持定时调度和自动汇报功能，可以：

1. **定时抓取**: 按设定时间自动执行爬虫任务
2. **日报生成**: 自动生成数据抓取日报
3. **邮件通知**: 通过邮件发送执行结果和报告
4. **Webhook通知**: 支持钉钉、企业微信等Webhook通知

## 快速开始

### 1. 配置定时任务

编辑 `config/config.json`：

```json
{
  "schedule": {
    "enabled": true,
    "financial_time": "15:30",
    "ecommerce_time": "09:00",
    "social_time": "12:00",
    "daily_report": true,
    "report_time": "18:00",
    "email_report": false
  }
}
```

参数说明：
- `enabled`: 是否启用定时任务
- `financial_time`: 金融爬虫执行时间 (HH:MM)
- `ecommerce_time`: 电商爬虫执行时间
- `social_time`: 社交媒体爬虫执行时间
- `daily_report`: 是否生成日报
- `report_time`: 日报生成时间
- `email_report`: 是否发送邮件汇报

### 2. 启动定时调度

```bash
# 启动守护进程模式
python main.py -d

# 后台运行（Linux/Mac）
nohup python main.py -d > crawler.log 2>&1 &
```

程序将：
- 在指定时间自动执行爬虫任务
- 生成日报报告
- 记录执行日志

### 3. 生成日报

```bash
# 手动生成日报
python main.py -r

# 日报将保存在 output/reports/daily_report_YYYY-MM-DD.html
```

### 4. 测试定时配置

```bash
# 立即执行一次所有爬虫（不等待定时）
python main.py --now
```

## 邮件通知配置

### Gmail 配置示例

```json
{
  "notification": {
    "email": {
      "enabled": true,
      "smtp_server": "smtp.gmail.com",
      "smtp_port": 587,
      "username": "your_email@gmail.com",
      "password": "your_app_password",
      "from_addr": "your_email@gmail.com",
      "to_addrs": ["recipient@example.com"],
      "use_tls": true
    }
  }
}
```

注意：Gmail 需要使用应用专用密码（App Password）

### QQ邮箱配置示例

```json
{
  "notification": {
    "email": {
      "enabled": true,
      "smtp_server": "smtp.qq.com",
      "smtp_port": 587,
      "username": "your_qq@qq.com",
      "password": "your_authorization_code",
      "from_addr": "your_qq@qq.com",
      "to_addrs": ["recipient@example.com"],
      "use_tls": true
    }
  }
}
```

## Webhook通知配置

### 钉钉机器人

```json
{
  "notification": {
    "webhook": {
      "enabled": true,
      "type": "dingtalk",
      "webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx"
    }
  }
}
```

### 企业微信机器人

```json
{
  "notification": {
    "webhook": {
      "enabled": true,
      "type": "wechat",
      "webhook_url": "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx"
    }
  }
}
```

## 定时任务高级配置

### 自定义抓取时间

支持24小时制时间格式：

```json
{
  "schedule": {
    "financial_time": "09:30",
    "ecommerce_time": "10:00",
    "social_time": "14:00",
    "report_time": "20:00"
  }
}
```

### 只在工作日运行

编辑 `core/scheduler.py` 修改调度逻辑：

```python
# 只在工作日运行（周一至周五）
schedule.every().monday.at(time_str).do(job_func)
schedule.every().tuesday.at(time_str).do(job_func)
schedule.every().wednesday.at(time_str).do(job_func)
schedule.every().thursday.at(time_str).do(job_func)
schedule.every().friday.at(time_str).do(job_func)
```

### 每小时运行一次

```python
# 每小时运行
schedule.every().hour.do(job_func)

# 每30分钟运行
schedule.every(30).minutes.do(job_func)
```

## 日报内容

日报包含以下内容：

1. **执行摘要**
   - 各爬虫执行次数
   - 总记录数
   - 最后执行状态

2. **数据详情**
   - 股票数据记录数
   - 商品数据记录数
   - 社交媒体数据记录数

3. **数据可视化**
   - 数据分布饼图
   - 趋势图表

4. **系统信息**
   - 报告生成时间
   - 输出目录位置

## 日志查看

### 实时查看日志

```bash
# Linux/Mac
tail -f output/logs/crawler.log

# Windows
Get-Content output/logs/crawler.log -Wait
```

### 查看执行历史

```bash
# 查询数据库中的执行日志
python -c "
from core.storage import DataStorage
s = DataStorage()
logs = s.query_data('crawl_logs', limit=10)
print(logs[['crawler_type', 'status', 'records_count', 'start_time']])
"
```

## 常见问题

### Q: 定时任务没有执行？

A: 检查以下几点：
1. `schedule.enabled` 是否设为 `true`
2. 对应爬虫的 `enabled` 是否设为 `true`
3. 时间格式是否正确（HH:MM，24小时制）
4. 查看日志文件是否有错误信息

### Q: 邮件发送失败？

A: 常见原因：
1. SMTP服务器地址或端口错误
2. 用户名或密码错误（注意使用应用专用密码）
3. 邮箱SMTP服务未开启
4. 防火墙阻止了出站连接

### Q: 如何修改定时时间？

A: 编辑 `config/config.json` 修改时间，然后重启守护进程：

```bash
# 停止当前进程
Ctrl+C

# 重新启动
python main.py -d
```

### Q: 日报没有生成？

A: 检查：
1. `schedule.daily_report` 是否设为 `true`
2. `schedule.report_time` 时间设置是否正确
3. 检查 `output/reports/` 目录是否存在

## 系统要求

- Python 3.8+
- schedule 库 (pip install schedule)
- matplotlib 库 (可选，用于生成图表)

## 安全提示

1. **密码安全**: 不要在代码中硬编码密码，使用环境变量或配置文件
2. **配置文件权限**: 设置配置文件权限为只读
   ```bash
   chmod 600 config/config.json
   ```
3. **定期备份**: 定期备份数据库和重要数据

## 技术支持

如有问题，请：
1. 查看日志文件 `output/logs/crawler.log`
2. 运行测试 `python -m pytest tests/test_scheduler.py -v`
3. 查看项目文档 `AGENTS.md`
