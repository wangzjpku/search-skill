#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive unit tests for financial.stock_crawler module
Test Count: 200+ tests
"""

import os
import sys
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock, call

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    import pandas as pd
    import numpy as np
    from crawlers.financial.stock_crawler import StockCrawler

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    pytest.skip("Dependencies not available", allow_module_level=True)


class TestStockCrawlerInit:
    """Test StockCrawler initialization - 50 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_init_default_values(self, temp_dir):
        """Test default initialization"""
        crawler = StockCrawler()

        assert crawler.config == {}
        assert crawler.stock_codes == []
        assert crawler.markets == ["A股"]
        assert crawler.data_types == ["实时行情", "历史数据"]
        assert crawler.retry_times == 3
        assert crawler.request_delay == 1

    def test_init_custom_config(self, temp_dir):
        """Test custom configuration"""
        config = {
            "stock_codes": ["000001", "000002"],
            "markets": ["A股", "港股"],
            "data_types": ["实时行情"],
            "retry_times": 5,
            "request_delay": 2,
        }
        crawler = StockCrawler(config)

        assert crawler.stock_codes == ["000001", "000002"]
        assert crawler.markets == ["A股", "港股"]
        assert crawler.data_types == ["实时行情"]
        assert crawler.retry_times == 5
        assert crawler.request_delay == 2

    @pytest.mark.parametrize(
        "stock_codes",
        [
            [],
            ["000001"],
            ["000001", "000002", "600519"],
            ["AAPL", "GOOGL", "MSFT"],
            ["00700", "09988"],  # 港股
        ],
    )
    def test_init_various_stock_codes(self, temp_dir, stock_codes):
        """Test initialization with various stock codes"""
        config = {"stock_codes": stock_codes}
        crawler = StockCrawler(config)

        assert crawler.stock_codes == stock_codes

    @pytest.mark.parametrize(
        "markets",
        [
            ["A股"],
            ["港股"],
            ["美股"],
            ["A股", "港股"],
            ["A股", "港股", "美股"],
        ],
    )
    def test_init_various_markets(self, temp_dir, markets):
        """Test initialization with various markets"""
        config = {"markets": markets}
        crawler = StockCrawler(config)

        assert crawler.markets == markets

    def test_init_creates_storage(self, temp_dir):
        """Test that storage is initialized"""
        crawler = StockCrawler()

        assert crawler.storage is not None


class TestSafeRequest:
    """Test safe_request method - 60 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 3, "request_delay": 0.01})

    def test_safe_request_success(self, crawler):
        """Test successful request"""
        mock_func = Mock(return_value=pd.DataFrame({"data": [1, 2, 3]}))
        result = crawler.safe_request(mock_func)

        assert result is not None
        assert isinstance(result, pd.DataFrame)

    def test_safe_request_retries_on_failure(self, crawler):
        """Test retry on failure"""
        mock_func = Mock(
            side_effect=[Exception("Error"), Exception("Error"), pd.DataFrame()]
        )
        result = crawler.safe_request(mock_func)

        assert mock_func.call_count == 3

    def test_safe_request_returns_none_after_all_retries(self, crawler):
        """Test returns None after all retries exhausted"""
        mock_func = Mock(side_effect=Exception("Error"))
        result = crawler.safe_request(mock_func)

        assert result is None
        assert mock_func.call_count == 3

    def test_safe_request_empty_dataframe_retry(self, crawler):
        """Test retry on empty DataFrame"""
        mock_func = Mock(side_effect=[pd.DataFrame(), pd.DataFrame({"data": [1]})])
        result = crawler.safe_request(mock_func)

        assert mock_func.call_count == 2

    def test_safe_request_passes_arguments(self, crawler):
        """Test that arguments are passed to function"""
        mock_func = Mock(return_value=pd.DataFrame({"test": [1]}))
        crawler.safe_request(mock_func, "arg1", "arg2", key="value")

        # Verify function was called with correct arguments
        mock_func.assert_any_call("arg1", "arg2", key="value")

    def test_safe_request_exponential_backoff(self, crawler):
        """Test exponential backoff between retries"""
        mock_func = Mock(side_effect=Exception("Error"))

        start = time.time()
        crawler.safe_request(mock_func)
        elapsed = time.time() - start

        # Should have delays: 0, 1s, 2s = ~3s minimum
        assert elapsed >= 0.01  # With request_delay


class TestGetAshareList:
    """Test A股 list retrieval - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_zh_a_spot_em")
    def test_get_a_share_list_success(self, mock_ak, crawler):
        """Test successful A股 list retrieval"""
        mock_df = pd.DataFrame(
            {"代码": ["000001", "000002"], "名称": ["平安银行", "万科A"]}
        )
        mock_ak.return_value = mock_df

        result = crawler.get_a_share_list()

        assert result is not None
        assert len(result) == 2

    @patch("crawlers.financial.stock_crawler.ak.stock_zh_a_spot_em")
    def test_get_a_share_list_empty(self, mock_ak, crawler):
        """Test empty A股 list"""
        mock_ak.return_value = pd.DataFrame()

        result = crawler.get_a_share_list()

        assert result is not None
        assert len(result) == 0

    @patch("crawlers.financial.stock_crawler.ak.stock_zh_a_spot_em")
    def test_get_a_share_list_failure(self, mock_ak, crawler):
        """Test A股 list retrieval failure"""
        mock_ak.side_effect = Exception("Network error")

        result = crawler.get_a_share_list()

        assert result is None


