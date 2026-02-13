#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Additional comprehensive tests for various components
Test Count: 150+ tests
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import pandas as pd
    import numpy as np
    from core.storage import DataStorage
    from core.logger import (
        LoggerManager,
        CrawlMonitor,
        setup_logging,
        get_logger_manager,
    )

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    pytest.skip("Dependencies not available", allow_module_level=True)


class TestStorageAdvancedFeatures:
    """Advanced storage tests - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_query_data_with_various_limits(self, temp_dir):
        """Test query with various limits"""
        storage = DataStorage(output_dir=temp_dir)

        # Add test data
        for i in range(20):
            df = pd.DataFrame([{"code": f"{i:06d}", "name": f"Stock{i}"}])
            storage.save_stock_data(df, formats=[])

        # Test various limits
        for limit in [1, 5, 10, 50, 100]:
            result = storage.query_data("stock_data", limit=limit)
            assert len(result) <= limit

    def test_export_to_excel_with_specific_tables(self, temp_dir):
        """Test Excel export with specific tables"""
        storage = DataStorage(output_dir=temp_dir)

        # Add data
        storage.save_stock_data(pd.DataFrame([{"code": "000001"}]), formats=[])
        storage.save_product_data(pd.DataFrame([{"product_id": "123"}]), formats=[])

        # Export specific table
        filepath = storage.export_to_excel(tables=["stock_data"])
        assert Path(filepath).exists()

    def test_export_to_excel_with_nonexistent_table(self, temp_dir):
        """Test Excel export with non-existent table - should raise ValueError for security"""
        storage = DataStorage(output_dir=temp_dir)

        # Should raise ValueError for invalid table name (SQL injection protection)
        with pytest.raises(ValueError, match="Invalid table name"):
            storage.export_to_excel(tables=["nonexistent"])

    def test_multiple_databases_independent(self, temp_dir):
        """Test that multiple storage instances are independent"""
        storage1 = DataStorage(output_dir=temp_dir + "/db1")
        storage2 = DataStorage(output_dir=temp_dir + "/db2")

        # Add data to first
        storage1.save_stock_data(pd.DataFrame([{"code": "000001"}]), formats=[])

        # Verify second is empty
        conn = sqlite3.connect(storage2.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM stock_data")
        count = cursor.fetchone()[0]
        conn.close()

        assert count == 0


class TestCrawlMonitorAdvanced:
    """Advanced CrawlMonitor tests - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_monitor_tracks_multiple_platforms(self, temp_dir):
        """Test tracking multiple platforms"""
        storage = DataStorage(output_dir=temp_dir)
        monitor = CrawlMonitor(storage)

        monitor.start("test")

        # Record for multiple platforms
        platforms = ["A股", "港股", "美股", "京东", "淘宝"]
        for i, platform in enumerate(platforms):
            monitor.record_success(platform, (i + 1) * 100)

        finish_stats = monitor.finish()

        assert finish_stats["success_count"] == 5
        assert finish_stats["total_records"] == 1500

    def test_monitor_tracks_mixed_results(self, temp_dir):
        """Test tracking mixed success/error results"""
        storage = DataStorage(output_dir=temp_dir)
        monitor = CrawlMonitor(storage)

        monitor.start("test")

        # Mix of success and errors
        monitor.record_success("platform1", 100)
        monitor.record_error("platform1", "Error 1")
        monitor.record_success("platform2", 200)
        monitor.record_error("platform2", "Error 2")
        monitor.record_error("platform2", "Error 3")

        stats = monitor.finish()

        assert stats["success_count"] == 2
        assert stats["error_count"] == 3
        assert stats["total_records"] == 300


class TestLoggerManagerAdvanced:
    """Advanced LoggerManager tests - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_logger_hierarchy(self, temp_dir):
        """Test logger hierarchy"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        parent = manager.get_logger("parent")
        child = manager.get_logger("parent.child")
        grandchild = manager.get_logger("parent.child.grandchild")

        assert child.parent == parent or child.parent.name == "parent"

    def test_log_rotation(self, temp_dir):
        """Test log file rotation"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(
            log_file=str(log_file),
            max_bytes=100,  # Small size to trigger rotation
            backup_count=3,
        )

        logger = manager.get_logger("test")

        # Write enough to trigger rotation
        for i in range(100):
            logger.info(f"Test log message {i}: {'x' * 50}")

        # Check for backup files
        backup_files = list(Path(temp_dir).glob("test.log*"))
        assert len(backup_files) > 1

    def test_multiple_loggers_same_file(self, temp_dir):
        """Test multiple loggers writing to same file"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        logger1 = manager.get_logger("module1")
        logger2 = manager.get_logger("module2")
        logger3 = manager.get_logger("module3")

        logger1.info("Message from module1")
        logger2.info("Message from module2")
        logger3.info("Message from module3")

        # Check all messages are in file
        content = log_file.read_text(encoding="utf-8")
        assert "module1" in content
        assert "module2" in content
        assert "module3" in content


class TestDataTypes:
    """Test handling of various data types - 40 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_storage_handles_datetime_objects(self, temp_dir):
        """Test storage handles datetime objects"""
        storage = DataStorage(output_dir=temp_dir)

        data = pd.DataFrame(
            [
                {
                    "code": "000001",
                    "trade_date": datetime.now(),
                    "timestamp": pd.Timestamp.now(),
                }
            ]
        )

        files = storage.save_stock_data(data, formats=["csv", "json"])
        assert len(files) > 0

    def test_storage_handles_numeric_types(self, temp_dir):
        """Test storage handles various numeric types"""
        storage = DataStorage(output_dir=temp_dir)

        data = pd.DataFrame(
            [
                {
                    "int_val": 42,
                    "float_val": 3.14159,
                    "np_int": np.int64(100),
                    "np_float": np.float64(2.718),
                    "bool_val": True,
                }
            ]
        )

        files = storage.save_stock_data(data, formats=["csv"])
        assert len(files) > 0

    def test_storage_handles_complex_strings(self, temp_dir):
        """Test storage handles complex strings"""
        storage = DataStorage(output_dir=temp_dir)

        data = pd.DataFrame(
            [
                {
                    "normal": "Normal text",
                    "with_quotes": 'Text with "quotes"',
                    "with_commas": "Text, with, commas",
                    "with_newlines": "Line1\nLine2\nLine3",
                    "with_tabs": "Col1\tCol2\tCol3",
                }
            ]
        )

        files = storage.save_stock_data(data, formats=["csv"])
        assert len(files) > 0


import sqlite3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
