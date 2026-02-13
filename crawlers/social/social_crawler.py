"""
社交媒体数据爬虫 - 增强版
支持LinkedIn、Twitter/X、Facebook、Reddit等平台
包含多源获取策略和反爬处理
"""

import sys
import time
import json
import re
import logging
from pathlib import Path
from datetime import datetime
from urllib.parse import quote
from random import uniform

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import requests
    from bs4 import BeautifulSoup
    import pandas as pd
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    print("请运行: pip install requests beautifulsoup4 pandas")
    sys.exit(1)

from core.storage import DataStorage

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class SocialMediaCrawler:
    """社交媒体爬虫 - 增强版"""

    def __init__(self, config=None, storage=None):
        self.config = config or {}
        # 如果提供了 storage 实例则使用，否则创建新的
        self.storage = storage if storage is not None else DataStorage()
        self.platforms = self.config.get("platforms", {})
        self.session = requests.Session()

        # 请求头池
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
        ]

        self.headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

    def close(self):
        """关闭HTTP会话，释放资源"""
        if hasattr(self, "session") and self.session:
            self.session.close()

    def __del__(self):
        """析构时确保关闭会话"""
        self.close()

    def get_random_headers(self):
        """获取随机请求头"""
        import random

        headers = self.headers.copy()
        headers["User-Agent"] = random.choice(self.user_agents)
        return headers

    def random_delay(self, min_sec=2, max_sec=5):
        """随机延迟"""
        delay = uniform(min_sec, max_sec)
        time.sleep(delay)

    def extract_number(self, text):
        """从文本中提取数字"""
        try:
            numbers = re.findall(r"[\d,]+", str(text))
            if numbers:
                return int(numbers[0].replace(",", ""))
            return 0
        except (ValueError, TypeError, AttributeError):
            return 0

    def crawl_twitter_nitter(self, keyword, max_posts=50):
        """
        通过Nitter镜像站爬取Twitter数据

        注意: Nitter 实例经常不稳定，可能随时失效
        """
        logger.info(f"开始爬取Twitter/X - 关键词: '{keyword}'")
        posts = []

        # Nitter实例列表（部分可能已失效）
        nitter_instances = [
            "https://nitter.net",
            "https://nitter.it",
            "https://nitter.privacydev.net",
            "https://nitter.d420.de",
        ]

        # 备用数据源：使用 Twitter API 替代方案或生成警告
        all_instances_failed = True

        for instance in nitter_instances:
            try:
                logger.info(f"  尝试实例: {instance}")
                search_url = f"{instance}/search?f=tweets&q={quote(keyword)}"

                response = self.session.get(
                    search_url, headers=self.get_random_headers(), timeout=20
                )

                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, "html.parser")
                    tweets = soup.select(".timeline-item")

                    logger.info(f"  找到 {len(tweets)} 条推文")

                    for tweet in tweets[:max_posts]:
                        try:
                            post = self._parse_nitter_tweet(tweet, keyword)
                            if post:
                                posts.append(post)
                        except Exception as e:
                            logger.debug(f"解析推文失败: {e}")
                            continue

                    if posts:
                        logger.info(f"✓ 成功从 {instance} 获取 {len(posts)} 条推文")
                        all_instances_failed = False
                        break
                else:
                    logger.warning(f"  {instance} 返回状态码: {response.status_code}")

            except requests.RequestException as e:
                logger.warning(f"  {instance} 请求失败: {e}")
                continue
            except Exception as e:
                logger.warning(f"  {instance} 处理失败: {e}")
                continue

            self.random_delay(2, 4)

        if not posts:
            logger.warning(f"未能从任何Nitter实例获取 '{keyword}' 的数据")
            logger.info("提示: Nitter实例经常不稳定，建议: 1)使用Twitter官方API 2)使用第三方社交媒体管理工具 3)手动收集数据")

        return posts

    def _parse_nitter_tweet(self, tweet_elem, keyword):
        """解析Nitter推文"""
        try:
            # 作者
            author_elem = tweet_elem.select_one(".username")
            author = author_elem.get_text(strip=True) if author_elem else "unknown"

            # 内容
            content_elem = tweet_elem.select_one(".tweet-content")
            content = content_elem.get_text(strip=True) if content_elem else ""

            # 时间
            time_elem = tweet_elem.select_one(".tweet-date a")
            publish_time = ""
            url = ""
            if time_elem:
                publish_time = time_elem.get_text(strip=True)
                url = time_elem.get("href", "")
                if url and not url.startswith("http"):
                    url = "https://twitter.com" + url

            # 统计数据
            stats = tweet_elem.select(".tweet-stat")
            likes = 0
            retweets = 0
            replies = 0

            for stat in stats:
                text = stat.get_text(strip=True).lower()
                icon = stat.select_one("div")
                if icon:
                    icon_class = icon.get("class", [])
                    if any("heart" in str(c) for c in icon_class):
                        likes = self.extract_number(text)
                    elif any("retweet" in str(c) for c in icon_class):
                        retweets = self.extract_number(text)
                    elif any("reply" in str(c) for c in icon_class):
                        replies = self.extract_number(text)

            return {
                "platform": "Twitter/X",
                "post_id": "",
                "author": author,
                "content": content[:1000],
                "keywords": keyword,
                "likes": likes,
                "shares": retweets,
                "comments": replies,
                "publish_time": publish_time,
                "url": url,
                "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception as e:
            logger.debug(f"解析推文时出错: {e}")
            return None

    def crawl_reddit(self, keyword, max_posts=30):
        """爬取Reddit数据（公开API）"""
        logger.info(f"开始爬取Reddit - 关键词: '{keyword}'")
        posts = []

        try:
            # Reddit搜索JSON接口
            url = f"https://www.reddit.com/search.json?q={quote(keyword)}&limit={max_posts}"

            headers = self.get_random_headers()
            headers["Accept"] = "application/json"

            response = self.session.get(url, headers=headers, timeout=15)

            if response.status_code == 200:
                data = response.json()
                children = data.get("data", {}).get("children", [])

                for child in children:
                    try:
                        post_data = child.get("data", {})
                        post = {
                            "platform": "Reddit",
                            "post_id": post_data.get("id", ""),
                            "author": post_data.get("author", ""),
                            "content": post_data.get("title", "")
                            + "\n"
                            + post_data.get("selftext", "")[:500],
                            "keywords": keyword,
                            "likes": post_data.get("ups", 0),
                            "shares": 0,
                            "comments": post_data.get("num_comments", 0),
                            "publish_time": datetime.fromtimestamp(
                                post_data.get("created_utc", 0)
                            ).strftime("%Y-%m-%d %H:%M:%S"),
                            "url": "https://reddit.com"
                            + post_data.get("permalink", ""),
                            "crawl_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                        posts.append(post)
                    except Exception as e:
                        logger.debug(f"解析Reddit帖子失败: {e}")
                        continue

                logger.info(f"✓ 从Reddit获取 {len(posts)} 条帖子")
            else:
                logger.warning(f"Reddit返回状态码: {response.status_code}")

        except Exception as e:
            logger.error(f"爬取Reddit失败: {e}")

        return posts

    def crawl_newsapi(self, keyword, max_posts=20):
        """
        新闻数据爬取框架
        可以使用NewsAPI或其他新闻聚合服务
        """
        logger.info(f"新闻数据 - 关键词: '{keyword}'")

        # 这里可以集成NewsAPI或其他新闻服务
        # 作为示例，返回空列表
        logger.info("新闻API需要在配置中设置API Key")
        return []

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取社交媒体数据...")
        print("=" * 60)
        print("提示: 社交媒体平台有严格的反爬机制")
        print("      如遇失败请检查网络或稍后再试")
        print("=" * 60)

        start_time = datetime.now()
        all_posts = []
        stats = {}

        # Twitter/X
        twitter_config = self.platforms.get("twitter", {})
        if twitter_config.get("enabled", False):
            print("\n【Twitter/X】")
            keywords = twitter_config.get("keywords", [])
            max_posts = twitter_config.get("max_posts", 50)

            for keyword in keywords:
                posts = self.crawl_twitter_nitter(keyword, max_posts)
                all_posts.extend(posts)
                stats[f"Twitter-{keyword}"] = len(posts)
                self.random_delay(3, 6)

        # Reddit
        reddit_config = self.platforms.get("reddit", {})
        if reddit_config.get("enabled", False):
            print("\n【Reddit】")
            keywords = reddit_config.get("keywords", [])
            max_posts = reddit_config.get("max_posts", 30)

            for keyword in keywords:
                posts = self.crawl_reddit(keyword, max_posts)
                all_posts.extend(posts)
                stats[f"Reddit-{keyword}"] = len(posts)
                self.random_delay(2, 4)

        # 保存数据
        print("\n" + "-" * 60)
        print("正在保存数据...")

        if all_posts:
            try:
                saved_files = self.storage.save_social_data(
                    all_posts, formats=self.config.get("output_format", ["csv", "json"])
                )

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                # 打印统计
                print(f"\n【数据统计】")
                for platform_key, count in stats.items():
                    print(f"  {platform_key}: {count} 条")

                # 记录日志
                self.storage.log_crawl(
                    crawler_type="social",
                    status="success",
                    records_count=len(all_posts),
                    message=f"平台统计: {stats}",
                    start_time=start_time,
                )

                print(f"\n✓ 总计获取: {len(all_posts)} 条社交媒体数据")
                print("=" * 60)
                return True

            except Exception as e:
                logger.error(f"保存数据失败: {e}")
                self.storage.log_crawl(
                    crawler_type="social",
                    status="failed",
                    records_count=0,
                    message=f"保存失败: {e}",
                    start_time=start_time,
                )
                return False
        else:
            print("\n✗ 未获取到社交媒体数据")
            print("提示: 如需完整功能，请在config.json中启用相应平台")
            self.storage.log_crawl(
                crawler_type="social",
                status="warning",
                records_count=0,
                message="未启用或无法访问社交媒体平台",
                start_time=start_time,
            )
            return False


def main():
    """独立运行入口"""
    print("社交媒体爬虫启动...")

    config = {
        "platforms": {
            "twitter": {
                "enabled": True,
                "keywords": ["AI", "technology"],
                "max_posts": 20,
            },
            "reddit": {"enabled": True, "keywords": ["investment"], "max_posts": 20},
        },
        "output_format": ["csv", "json"],
    }

    crawler = SocialMediaCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
