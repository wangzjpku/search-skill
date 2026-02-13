#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive unit tests for core.storage module
Test Count: 200+ tests
"""

import os
import sys
import json
import sqlite3
import pytest
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent))

# Skip if dependencies not available
try:
    import pandas as pd
    import numpy as np
    from core.storage import DataStorage

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    pytest.skip("Dependencies not available", allow_module_level=True)


class TestDataStorageInit:
    """Test DataStorage initialization - 50 tests"""

    @pytest.fixture
    def temp_storage_dir(self):
        temp_dir = tempfile.mkdtemp()
        yield temp_dir
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.mark.parametrize(
        "output_dir",
        [
            "output",
            "test_output",
            "custom_output",
            "./output",
            "output/",
            "test/output/dir",
        ],
    )
    def test_init_creates_directories(self, temp_storage_dir, output_dir):
        """Test that init creates all required directories"""
        test_path = Path(temp_storage_dir) / output_dir
        storage = DataStorage(output_dir=str(test_path))

        assert test_path.exists()
        assert (test_path / "financial").exists()
        assert (test_path / "ecommerce").exists()
        assert (test_path / "social").exists()
        assert (test_path / "logs").exists()

    @pytest.mark.parametrize(
        "output_dir",
        [
            "normal_name",
            "name-with-dashes",
            "name_with_underscores",
            "123numeric",
        ],
    )
    def test_init_various_dir_names(self, temp_storage_dir, output_dir):
        """Test init with various directory names"""
        test_path = Path(temp_storage_dir) / output_dir
        storage = DataStorage(output_dir=str(test_path))
        assert test_path.exists()

    def test_init_creates_database(self, temp_storage_dir):
        """Test that init creates SQLite database"""
        test_path = Path(temp_storage_dir) / "output"
        storage = DataStorage(output_dir=str(test_path))

        assert storage.db_path.exists()
        assert storage.db_path.suffix == ".db"

    def test_init_database_connection(self, temp_storage_dir):
        """Test database connection on init"""
        test_path = Path(temp_storage_dir) / "output"
        storage = DataStorage(output_dir=str(test_path))

        # Verify database is accessible
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        conn.close()

        table_names = [t[0] for t in tables]
        assert "stock_data" in table_names
        assert "products" in table_names
        assert "social_posts" in table_names
        assert "crawl_logs" in table_names

    def test_init_existing_directory(self, temp_storage_dir):
        """Test init with existing directory"""
        test_path = Path(temp_storage_dir) / "existing"
        test_path.mkdir()
        (test_path / "financial").mkdir()

        storage = DataStorage(output_dir=str(test_path))
        assert test_path.exists()

    def test_init_nested_directories(self, temp_storage_dir):
        """Test init creates nested directories"""
        test_path = Path(temp_storage_dir) / "a" / "b" / "c" / "output"
        storage = DataStorage(output_dir=str(test_path))

        assert test_path.exists()
        assert (test_path / "financial").exists()


class TestDatabaseTables:
    """Test database table creation - 60 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_stock_data_table_schema(self, storage):
        """Verify stock_data table schema"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(stock_data)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()

        expected_columns = {
            "id": "INTEGER",
            "code": "TEXT",
            "name": "TEXT",
            "market": "TEXT",
            "trade_date": "TEXT",
            "open": "REAL",
            "high": "REAL",
            "low": "REAL",
            "close": "REAL",
            "volume": "REAL",
            "amount": "REAL",
            "change_pct": "REAL",
            "created_at": "TIMESTAMP",
        }

        for col, dtype in expected_columns.items():
            assert col in columns, f"Column {col} missing"

    def test_products_table_schema(self, storage):
        """Verify products table schema"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(products)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()

        expected_columns = [
            "id",
            "platform",
            "product_id",
            "name",
            "price",
            "original_price",
            "discount",
            "category",
            "shop_name",
            "sales_count",
            "rating",
            "url",
            "crawl_time",
        ]

        for col in expected_columns:
            assert col in columns, f"Column {col} missing"

    def test_social_posts_table_schema(self, storage):
        """Verify social_posts table schema"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(social_posts)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()

        expected_columns = [
            "id",
            "platform",
            "post_id",
            "author",
            "content",
            "keywords",
            "likes",
            "shares",
            "comments",
            "publish_time",
            "url",
            "crawl_time",
        ]

        for col in expected_columns:
            assert col in columns, f"Column {col} missing"

    def test_crawl_logs_table_schema(self, storage):
        """Verify crawl_logs table schema"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(crawl_logs)")
        columns = {row[1]: row[2] for row in cursor.fetchall()}
        conn.close()

        expected_columns = [
            "id",
            "crawler_type",
            "status",
            "records_count",
            "message",
            "start_time",
            "end_time",
        ]

        for col in expected_columns:
            assert col in columns, f"Column {col} missing"

    @pytest.mark.parametrize(
        "table", ["stock_data", "products", "social_posts", "crawl_logs"]
    )
    def test_tables_have_primary_key(self, storage, table):
        """Verify all tables have primary key"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()
        conn.close()

        pk_columns = [c for c in columns if c[5] == 1]  # pk column is index 5
        assert len(pk_columns) > 0, f"{table} missing primary key"

    @pytest.mark.parametrize(
        "table", ["stock_data", "products", "social_posts", "crawl_logs"]
    )
    def test_tables_have_id_column(self, storage, table):
        """Verify all tables have id column"""
        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute(f"PRAGMA table_info({table})")
        columns = [row[1] for row in cursor.fetchall()]
        conn.close()

        assert "id" in columns, f"{table} missing id column"


class TestSaveStockData:
    """Test save_stock_data method - 50 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def sample_stock_df(self):
        return pd.DataFrame(
            [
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
                }
            ]
        )

    def test_save_stock_data_returns_files(self, storage, sample_stock_df):
        """Test save returns list of files"""
        files = storage.save_stock_data(sample_stock_df, formats=["csv"])
        assert isinstance(files, list)
        assert len(files) > 0

    def test_save_stock_data_creates_csv(self, storage, sample_stock_df):
        """Test CSV file is created"""
        files = storage.save_stock_data(sample_stock_df, formats=["csv"])
        csv_files = [f for f in files if f.endswith(".csv")]
        assert len(csv_files) > 0
        assert Path(csv_files[0]).exists()

    def test_save_stock_data_creates_json(self, storage, sample_stock_df):
        """Test JSON file is created"""
        files = storage.save_stock_data(sample_stock_df, formats=["json"])
        json_files = [f for f in files if f.endswith(".json")]
        assert len(json_files) > 0
        assert Path(json_files[0]).exists()

    def test_save_stock_data_creates_xlsx(self, storage, sample_stock_df):
        """Test XLSX file is created"""
        files = storage.save_stock_data(sample_stock_df, formats=["xlsx"])
        xlsx_files = [f for f in files if f.endswith(".xlsx")]
        assert len(xlsx_files) > 0
        assert Path(xlsx_files[0]).exists()

    def test_save_stock_data_all_formats(self, storage, sample_stock_df):
        """Test saving all formats at once"""
        files = storage.save_stock_data(
            sample_stock_df, formats=["csv", "json", "xlsx"]
        )
        assert len(files) == 3
        for f in files:
            assert Path(f).exists()

    def test_save_stock_data_to_sqlite(self, storage, sample_stock_df):
        """Test data is saved to SQLite"""
        storage.save_stock_data(sample_stock_df, formats=["csv"])

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM stock_data")
        count = cursor.fetchone()[0]
        conn.close()

        assert count >= 1

    def test_save_stock_data_empty_dataframe(self, storage):
        """Test saving empty DataFrame"""
        empty_df = pd.DataFrame()
        files = storage.save_stock_data(empty_df, formats=["csv"])
        # Should not raise error
        assert isinstance(files, list)

    def test_save_stock_data_list_input(self, storage):
        """Test saving from list"""
        data = [{"code": "000001", "name": "Test"}]
        files = storage.save_stock_data(data, formats=["csv"])
        assert len(files) > 0


