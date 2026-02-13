#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时调度功能测试
"""

import os
import sys
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

# Mock schedule模块 for testing
sys.modules["schedule"] = MagicMock()

from core.scheduler import TaskScheduler, ScheduleManager


class TestTaskScheduler:
    """Test TaskScheduler class"""

    @pytest.fixture
    def scheduler(self):
        config = {"system": {"log_level": "INFO"}}
        return TaskScheduler(config)

    def test_scheduler_init(self, scheduler):
        """Test scheduler initialization"""
        assert scheduler is not None
        assert scheduler.running is False
        assert len(scheduler.jobs) == 0

    def test_add_job(self, scheduler):
        """Test adding a job"""
        mock_func = Mock()
        job = scheduler.add_job(mock_func, "15:30", "test_job")

        # Should have added a job
        assert len(scheduler.jobs) == 1

    def test_list_jobs_empty(self, scheduler):
        """Test listing jobs when empty"""
        jobs = scheduler.list_jobs()
        assert jobs == []

    def test_start_stop(self, scheduler):
        """Test starting and stopping scheduler"""
        scheduler.start()
        assert scheduler.running is True

        scheduler.stop()
        assert scheduler.running is False


class TestScheduleManager:
    """Test ScheduleManager class"""

    @pytest.fixture
    def mock_crawler_manager(self):
        manager = Mock()
        manager.run_financial = Mock(return_value=True)
        manager.run_ecommerce = Mock(return_value=True)
        manager.run_social = Mock(return_value=True)
        return manager

    @pytest.fixture
    def config(self):
        return {
            "system": {"log_level": "INFO"},
            "financial": {"enabled": True},
            "ecommerce": {"enabled": True},
            "social": {"enabled": True},
            "schedule": {
                "enabled": True,
                "financial_time": "15:30",
                "ecommerce_time": "09:00",
                "social_time": "12:00",
                "daily_report": True,
                "report_time": "18:00",
            },
        }

    def test_schedule_manager_init(self, config, mock_crawler_manager):
        """Test ScheduleManager initialization"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)
        assert schedule_mgr is not None
        assert schedule_mgr.config == config

    def test_setup_scheduled_tasks(self, config, mock_crawler_manager):
        """Test setting up scheduled tasks"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        # Mock the scheduler
        schedule_mgr.scheduler = Mock()
        schedule_mgr.scheduler.add_crawler_job = Mock()
        schedule_mgr.scheduler.add_job = Mock()

        schedule_mgr.setup_scheduled_tasks()

        # Should have set up 4 jobs (3 crawlers + 1 report)
        assert schedule_mgr.scheduler.add_crawler_job.call_count == 3
        assert schedule_mgr.scheduler.add_job.call_count == 1

    def test_run_now_financial(self, config, mock_crawler_manager):
        """Test run_now for financial crawler"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        result = schedule_mgr.run_now("financial")

        assert result is True
        mock_crawler_manager.run_financial.assert_called_once()

    def test_run_now_ecommerce(self, config, mock_crawler_manager):
        """Test run_now for ecommerce crawler"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        result = schedule_mgr.run_now("ecommerce")

        assert result is True
        mock_crawler_manager.run_ecommerce.assert_called_once()

    def test_run_now_social(self, config, mock_crawler_manager):
        """Test run_now for social crawler"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        result = schedule_mgr.run_now("social")

        assert result is True
        mock_crawler_manager.run_social.assert_called_once()

    def test_run_now_all(self, config, mock_crawler_manager):
        """Test run_now for all crawlers"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        result = schedule_mgr.run_now("all")

        assert result is not None
        mock_crawler_manager.run_all.assert_called_once()

    def test_run_now_invalid(self, config, mock_crawler_manager):
        """Test run_now with invalid crawler type"""
        schedule_mgr = ScheduleManager(config, mock_crawler_manager)

        result = schedule_mgr.run_now("invalid")

        assert result is False


class TestIntegration:
    """Integration tests"""

    def test_scheduler_with_crawler(self):
        """Test scheduler integration with crawler manager"""
        from main import CrawlerManager

        config = {
            "system": {"output_dir": tempfile.mkdtemp()},
            "financial": {"enabled": True, "stock_codes": ["000001"]},
            "schedule": {
                "enabled": False,  # Don't actually start scheduler
                "financial_time": "15:30",
            },
        }

        crawler_mgr = CrawlerManager.__new__(CrawlerManager)
        crawler_mgr.config = config
        crawler_mgr.storage = Mock()

        schedule_mgr = ScheduleManager(config, crawler_mgr)
        assert schedule_mgr is not None

        # Cleanup
        if Path(config["system"]["output_dir"]).exists():
            shutil.rmtree(config["system"]["output_dir"])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
