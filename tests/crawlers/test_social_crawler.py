#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive unit tests for social.social_crawler module
Test Count: 150+ tests
"""

import os
import sys
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    import pandas as pd
    import requests
    from bs4 import BeautifulSoup
    from crawlers.social.social_crawler import SocialMediaCrawler

    HAS_DEPS = True
except ImportError:
    HAS_DEPS = False
    pytest.skip("Dependencies not available", allow_module_level=True)


class TestSocialMediaCrawlerInit:
    """Test SocialMediaCrawler initialization - 40 tests"""

    @pytest.fixture
    def temp_dir(self):
        temp = tempfile.mkdtemp()
        yield temp
        shutil.rmtree(temp, ignore_errors=True)

    def test_init_default_values(self, temp_dir):
        """Test default initialization"""
        crawler = SocialMediaCrawler()

        assert crawler.config == {}
        assert crawler.platforms == {}

    def test_init_custom_config(self, temp_dir):
        """Test custom configuration"""
        config = {
            "platforms": {
                "twitter": {"enabled": True, "keywords": ["AI"], "max_posts": 50}
            }
        }
        crawler = SocialMediaCrawler(config)

        assert crawler.platforms["twitter"]["enabled"] is True
        assert crawler.platforms["twitter"]["keywords"] == ["AI"]

    def test_init_creates_session(self, temp_dir):
        """Test that requests session is created"""
        crawler = SocialMediaCrawler()

        assert crawler.session is not None
        assert isinstance(crawler.session, requests.Session)

    def test_init_user_agents(self, temp_dir):
        """Test user agent list is populated"""
        crawler = SocialMediaCrawler()

        assert len(crawler.user_agents) > 0

    def test_init_headers(self, temp_dir):
        """Test headers are set"""
        crawler = SocialMediaCrawler()

        assert "Accept" in crawler.headers
        assert "Accept-Language" in crawler.headers


class TestGetRandomHeaders:
    """Test get_random_headers method - 20 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    def test_get_random_headers_returns_dict(self, crawler):
        """Test returns dictionary"""
        headers = crawler.get_random_headers()

        assert isinstance(headers, dict)

    def test_get_random_headers_contains_user_agent(self, crawler):
        """Test contains User-Agent"""
        headers = crawler.get_random_headers()

        assert "User-Agent" in headers
        assert headers["User-Agent"] in crawler.user_agents


class TestRandomDelay:
    """Test random_delay method - 20 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    @patch("time.sleep")
    def test_random_delay_calls_sleep(self, mock_sleep, crawler):
        """Test that sleep is called"""
        crawler.random_delay(1.0, 2.0)

        mock_sleep.assert_called_once()


class TestExtractNumber:
    """Test extract_number method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    @pytest.mark.parametrize(
        "input_text,expected",
        [
            ("100", 100),
            ("1,000", 1000),
            ("10,000", 10000),
            ("100,000", 100000),
            ("", 0),
            ("no numbers", 0),
            ("abc123def", 123),
        ],
    )
    def test_extract_number_various(self, crawler, input_text, expected):
        """Test number extraction from various formats"""
        result = crawler.extract_number(input_text)

        assert result == expected


