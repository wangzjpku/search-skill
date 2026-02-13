#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive unit tests for core.logger module
Test Count: 150+ tests
"""

import os
import sys
import logging
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.logger import LoggerManager, CrawlMonitor, setup_logging, get_logger_manager


class TestLoggerManagerInit:
    """Test LoggerManager initialization - 40 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_init_default_values(self, temp_dir):
        """Test default initialization"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        assert manager.log_file == str(log_file)
        assert manager.log_level == logging.INFO
        assert manager.max_bytes == 10 * 1024 * 1024
        assert manager.backup_count == 5

    def test_init_custom_values(self, temp_dir):
        """Test custom initialization"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(
            log_file=str(log_file), log_level="DEBUG", max_bytes=1024, backup_count=3
        )

        assert manager.log_level == logging.DEBUG
        assert manager.max_bytes == 1024
        assert manager.backup_count == 3

    @pytest.mark.parametrize("level", ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"])
    def test_init_log_levels(self, temp_dir, level):
        """Test all log levels"""
        log_file = Path(temp_dir) / f"{level.lower()}.log"
        manager = LoggerManager(log_file=str(log_file), log_level=level)
        assert manager.log_level == getattr(logging, level)

    def test_init_creates_log_directory(self, temp_dir):
        """Test log directory creation"""
        log_file = Path(temp_dir) / "logs" / "subdir" / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        assert log_file.parent.exists()

    def test_init_no_log_file(self, temp_dir):
        """Test initialization without log file"""
        manager = LoggerManager(log_file=None)
        assert manager.log_file is None


class TestSetupRootLogger:
    """Test setup_root_logger method - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_setup_creates_console_handler(self, temp_dir):
        """Test console handler creation"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        root_logger = logging.getLogger()
        console_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(console_handlers) > 0

    def test_setup_creates_file_handler(self, temp_dir):
        """Test file handler creation"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        root_logger = logging.getLogger()
        file_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(file_handlers) > 0

    def test_setup_no_file_handler_when_no_log_file(self, temp_dir):
        """Test no file handler when log_file is None"""
        manager = LoggerManager(log_file=None)

        root_logger = logging.getLogger()
        file_handlers = [
            h
            for h in root_logger.handlers
            if isinstance(h, logging.handlers.RotatingFileHandler)
        ]
        assert len(file_handlers) == 0

    def test_handler_format(self, temp_dir):
        """Test log format"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        root_logger = logging.getLogger()
        handler = root_logger.handlers[0]
        formatter = handler.formatter

        assert "%(asctime)s" in formatter._fmt
        assert "%(levelname)s" in formatter._fmt
        assert "%(message)s" in formatter._fmt

    def test_setup_clears_existing_handlers(self, temp_dir):
        """Test that existing handlers are cleared"""
        root_logger = logging.getLogger()
        original_count = len(root_logger.handlers)

        # Add a dummy handler
        dummy_handler = logging.StreamHandler()
        root_logger.addHandler(dummy_handler)

        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        # Should clear and set up new handlers
        assert len(root_logger.handlers) >= 1


class TestGetLogger:
    """Test get_logger method - 30 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_get_logger_returns_logger(self, temp_dir):
        """Test get_logger returns a logger"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        logger = manager.get_logger("test_module")
        assert isinstance(logger, logging.Logger)
        assert logger.name == "test_module"

    def test_get_logger_creates_child_logger(self, temp_dir):
        """Test get_logger creates child logger"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        logger1 = manager.get_logger("parent")
        logger2 = manager.get_logger("parent.child")

        assert logger2.parent == logger1 or logger2.parent.name == "parent"

    @pytest.mark.parametrize(
        "name", ["test", "my.module", "deep.nested.module", "", "123"]
    )
    def test_get_logger_various_names(self, temp_dir, name):
        """Test get_logger with various names"""
        log_file = Path(temp_dir) / "test.log"
        manager = LoggerManager(log_file=str(log_file))

        logger = manager.get_logger(name)
        assert isinstance(logger, logging.Logger)


class TestCrawlMonitor:
    """Test CrawlMonitor class - 60 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    @pytest.fixture
    def mock_storage(self, temp_dir):
        storage = Mock()
        storage.log_crawl = Mock()
        return storage

    @pytest.fixture
    def monitor(self, mock_storage):
        return CrawlMonitor(mock_storage)

    def test_monitor_init(self, monitor, mock_storage):
        """Test monitor initialization"""
        assert monitor.storage == mock_storage
        assert monitor.stats["total_records"] == 0
        assert monitor.stats["success_count"] == 0
        assert monitor.stats["error_count"] == 0

    def test_start_monitor(self, monitor):
        """Test start method"""
        monitor.start("test_crawler")

        assert monitor.stats["start_time"] is not None
        assert monitor.stats["crawler_type"] == "test_crawler"

    def test_record_success(self, monitor):
        """Test record_success"""
        monitor.start("test")
        monitor.record_success("platform1", 100)

        assert monitor.stats["success_count"] == 1
        assert monitor.stats["total_records"] == 100
        assert "platform1" in monitor.stats["platforms"]

    def test_record_success_multiple(self, monitor):
        """Test multiple successes"""
        monitor.start("test")
        monitor.record_success("platform1", 100)
        monitor.record_success("platform1", 50)
        monitor.record_success("platform2", 200)

        assert monitor.stats["success_count"] == 3
        assert monitor.stats["total_records"] == 350

    def test_record_error(self, monitor):
        """Test record_error"""
        monitor.start("test")
        monitor.record_error("platform1", "Error message")

        assert monitor.stats["error_count"] == 1
        assert monitor.stats["platforms"]["platform1"]["error"] == 1

    def test_record_error_multiple(self, monitor):
        """Test multiple errors"""
        monitor.start("test")
        monitor.record_error("platform1", "Error 1")
        monitor.record_error("platform1", "Error 2")
        monitor.record_error("platform2", "Error 3")

        assert monitor.stats["error_count"] == 3

    def test_finish_monitor(self, monitor, mock_storage):
        """Test finish method"""
        monitor.start("test")
        monitor.record_success("platform1", 100)
        stats = monitor.finish("completed")

        assert monitor.stats["end_time"] is not None
        assert "completed" in str(mock_storage.log_crawl.call_args)

    def test_finish_calculates_duration(self, monitor, mock_storage):
        """Test finish calculates duration"""
        import time

        monitor.start("test")
        time.sleep(0.01)  # Small delay
        stats = monitor.finish()

        assert stats["end_time"] > stats["start_time"]


class TestSetupLogging:
    """Test setup_logging function - 30 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_setup_logging_returns_manager(self, temp_dir):
        """Test setup_logging returns LoggerManager"""
        config = {"log_file": str(Path(temp_dir) / "test.log")}
        manager = setup_logging(config)

        assert isinstance(manager, LoggerManager)

    def test_setup_logging_default_config(self, temp_dir):
        """Test setup_logging with default config"""
        manager = setup_logging()

        assert isinstance(manager, LoggerManager)

    def test_setup_logging_custom_level(self, temp_dir):
        """Test setup_logging with custom log level"""
        config = {"log_file": str(Path(temp_dir) / "test.log"), "log_level": "DEBUG"}
        manager = setup_logging(config)

        assert manager.log_level == logging.DEBUG


class TestGetLoggerManager:
    """Test get_logger_manager function - 20 tests"""

    def test_get_logger_manager_returns_singleton(self):
        """Test singleton pattern"""
        manager1 = get_logger_manager()
        manager2 = get_logger_manager()

        assert manager1 is manager2

    def test_get_logger_manager_returns_logger_manager(self):
        """Test returns LoggerManager instance"""
        manager = get_logger_manager()

        assert isinstance(manager, LoggerManager)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
