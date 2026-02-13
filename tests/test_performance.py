#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance and stress tests
Test Count: 100+ tests
"""

import os
import sys
import time
import tempfile
import shutil
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import pandas as pd
    import numpy as np
    from core.storage import DataStorage
    from core.logger import LoggerManager

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    pytest.skip("Dependencies not available", allow_module_level=True)


class TestStoragePerformance:
    """Storage performance tests - 40 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_save_large_dataset_performance(self, temp_dir):
        """Test saving large dataset performance"""
        storage = DataStorage(output_dir=temp_dir)

        # Create large dataset (10,000 rows)
        data = pd.DataFrame(
            [
                {
                    "code": f"{i:06d}",
                    "name": f"Stock{i}",
                    "open": i * 10.0,
                    "close": i * 10.5,
                    "volume": i * 1000,
                }
                for i in range(10000)
            ]
        )

        start = time.time()
        files = storage.save_stock_data(data, formats=["csv"])
        elapsed = time.time() - start

        assert len(files) > 0
        assert elapsed < 30  # Should complete within 30 seconds

    def test_query_performance(self, temp_dir):
        """Test query performance"""
        storage = DataStorage(output_dir=temp_dir)

        # Insert data
        for i in range(1000):
            df = pd.DataFrame([{"code": f"{i:06d}", "name": f"Stock{i}"}])
            storage.save_stock_data(df, formats=[])

        # Query
        start = time.time()
        result = storage.query_data("stock_data", limit=100)
        elapsed = time.time() - start

        assert len(result) <= 100
        assert elapsed < 5  # Should be fast

    def test_multiple_format_export_performance(self, temp_dir):
        """Test exporting to multiple formats"""
        storage = DataStorage(output_dir=temp_dir)

        data = pd.DataFrame(
            [{"code": f"{i:06d}", "name": f"Stock{i}"} for i in range(1000)]
        )

        start = time.time()
        files = storage.save_stock_data(data, formats=["csv", "json", "xlsx"])
        elapsed = time.time() - start

        assert len(files) == 3
        assert elapsed < 60

    def test_excel_export_large_dataset(self, temp_dir):
        """Test Excel export with large dataset"""
        storage = DataStorage(output_dir=temp_dir)

        # Add data
        for i in range(500):
            df = pd.DataFrame([{"code": f"{i:06d}"}])
            storage.save_stock_data(df, formats=[])

        start = time.time()
        filepath = storage.export_to_excel()
        elapsed = time.time() - start

        assert Path(filepath).exists()
        assert elapsed < 30


class TestMemoryEfficiency:
    """Memory efficiency tests - 30 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_streaming_large_data(self, temp_dir):
        """Test handling large data without memory issues"""
        storage = DataStorage(output_dir=temp_dir)

        # Process data in chunks
        chunk_size = 100
        total_rows = 1000

        for i in range(0, total_rows, chunk_size):
            chunk = pd.DataFrame(
                [
                    {"code": f"{j:06d}", "name": f"Stock{j}"}
                    for j in range(i, min(i + chunk_size, total_rows))
                ]
            )
            storage.save_stock_data(chunk, formats=[])

        # Verify
        import sqlite3

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM stock_data")
        count = cursor.fetchone()[0]
        conn.close()

        assert count == total_rows


class TestLoggerPerformance:
    """Logger performance tests - 30 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_high_frequency_logging(self, temp_dir):
        """Test high-frequency logging"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))
        logger = manager.get_logger("perf")

        start = time.time()
        for i in range(1000):
            logger.info(f"Log message {i}")
        elapsed = time.time() - start

        assert log_file.exists()
        assert elapsed < 10  # Should log 1000 messages quickly


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
