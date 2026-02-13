# AGENTS.md - Universal Data Crawler

Guidelines for agentic coding agents working in this repository.

## Build Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the crawler (development)
python main.py -a                    # Run all crawlers
python main.py -f                    # Financial crawler only
python main.py -e                    # E-commerce crawler only
python main.py -s                    # Social media crawler only
python main.py -c config/custom.json # With custom config

# Scheduled/Daemon mode
python main.py -d                    # Start scheduler daemon
python main.py --now                 # Run all crawlers once (test mode)
python main.py -r                    # Generate daily report

# Test the system
python tools/quick_start.py

# Build executable (Windows)
build.bat
```

## Test Commands

```bash
# Quick system test (imports + basic functionality)
python tools/quick_start.py

# Test individual crawlers manually
python -c "from crawlers.financial.stock_crawler import StockCrawler; c = StockCrawler({'stock_codes': ['000001']}); print(c.get_realtime_spot())"

# Test storage module
python -c "from core.storage import DataStorage; s = DataStorage(); print('Storage OK')"
```

*Note: This project does not use pytest/unittest. Testing is done via manual execution and quick_start.py.*

## Code Style Guidelines

### File Structure
- Use UTF-8 encoding with `#!/usr/bin/env python3` and `# -*- coding: utf-8 -*-` shebang
- Add module docstrings in Chinese describing purpose
- Import order: stdlib → third-party → local (with sys.path manipulation for local imports)

### Naming Conventions
- **Classes**: PascalCase (e.g., `StockCrawler`, `DataStorage`)
- **Functions/Methods**: snake_case (e.g., `get_realtime_spot`, `run_full_crawl`)
- **Variables**: snake_case (e.g., `stock_codes`, `output_dir`)
- **Constants**: UPPER_CASE (e.g., `MAX_RETRIES`)
- **Private**: Prefix with underscore (e.g., `_parse_jd_item`)

### Formatting
- 4-space indentation (no tabs)
- Double quotes for strings (`"string"`)
- Max line length: 100 characters (soft limit)
- Trailing commas in multi-line collections
- Two blank lines between top-level definitions
- One blank line between methods

### Error Handling
- Use try/except with specific exceptions
- Log errors using `logging` module, not print statements in library code
- Provide fallback behavior (return empty DataFrame/None on failure)
- Use retry logic with exponential backoff for network requests

```python
# Good pattern
import logging
logger = logging.getLogger(__name__)

def safe_request(self, func, *args, **kwargs):
    for i in range(self.retry_times):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"请求失败 ({i+1}/{self.retry_times}): {e}")
            if i == self.retry_times - 1:
                logger.error(f"请求最终失败: {e}")
                return None
            time.sleep(2 ** i)  # 指数退避
```

### Imports Pattern
```python
# Standard library
import sys
import time
from pathlib import Path
from datetime import datetime

# Third-party
try:
    import pandas as pd
    import requests
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    sys.exit(1)

# Local imports (with path manipulation)
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
from core.storage import DataStorage
```

### Logging
- Use the `logging` module, not print statements
- Set up basic config at module level
- Use appropriate levels: DEBUG for details, INFO for progress, WARNING/ERROR for issues

```python
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
```

### Type Hints
- Optional but encouraged for function signatures
- Not required for existing code; maintain consistency

### Comments & Docstrings
- Use Chinese for user-facing docstrings and comments
- Use English for technical comments if preferred
- Document function purpose, args, and return values

### Data Handling
- Use pandas DataFrames for tabular data
- Return empty DataFrames (not None) for failed data operations
- Use pathlib.Path for file operations
- Store timestamps in "YYYY-MM-DD HH:MM:SS" format

### Anti-patterns to Avoid
- Don't use bare `except:` - always catch specific exceptions
- Don't use `print()` in library code (crawlers/core modules)
- Don't hardcode paths - use Path objects
- Don't expose API keys or credentials in code

## Project Structure

```
crawler_system/
├── config/           # Configuration files (JSON)
├── core/             # Core modules
│   ├── storage.py    # Data storage (CSV/JSON/Excel/SQLite)
│   ├── logger.py     # Logging system
│   ├── scheduler.py  # Task scheduler for cron jobs
│   ├── report.py     # Report generator
│   └── notification.py # Email/Webhook notifications
├── crawlers/         # Crawler implementations
│   ├── financial/    # Stock market crawlers
│   ├── ecommerce/    # E-commerce crawlers
│   └── social/       # Social media crawlers
├── tools/            # Utility scripts
├── output/           # Generated data (gitignored)
│   ├── financial/    # Financial data
│   ├── ecommerce/    # E-commerce data
│   ├── social/       # Social media data
│   ├── reports/      # Daily/weekly reports
│   └── logs/         # Log files
├── main.py           # Entry point
├── requirements.txt  # Dependencies
└── demo_schedule.py  # Scheduler demo
```

## Dependencies

Key packages (see requirements.txt for full list):
- `pandas` - Data manipulation
- `requests` - HTTP requests
- `beautifulsoup4` - HTML parsing
- `akshare` - Financial data API
- `openpyxl` - Excel file support

## Adding New Crawlers

1. Create file in `crawlers/<category>/<name>_crawler.py`
2. Implement class with `__init__(self, config)` and `run_full_crawl()` methods
3. Use `DataStorage` for saving data
4. Add configuration section to `config/config.json`
5. Register in `main.py` if needed

## Scheduled Tasks (定时调度)

The crawler supports scheduled execution with automatic reporting.

### Enable Scheduled Tasks

Edit `config/config.json`:
```json
{
  "schedule": {
    "enabled": true,
    "financial_time": "15:30",
    "ecommerce_time": "09:00",
    "social_time": "12:00",
    "daily_report": true,
    "report_time": "18:00"
  }
}
```

### Start Scheduler Daemon

```bash
# Start in daemon mode (runs continuously)
python main.py -d

# Or with custom config
python main.py -d -c config/my.json
```

### Generate Daily Report

```bash
# Generate HTML report manually
python main.py -r
```

Reports are saved to `output/reports/daily_report_YYYY-MM-DD.html`

## Notification Settings (通知设置)

Configure email or webhook notifications in `config/config.json`:

```json
{
  "notification": {
    "email": {
      "enabled": true,
      "smtp_server": "smtp.gmail.com",
      "smtp_port": 587,
      "username": "your_email@gmail.com",
      "password": "your_app_password",
      "to_addrs": ["recipient@example.com"]
    },
    "webhook": {
      "enabled": true,
      "type": "dingtalk",
      "webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=xxx"
    }
  }
}
```

## Configuration

Edit `config/config.json` to customize:
- `financial.stock_codes` - List of stock symbols
- `ecommerce.keywords` - Search keywords
- `social.platforms` - Social media platforms and keywords
- `system.log_level` - Logging verbosity
- `schedule.enabled` - Enable scheduled tasks
- `schedule.financial_time` - Financial crawler schedule time
- `schedule.ecommerce_time` - E-commerce crawler schedule time
- `schedule.social_time` - Social media crawler schedule time
- `schedule.daily_report` - Enable daily report generation
- `notification.email` - Email notification settings
- `notification.webhook` - Webhook notification settings