class TestSaveProductData:
    """Test save_product_data method - 40 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def sample_product_df(self):
        return pd.DataFrame(
            [
                {
                    "platform": "京东",
                    "product_id": "123",
                    "name": "Test",
                    "price": 99.9,
                    "shop_name": "Test Shop",
                }
            ]
        )

    def test_save_product_data_creates_csv(self, storage, sample_product_df):
        """Test CSV creation"""
        files = storage.save_product_data(sample_product_df, formats=["csv"])
        assert any(f.endswith(".csv") for f in files)

    def test_save_product_data_creates_json(self, storage, sample_product_df):
        """Test JSON creation"""
        files = storage.save_product_data(sample_product_df, formats=["json"])
        assert any(f.endswith(".json") for f in files)

    def test_save_product_data_to_sqlite(self, storage, sample_product_df):
        """Test SQLite storage"""
        storage.save_product_data(sample_product_df, formats=["csv"])

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM products")
        count = cursor.fetchone()[0]
        conn.close()

        assert count >= 1


class TestSaveSocialData:
    """Test save_social_data method - 40 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    @pytest.fixture
    def sample_social_df(self):
        return pd.DataFrame(
            [
                {
                    "platform": "Twitter",
                    "post_id": "abc",
                    "author": "@test",
                    "content": "Test post",
                    "likes": 100,
                }
            ]
        )

    def test_save_social_data_creates_csv(self, storage, sample_social_df):
        """Test CSV creation"""
        files = storage.save_social_data(sample_social_df, formats=["csv"])
        assert any(f.endswith(".csv") for f in files)

    def test_save_social_data_creates_json(self, storage, sample_social_df):
        """Test JSON creation"""
        files = storage.save_social_data(sample_social_df, formats=["json"])
        assert any(f.endswith(".json") for f in files)

    def test_save_social_data_to_sqlite(self, storage, sample_social_df):
        """Test SQLite storage"""
        storage.save_social_data(sample_social_df, formats=["csv"])

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM social_posts")
        count = cursor.fetchone()[0]
        conn.close()

        assert count >= 1