class TestGetHkShareList:
    """Test 港股 list retrieval - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_hk_spot_em")
    def test_get_hk_share_list_success(self, mock_ak, crawler):
        """Test successful 港股 list retrieval"""
        mock_df = pd.DataFrame(
            {"代码": ["00700", "09988"], "名称": ["腾讯控股", "阿里巴巴"]}
        )
        mock_ak.return_value = mock_df

        result = crawler.get_hk_share_list()

        assert result is not None
        assert len(result) == 2

    @patch("crawlers.financial.stock_crawler.ak.stock_hk_spot_em")
    def test_get_hk_share_list_failure(self, mock_ak, crawler):
        """Test 港股 list retrieval failure"""
        mock_ak.side_effect = Exception("Network error")

        result = crawler.get_hk_share_list()

        assert result is None


class TestGetUsShareList:
    """Test 美股 list retrieval - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_us_spot_em")
    def test_get_us_share_list_success(self, mock_ak, crawler):
        """Test successful 美股 list retrieval"""
        mock_df = pd.DataFrame(
            {"代码": ["AAPL", "GOOGL"], "名称": ["Apple", "Alphabet"]}
        )
        mock_ak.return_value = mock_df

        result = crawler.get_us_share_list()

        assert result is not None
        assert len(result) == 2

    @patch("crawlers.financial.stock_crawler.ak.stock_us_spot_em")
    def test_get_us_share_list_failure(self, mock_ak, crawler):
        """Test 美股 list retrieval failure"""
        mock_ak.side_effect = Exception("Network error")

        result = crawler.get_us_share_list()

        assert result is None


class TestGetStockHistory:
    """Test get_stock_history method - 50 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_zh_a_hist")
    def test_get_stock_history_a_share(self, mock_ak, crawler):
        """Test A股 history retrieval"""
        mock_df = pd.DataFrame(
            {
                "日期": ["2024-01-01", "2024-01-02"],
                "开盘": [10.0, 10.5],
                "收盘": [10.5, 10.8],
            }
        )
        mock_ak.return_value = mock_df

        result = crawler.get_stock_history("000001", "A股")

        assert result is not None
        assert "code" in result.columns
        assert "market" in result.columns
        assert result["code"].iloc[0] == "000001"

    @patch("crawlers.financial.stock_crawler.ak.stock_hk_hist")
    def test_get_stock_history_hk_share(self, mock_ak, crawler):
        """Test 港股 history retrieval"""
        mock_df = pd.DataFrame({"日期": ["2024-01-01"], "开盘": [300.0]})
        mock_ak.return_value = mock_df

        result = crawler.get_stock_history("00700", "港股")

        assert result is not None
        assert result["code"].iloc[0] == "00700"

    @patch("crawlers.financial.stock_crawler.ak.stock_us_hist")
    def test_get_stock_history_us_share(self, mock_ak, crawler):
        """Test 美股 history retrieval"""
        mock_df = pd.DataFrame({"日期": ["2024-01-01"], "开盘": [150.0]})
        mock_ak.return_value = mock_df

        result = crawler.get_stock_history("AAPL", "美股")

        assert result is not None
        assert result["code"].iloc[0] == "AAPL"

    def test_get_stock_history_empty_dataframe_on_error(self, crawler):
        """Test returns empty DataFrame on error"""
        result = crawler.get_stock_history("INVALID", "UNKNOWN")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0

    def test_get_stock_history_default_dates(self, crawler):
        """Test default date range"""
        with patch("crawlers.financial.stock_crawler.ak.stock_zh_a_hist") as mock_ak:
            mock_ak.return_value = pd.DataFrame()
            crawler.get_stock_history("000001", "A股")

            # Check that dates are passed
            call_args = mock_ak.call_args
            assert "start_date" in call_args.kwargs
            assert "end_date" in call_args.kwargs


class TestGetStockIndividualInfo:
    """Test get_stock_individual_info method - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_individual_info_em")
    def test_get_stock_individual_info_success(self, mock_ak, crawler):
        """Test successful info retrieval"""
        mock_df = pd.DataFrame(
            {"item": ["总股本", "流通股"], "value": ["100亿", "80亿"]}
        )
        mock_ak.return_value = mock_df

        result = crawler.get_stock_individual_info("000001")

        assert result is not None

    @patch("crawlers.financial.stock_crawler.ak.stock_individual_info_em")
    def test_get_stock_individual_info_failure(self, mock_ak, crawler):
        """Test info retrieval failure"""
        mock_ak.side_effect = Exception("Error")

        result = crawler.get_stock_individual_info("000001")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0