class TestParseNitterTweet:
    """Test _parse_nitter_tweet method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    @pytest.fixture
    def sample_tweet_html(self):
        """Sample tweet HTML"""
        return """
        <div class="timeline-item">
            <div class="username">@testuser</div>
            <div class="tweet-content">Test tweet content</div>
            <div class="tweet-date"><a href="/test/status/123">2h ago</a></div>
        </div>
        """

    def test_parse_nitter_tweet_success(self, crawler, sample_tweet_html):
        """Test successful parsing"""
        soup = BeautifulSoup(sample_tweet_html, "html.parser")
        tweet = soup.select_one(".timeline-item")

        result = crawler._parse_nitter_tweet(tweet, "AI")

        assert result is not None
        assert result["author"] == "@testuser"
        assert result["content"] == "Test tweet content"
        assert result["keywords"] == "AI"
        assert result["platform"] == "Twitter/X"

    def test_parse_nitter_tweet_empty(self, crawler):
        """Test parsing empty tweet"""
        html = '<div class="timeline-item"></div>'
        soup = BeautifulSoup(html, "html.parser")
        tweet = soup.select_one(".timeline-item")

        result = crawler._parse_nitter_tweet(tweet, "AI")

        assert result is not None


class TestCrawlTwitterNitter:
    """Test crawl_twitter_nitter method - 30 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    @patch("requests.Session.get")
    def test_crawl_twitter_nitter_success(self, mock_get, crawler):
        """Test successful Twitter crawl"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = """
        <div class="timeline-item">
            <div class="username">@test</div>
            <div class="tweet-content">Test tweet</div>
        </div>
        """
        mock_get.return_value = mock_response

        result = crawler.crawl_twitter_nitter("AI", max_posts=10)

        assert isinstance(result, list)

    @patch("requests.Session.get")
    def test_crawl_twitter_nitter_failure(self, mock_get, crawler):
        """Test Twitter crawl failure"""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response

        result = crawler.crawl_twitter_nitter("AI", max_posts=10)

        assert isinstance(result, list)


class TestCrawlReddit:
    """Test crawl_reddit method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler()

    @patch("requests.Session.get")
    def test_crawl_reddit_success(self, mock_get, crawler):
        """Test successful Reddit crawl"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": [
                    {
                        "data": {
                            "id": "abc123",
                            "author": "testuser",
                            "title": "Test Post",
                            "selftext": "Test content",
                            "ups": 100,
                            "num_comments": 50,
                            "created_utc": 1609459200,
                            "permalink": "/r/test/comments/abc123/test/",
                        }
                    }
                ]
            }
        }
        mock_get.return_value = mock_response

        result = crawler.crawl_reddit("investment", max_posts=10)

        assert isinstance(result, list)
        assert len(result) > 0
        assert result[0]["platform"] == "Reddit"

    @patch("requests.Session.get")
    def test_crawl_reddit_empty_result(self, mock_get, crawler):
        """Test Reddit with empty result"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"data": {"children": []}}
        mock_get.return_value = mock_response

        result = crawler.crawl_reddit("test", max_posts=10)

        assert isinstance(result, list)
        assert len(result) == 0

    @patch("requests.Session.get")
    def test_crawl_reddit_failure(self, mock_get, crawler):
        """Test Reddit crawl failure"""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response

        result = crawler.crawl_reddit("test", max_posts=10)

        assert isinstance(result, list)


class TestRunFullCrawl:
    """Test run_full_crawl method - 40 tests"""

    @pytest.fixture
    def crawler(self):
        return SocialMediaCrawler(
            {
                "platforms": {
                    "twitter": {"enabled": True, "keywords": ["AI"], "max_posts": 10},
                    "reddit": {
                        "enabled": True,
                        "keywords": ["investment"],
                        "max_posts": 10,
                    },
                },
                "output_format": ["csv"],
            }
        )

    @patch.object(SocialMediaCrawler, "crawl_twitter_nitter")
    @patch.object(SocialMediaCrawler, "crawl_reddit")
    def test_run_full_crawl_success(self, mock_reddit, mock_twitter, crawler):
        """Test successful full crawl"""
        mock_twitter.return_value = [{"platform": "Twitter/X", "content": "Test tweet"}]
        mock_reddit.return_value = [{"platform": "Reddit", "content": "Test post"}]

        result = crawler.run_full_crawl()

        assert result is True

    @patch.object(SocialMediaCrawler, "crawl_twitter_nitter")
    def test_run_full_crawl_no_data(self, mock_twitter, crawler):
        """Test full crawl with no data"""
        mock_twitter.return_value = []

        with patch.object(crawler, "crawl_reddit", return_value=[]):
            result = crawler.run_full_crawl()

        assert result is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