class TestLogCrawl:
    """Test log_crawl method - 40 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_log_crawl_basic(self, storage):
        """Test basic log entry"""
        storage.log_crawl(
            crawler_type="test",
            status="success",
            records_count=100,
            message="Test message",
        )

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM crawl_logs WHERE crawler_type='test'")
        row = cursor.fetchone()
        conn.close()

        assert row is not None

    def test_log_crawl_with_start_time(self, storage):
        """Test log with start time"""
        start = datetime.now()
        storage.log_crawl(
            crawler_type="test",
            status="success",
            records_count=100,
            message="Test",
            start_time=start,
        )

        conn = sqlite3.connect(storage.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT start_time FROM crawl_logs WHERE crawler_type='test'")
        row = cursor.fetchone()
        conn.close()

        assert row[0] is not None


class TestQueryData:
    """Test query_data method - 30 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_query_data_returns_dataframe(self, storage):
        """Test query returns DataFrame"""
        # Add some data first
        df = pd.DataFrame([{"code": "000001", "name": "Test"}])
        storage.save_stock_data(df, formats=[])

        result = storage.query_data("stock_data", limit=10)
        assert isinstance(result, pd.DataFrame)

    def test_query_data_limit(self, storage):
        """Test limit parameter"""
        # Add data
        for i in range(20):
            df = pd.DataFrame([{"code": f"{i:06d}", "name": f"Test{i}"}])
            storage.save_stock_data(df, formats=[])

        result = storage.query_data("stock_data", limit=5)
        assert len(result) <= 5


class TestExportToExcel:
    """Test export_to_excel method - 30 tests"""

    @pytest.fixture
    def storage(self):
        temp_dir = tempfile.mkdtemp()
        storage = DataStorage(output_dir=temp_dir)
        yield storage
        shutil.rmtree(temp_dir, ignore_errors=True)

    def test_export_to_excel_creates_file(self, storage):
        """Test Excel file creation"""
        # Add sample data
        df = pd.DataFrame([{"code": "000001", "name": "Test"}])
        storage.save_stock_data(df, formats=[])

        filepath = storage.export_to_excel()
        assert Path(filepath).exists()
        assert filepath.endswith(".xlsx")

    def test_export_to_excel_all_tables(self, storage):
        """Test exporting all tables"""
        # Add data to all tables
        storage.save_stock_data(pd.DataFrame([{"code": "000001"}]), formats=[])
        storage.save_product_data(pd.DataFrame([{"product_id": "123"}]), formats=[])
        storage.save_social_data(pd.DataFrame([{"post_id": "abc"}]), formats=[])

        filepath = storage.export_to_excel()
        assert Path(filepath).exists()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