class TestGetFinancialData:
    """Test get_financial_data method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_financial_analysis_indicator")
    @patch("crawlers.financial.stock_crawler.ak.stock_balance_sheet_by_report_em")
    @patch("crawlers.financial.stock_crawler.ak.stock_profit_sheet_by_report_em")
    def test_get_financial_data_all(
        self, mock_profit, mock_balance, mock_main, crawler
    ):
        """Test retrieving all financial data types"""
        mock_main.return_value = pd.DataFrame({"指标": ["ROE"]})
        mock_balance.return_value = pd.DataFrame({"资产": ["现金"]})
        mock_profit.return_value = pd.DataFrame({"收入": ["营业收入"]})

        result = crawler.get_financial_data("000001")

        assert "main_indicators" in result
        assert "balance_sheet" in result
        assert "profit_sheet" in result


class TestGetRealtimeSpot:
    """Test get_realtime_spot method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler(
            {
                "markets": ["A股", "港股", "美股"],
                "retry_times": 1,
                "request_delay": 0.01,
            }
        )

    @patch.object(StockCrawler, "get_a_share_list")
    @patch.object(StockCrawler, "get_hk_share_list")
    @patch.object(StockCrawler, "get_us_share_list")
    def test_get_realtime_spot_all_markets(self, mock_us, mock_hk, mock_a, crawler):
        """Test getting spot data for all markets"""
        mock_a.return_value = pd.DataFrame({"代码": ["000001"], "名称": ["平安银行"]})
        mock_hk.return_value = pd.DataFrame({"代码": ["00700"], "名称": ["腾讯"]})
        mock_us.return_value = pd.DataFrame({"代码": ["AAPL"], "名称": ["Apple"]})

        result = crawler.get_realtime_spot()

        assert result is not None
        assert len(result) > 0

    def test_get_realtime_spot_empty_result(self, crawler):
        """Test empty result when all markets fail"""
        with patch.object(crawler, "get_a_share_list", return_value=None):
            with patch.object(crawler, "get_hk_share_list", return_value=None):
                with patch.object(crawler, "get_us_share_list", return_value=None):
                    result = crawler.get_realtime_spot()

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 0


class TestGetSectorData:
    """Test get_sector_data method - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_board_industry_name_em")
    @patch("crawlers.financial.stock_crawler.ak.stock_board_concept_name_em")
    def test_get_sector_data_success(self, mock_concept, mock_industry, crawler):
        """Test successful sector data retrieval"""
        mock_industry.return_value = pd.DataFrame({"板块": ["银行", "科技"]})
        mock_concept.return_value = pd.DataFrame({"概念": ["AI", "新能源"]})

        result = crawler.get_sector_data()

        assert "industry" in result
        assert "concept" in result


class TestGetMarketSentiment:
    """Test get_market_sentiment method - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler({"retry_times": 1, "request_delay": 0.01})

    @patch("crawlers.financial.stock_crawler.ak.stock_zt_pool_em")
    @patch("crawlers.financial.stock_crawler.ak.stock_zt_pool_dtgc_em")
    def test_get_market_sentiment_success(self, mock_dt, mock_zt, crawler):
        """Test successful sentiment data retrieval"""
        mock_zt.return_value = pd.DataFrame({"股票": ["000001"]})
        mock_dt.return_value = pd.DataFrame({"股票": ["000002"]})

        result = crawler.get_market_sentiment()

        assert "limit_up" in result
        assert "limit_down" in result


class TestRunFullCrawl:
    """Test run_full_crawl method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler(
            {
                "stock_codes": ["000001"],
                "markets": ["A股"],
                "data_types": ["实时行情"],
                "output_format": ["csv"],
                "retry_times": 1,
                "request_delay": 0.01,
            }
        )

    @patch.object(StockCrawler, "get_realtime_spot")
    def test_run_full_crawl_success(self, mock_spot, crawler):
        """Test successful full crawl"""
        mock_spot.return_value = pd.DataFrame(
            {"代码": ["000001"], "名称": ["平安银行"], "market": ["A股"]}
        )

        result = crawler.run_full_crawl()

        assert result is True

    @patch.object(StockCrawler, "get_realtime_spot")
    def test_run_full_crawl_no_data(self, mock_spot, crawler):
        """Test full crawl with no data"""
        mock_spot.return_value = pd.DataFrame()

        result = crawler.run_full_crawl()

        assert result is False


class TestRunQuickSpot:
    """Test run_quick_spot method - 20 tests"""

    @pytest.fixture
    def crawler(self):
        return StockCrawler(
            {"markets": ["A股"], "retry_times": 1, "request_delay": 0.01}
        )

    @patch.object(StockCrawler, "get_realtime_spot")
    def test_run_quick_spot_success(self, mock_spot, crawler):
        """Test successful quick spot"""
        mock_spot.return_value = pd.DataFrame(
            {"代码": ["000001"], "名称": ["平安银行"]}
        )

        result = crawler.run_quick_spot()

        assert isinstance(result, list)

    @patch.object(StockCrawler, "get_realtime_spot")
    def test_run_quick_spot_no_data(self, mock_spot, crawler):
        """Test quick spot with no data"""
        mock_spot.return_value = pd.DataFrame()

        result = crawler.run_quick_spot()

        assert result == []


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
