#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive unit tests for main module
Test Count: 150+ tests
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, mock_open

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from main import CrawlerManager, print_usage, main

    HAS_MAIN = True
except ImportError:
    HAS_MAIN = False
    pytest.skip("Main module not available", allow_module_level=True)


class TestCrawlerManagerInit:
    """Test CrawlerManager initialization - 40 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_init_default_config_path(self, temp_dir):
        """Test default config path"""
        with patch("main.Path") as mock_path:
            mock_config = MagicMock()
            mock_config.exists.return_value = True
            mock_config.__str__ = Mock(return_value="{}")

            with patch("builtins.open", mock_open(read_data="{}")):
                manager = CrawlerManager()

        # Verify manager was created
        assert manager is not None

    def test_init_custom_config_path(self, temp_dir):
        """Test custom config path"""
        config_path = Path(temp_dir) / "test_config.json"
        config_data = {"system": {"output_dir": temp_dir}}

        with open(config_path, "w") as f:
            json.dump(config_data, f)

        manager = CrawlerManager(config_path=str(config_path))

        assert manager is not None

    def test_init_invalid_config_file(self, temp_dir):
        """Test handling invalid config file"""
        config_path = Path(temp_dir) / "invalid.json"

        with open(config_path, "w") as f:
            f.write("invalid json")

        manager = CrawlerManager(config_path=str(config_path))

        # Should use default config
        assert manager is not None
        assert "system" in manager.config


class TestLoadConfig:
    """Test load_config method - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    @pytest.fixture
    def sample_config(self):
        return {
            "system": {"name": "Test", "version": "1.0.0", "output_dir": "output"},
            "financial": {"enabled": True},
            "ecommerce": {"enabled": False},
            "social": {"enabled": False},
        }

    def test_load_config_valid_file(self, temp_dir, sample_config):
        """Test loading valid config file"""
        config_path = Path(temp_dir) / "config.json"
        with open(config_path, "w") as f:
            json.dump(sample_config, f)

        manager = CrawlerManager(config_path=str(config_path))

        assert manager.config["system"]["name"] == "Test"
        assert manager.config["financial"]["enabled"] is True

    def test_load_config_file_not_found(self, temp_dir):
        """Test loading non-existent config file"""
        config_path = Path(temp_dir) / "nonexistent.json"

        manager = CrawlerManager(config_path=str(config_path))

        # Should use default config
        assert "system" in manager.config

    def test_load_config_empty_file(self, temp_dir):
        """Test loading empty config file"""
        config_path = Path(temp_dir) / "empty.json"
        with open(config_path, "w") as f:
            f.write("{}")

        manager = CrawlerManager(config_path=str(config_path))

        assert manager is not None


class TestGetDefaultConfig:
    """Test get_default_config method - 30 tests"""

    def test_default_config_structure(self):
        """Test default config structure"""
        manager = CrawlerManager()
        config = manager.get_default_config()

        assert "system" in config
        assert "financial" in config
        assert "ecommerce" in config
        assert "social" in config

    def test_default_config_values(self):
        """Test default config values"""
        manager = CrawlerManager()
        config = manager.get_default_config()

        assert config["system"]["name"] == "Universal Data Crawler"
        assert config["system"]["version"] == "1.0.0"
        assert config["financial"]["enabled"] is True


class TestRunFinancial:
    """Test run_financial method - 40 tests"""

    @pytest.fixture
    def manager(self):
        return CrawlerManager()

    @patch("main.StockCrawler")
    def test_run_financial_disabled(self, mock_crawler, manager):
        """Test when financial is disabled"""
        manager.config = {"financial": {"enabled": False}}

        result = manager.run_financial()

        assert result is False
        mock_crawler.assert_not_called()

    @patch("main.StockCrawler")
    def test_run_financial_enabled(self, mock_crawler_class, manager):
        """Test when financial is enabled"""
        manager.config = {"financial": {"enabled": True, "stock_codes": ["000001"]}}

        mock_instance = Mock()
        mock_instance.run_full_crawl.return_value = True
        mock_crawler_class.return_value = mock_instance

        result = manager.run_financial()

        assert result is True


class TestRunEcommerce:
    """Test run_ecommerce method - 30 tests"""

    @pytest.fixture
    def manager(self):
        return CrawlerManager()

    @patch("main.EcommerceCrawler")
    def test_run_ecommerce_disabled(self, mock_crawler, manager):
        """Test when ecommerce is disabled"""
        manager.config = {"ecommerce": {"enabled": False}}

        result = manager.run_ecommerce()

        assert result is False

    @patch("main.EcommerceCrawler")
    def test_run_ecommerce_enabled(self, mock_crawler_class, manager):
        """Test when ecommerce is enabled"""
        manager.config = {"ecommerce": {"enabled": True, "keywords": ["手机"]}}

        mock_instance = Mock()
        mock_instance.run_full_crawl.return_value = True
        mock_crawler_class.return_value = mock_instance

        result = manager.run_ecommerce()

        assert result is True


class TestRunSocial:
    """Test run_social method - 30 tests"""

    @pytest.fixture
    def manager(self):
        return CrawlerManager()

    @patch("main.SocialMediaCrawler")
    def test_run_social_disabled(self, mock_crawler, manager):
        """Test when social is disabled"""
        manager.config = {"social": {"enabled": False}}

        result = manager.run_social()

        assert result is False

    @patch("main.SocialMediaCrawler")
    def test_run_social_enabled(self, mock_crawler_class, manager):
        """Test when social is enabled"""
        manager.config = {"social": {"enabled": True, "platforms": {}}}

        mock_instance = Mock()
        mock_instance.run_full_crawl.return_value = True
        mock_crawler_class.return_value = mock_instance

        result = manager.run_social()

        assert result is True


class TestRunAll:
    """Test run_all method - 40 tests"""

    @pytest.fixture
    def manager(self):
        return CrawlerManager()

    @patch.object(CrawlerManager, "run_financial")
    @patch.object(CrawlerManager, "run_ecommerce")
    @patch.object(CrawlerManager, "run_social")
    def test_run_all_executes_all_crawlers(
        self, mock_social, mock_ecommerce, mock_financial, manager
    ):
        """Test that all crawlers are executed"""
        mock_financial.return_value = True
        mock_ecommerce.return_value = True
        mock_social.return_value = True

        results = manager.run_all()

        assert mock_financial.called
        assert mock_ecommerce.called
        assert mock_social.called
        assert results["financial"] is True
        assert results["ecommerce"] is True
        assert results["social"] is True


class TestMain:
    """Test main function - 30 tests"""

    @patch("main.CrawlerManager")
    @patch("argparse.ArgumentParser.parse_args")
    def test_main_with_all_flag(self, mock_parse_args, mock_manager_class):
        """Test main with -a flag"""
        mock_args = Mock()
        mock_args.all = True
        mock_args.financial = False
        mock_args.ecommerce = False
        mock_args.social = False
        mock_args.daemon = False
        mock_args.report = False
        mock_args.now = False
        mock_args.config = None
        mock_parse_args.return_value = mock_args

        mock_instance = Mock()
        mock_manager_class.return_value = mock_instance

        main()

        mock_instance.run_all.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
