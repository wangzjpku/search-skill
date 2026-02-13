#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Pytest fixtures and configuration for crawler tests
"""

import os
import sys
import json
import sqlite3
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch
import pytest

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Test directories
TEST_DIR = Path(__file__).parent
TEST_DATA_DIR = TEST_DIR / "test_data"
TEST_OUTPUT_DIR = TEST_DIR / "test_output"
MOCK_DIR = TEST_DIR / "mock_responses"

# Ensure directories exist
TEST_DATA_DIR.mkdir(exist_ok=True)
TEST_OUTPUT_DIR.mkdir(exist_ok=True)
MOCK_DIR.mkdir(exist_ok=True)


@pytest.fixture(scope="session")
def test_config():
    """Session-wide test configuration"""
    return {
        "system": {
            "name": "Test Crawler",
            "version": "1.0.0",
            "output_dir": str(TEST_OUTPUT_DIR),
            "log_level": "DEBUG",
            "max_retries": 3,
            "request_delay": 0.1,
        },
        "financial": {
            "enabled": True,
            "markets": ["A股"],
            "stock_codes": ["000001", "000002"],
            "data_types": ["实时行情"],
            "output_format": ["csv", "json"],
            "retry_times": 3,
            "request_delay": 0.1,
        },
        "ecommerce": {
            "enabled": True,
            "platforms": ["京东"],
            "keywords": ["test"],
            "max_pages": 1,
            "output_format": ["csv"],
        },
        "social": {
            "enabled": True,
            "platforms": {
                "twitter": {"enabled": False, "keywords": [], "max_posts": 10},
                "reddit": {"enabled": False, "keywords": [], "max_posts": 10},
            },
            "output_format": ["csv"],
        },
    }


@pytest.fixture
def temp_dir():
    """Create a temporary directory for each test"""
    temp_path = tempfile.mkdtemp(prefix="crawler_test_")
    yield Path(temp_path)
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def mock_storage(temp_dir):
    """Create a mock storage instance"""
    from core.storage import DataStorage

    storage = DataStorage(output_dir=str(temp_dir))
    return storage


@pytest.fixture
def sample_stock_data():
    """Sample stock data for testing"""
    return [
        {
            "code": "000001",
            "name": "平安银行",
            "market": "A股",
            "open": 10.5,
            "high": 10.8,
            "low": 10.3,
            "close": 10.6,
            "volume": 1000000,
            "amount": 10500000.0,
            "change_pct": 0.95,
            "trade_date": datetime.now().strftime("%Y-%m-%d"),
        },
        {
            "code": "000002",
            "name": "万科A",
            "market": "A股",
            "open": 15.2,
            "high": 15.5,
            "low": 15.0,
            "close": 15.3,
            "volume": 2000000,
            "amount": 30600000.0,
            "change_pct": 0.66,
            "trade_date": datetime.now().strftime("%Y-%m-%d"),
        },
    ]


@pytest.fixture
def sample_product_data():
    """Sample product data for testing"""
    return [
        {
            "platform": "京东",
            "product_id": "123456",
            "name": "Test Phone",
            "price": 2999.0,
            "original_price": 3299.0,
            "discount": "9折",
            "category": "手机",
            "shop_name": "Test Shop",
            "sales_count": 1000,
            "rating": 4.8,
            "url": "https://item.jd.com/123456.html",
            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    ]


@pytest.fixture
def sample_social_data():
    """Sample social media data for testing"""
    return [
        {
            "platform": "Twitter/X",
            "post_id": "abc123",
            "author": "@testuser",
            "content": "Test tweet content",
            "keywords": "AI",
            "likes": 100,
            "shares": 50,
            "comments": 25,
            "publish_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "url": "https://twitter.com/test/status/abc123",
            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    ]


@pytest.fixture
def mock_response():
    """Create mock HTTP response"""

    def _create_response(status_code=200, json_data=None, text="", headers=None):
        mock = Mock()
        mock.status_code = status_code
        mock.json.return_value = json_data or {}
        mock.text = text
        mock.headers = headers or {}
        mock.raise_for_status = Mock()
        if status_code >= 400:
            mock.raise_for_status.side_effect = Exception(f"HTTP {status_code}")
        return mock

    return _create_response


@pytest.fixture
def mock_html_response():
    """Sample HTML responses for testing"""
    return {
        "jd_search": """
        <html>
        <div id="J_goodsList">
            <li class="gl-item" data-sku="123456">
                <div class="p-name"><a><em>Test Phone</em></a></div>
                <div class="p-price"><i>2999</i></div>
                <div class="p-shop"><a>Test Shop</a></div>
                <div class="p-commit"><a>1000+评价</a></div>
            </li>
        </div>
        </html>
        """,
        "nitter_tweet": """
        <div class="timeline-item">
            <div class="username">@testuser</div>
            <div class="tweet-content">Test tweet</div>
            <div class="tweet-date"><a href="/test/status/123">2h ago</a></div>
            <div class="tweet-stat"><div class="icon-heart"></div>100</div>
        </div>
        """,
        "empty_page": "<html><body></body></html>",
    }


@pytest.fixture(autouse=True)
def cleanup_output():
    """Clean up test output before each test"""
    if TEST_OUTPUT_DIR.exists():
        shutil.rmtree(TEST_OUTPUT_DIR, ignore_errors=True)
    TEST_OUTPUT_DIR.mkdir(exist_ok=True)
    yield
    # Cleanup after test


@pytest.fixture(autouse=True)
def reset_logger():
    """Reset LoggerManager state before each test"""
    from core.logger import LoggerManager
    LoggerManager.reset()
    yield


@pytest.fixture(scope="session", autouse=True)
def session_cleanup():
    """Clean up all test data after session"""
    yield
    # Final cleanup
    for dir_path in [TEST_DATA_DIR, TEST_OUTPUT_DIR, MOCK_DIR]:
        if dir_path.exists():
            shutil.rmtree(dir_path, ignore_errors=True)
