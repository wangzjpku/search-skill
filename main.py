#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Universal Data Crawler - 主控制程序
支持金融数据、电商数据、社交媒体数据爬取
支持定时调度和自动汇报
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from datetime import datetime

# 确保可以导入本地模块
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from core.storage import DataStorage
    from core.logger import LoggerManager, setup_logging
    from core.scheduler import ScheduleManager
    from crawlers.financial.stock_crawler import StockCrawler
    from crawlers.ecommerce.product_crawler import EcommerceCrawler
    from crawlers.social.social_crawler import SocialMediaCrawler
except ImportError as e:
    print(f"导入错误: {e}")
    print("请确保已安装所有依赖: pip install -r requirements.txt")
    sys.exit(1)


class CrawlerManager:
    """爬虫管理器"""

    def __init__(self, config_path=None):
        self.config = self.load_config(config_path)
        self.storage = DataStorage(
            self.config.get("system", {}).get("output_dir", "output")
        )
        self.logger = setup_logging(self.config.get("system", {})).get_logger(__name__)

    def load_config(self, config_path=None):
        """加载配置文件"""
        if config_path is None:
            config_path = Path(__file__).parent / "config" / "config.json"

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"加载配置文件失败: {e}")
            print("使用默认配置")
            return self.get_default_config()

    def get_default_config(self):
        """默认配置"""
        return {
            "system": {
                "name": "Universal Data Crawler",
                "version": "1.0.0",
                "output_dir": "output",
                "log_level": "INFO",
            },
            "financial": {
                "enabled": True,
                "markets": ["A股"],
                "stock_codes": ["000001", "000002"],
                "output_format": ["csv", "json"],
            },
            "ecommerce": {
                "enabled": True,
                "keywords": ["手机"],
                "max_pages": 2,
                "output_format": ["csv"],
            },
            "social": {"enabled": False, "platforms": {}, "output_format": ["csv"]},
            "schedule": {
                "enabled": False,
                "financial_time": "15:30",
                "ecommerce_time": "09:00",
                "social_time": "12:00",
                "daily_report": False,
                "report_time": "18:00",
            },
        }

    def run_financial(self):
        """运行金融数据爬虫"""
        if not self.config.get("financial", {}).get("enabled", False):
            self.logger.info("金融爬虫已禁用，跳过")
            return False

        print("\n" + "=" * 60)
        print("启动金融数据爬虫")
        print("=" * 60)

        try:
            crawler = StockCrawler(self.config.get("financial", {}), storage=self.storage)
            result = crawler.run_full_crawl()
            self.logger.info(f"金融爬虫执行完成，结果: {result}")
            return result
        except Exception as e:
            self.logger.error(f"金融爬虫运行失败: {e}")
            return False

    def run_ecommerce(self):
        """运行电商爬虫"""
        if not self.config.get("ecommerce", {}).get("enabled", False):
            self.logger.info("电商爬虫已禁用，跳过")
            return False

        print("\n" + "=" * 60)
        print("启动电商数据爬虫")
        print("=" * 60)

        try:
            crawler = EcommerceCrawler(self.config.get("ecommerce", {}), storage=self.storage)
            result = crawler.run_full_crawl()
            self.logger.info(f"电商爬虫执行完成，结果: {result}")
            return result
        except Exception as e:
            self.logger.error(f"电商爬虫运行失败: {e}")
            return False

    def run_social(self):
        """运行社交媒体爬虫"""
        if not self.config.get("social", {}).get("enabled", False):
            self.logger.info("社交媒体爬虫已禁用，跳过")
            return False

        print("\n" + "=" * 60)
        print("启动社交媒体爬虫")
        print("=" * 60)

        try:
            crawler = SocialMediaCrawler(self.config.get("social", {}), storage=self.storage)
            result = crawler.run_full_crawl()
            self.logger.info(f"社交媒体爬虫执行完成，结果: {result}")
            return result
        except Exception as e:
            self.logger.error(f"社交媒体爬虫运行失败: {e}")
            return False

    def run_all(self):
        """运行所有爬虫"""
        print("\n" + "#" * 60)
        print(
            f"# Universal Data Crawler v{self.config.get('system', {}).get('version', '1.0.0')}"
        )
        print(f"# 启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("#" * 60)

        results = {}

        # 金融数据
        results["financial"] = self.run_financial()

        # 电商数据
        results["ecommerce"] = self.run_ecommerce()

        # 社交媒体数据
        results["social"] = self.run_social()

        # 导出汇总
        print("\n" + "=" * 60)
        print("运行汇总")
        print("=" * 60)
        for crawler_type, success in results.items():
            status = "成功" if success else "失败/跳过"
            print(f"  {crawler_type}: {status}")

        # 导出Excel汇总
        try:
            excel_path = self.storage.export_to_excel()
            print(f"\n所有数据已导出到: {excel_path}")
        except Exception as e:
            print(f"导出Excel失败: {e}")

        print("\n" + "#" * 60)
        print("所有任务执行完成!")
        print(
            f"输出目录: {Path(self.config.get('system', {}).get('output_dir', 'output')).absolute()}"
        )
        print("#" * 60)

        return results


def print_usage():
    """打印使用说明"""
    print("""
Universal Data Crawler - 通用数据爬虫系统

使用方法:
  main.py [选项]

选项:
  -a, --all         运行所有爬虫
  -f, --financial   仅运行金融数据爬虫
  -e, --ecommerce   仅运行电商数据爬虫
  -s, --social      仅运行社交媒体爬虫
  -d, --daemon      以守护进程模式运行（定时调度）
  -r, --report      生成日报
  --now             立即执行一次所有爬虫
  -c, --config      指定配置文件路径
  -h, --help        显示帮助信息

示例:
  main.py -a                    # 运行所有爬虫
  main.py -f                    # 仅运行金融爬虫
  main.py -d                    # 启动定时调度守护进程
  main.py -r                    # 生成日报
  main.py -e -c config/my.json  # 使用自定义配置运行电商爬虫

配置文件说明:
  配置文件位于 config/config.json，可以修改以下参数:
  - financial.enabled: 是否启用金融爬虫
  - financial.stock_codes: 要爬取的股票代码列表
  - ecommerce.keywords: 电商搜索关键词
  - social.platforms: 社交媒体平台配置
  - schedule.enabled: 是否启用定时任务
  - schedule.financial_time: 金融爬虫定时时间
  - schedule.ecommerce_time: 电商爬虫定时时间
  - schedule.social_time: 社交媒体爬虫定时时间
  - notification.email: 邮件通知配置

输出目录:
  - output/financial/    金融数据
  - output/ecommerce/    电商数据
  - output/social/       社交媒体数据
  - output/reports/      日报报告
  - output/data.db       SQLite数据库
    """)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Universal Data Crawler - 通用数据爬虫系统",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s -a                    # 运行所有爬虫
  %(prog)s -f                    # 仅运行金融爬虫
  %(prog)s -d                    # 启动定时调度
  %(prog)s -r                    # 生成日报
        """,
    )

    parser.add_argument("-a", "--all", action="store_true", help="运行所有爬虫")
    parser.add_argument(
        "-f", "--financial", action="store_true", help="仅运行金融数据爬虫"
    )
    parser.add_argument(
        "-e", "--ecommerce", action="store_true", help="仅运行电商数据爬虫"
    )
    parser.add_argument(
        "-s", "--social", action="store_true", help="仅运行社交媒体爬虫"
    )
    parser.add_argument(
        "-d", "--daemon", action="store_true", help="以守护进程模式运行（定时调度）"
    )
    parser.add_argument("-r", "--report", action="store_true", help="生成日报")
    parser.add_argument(
        "--now", action="store_true", help="立即执行一次所有爬虫（用于测试定时配置）"
    )
    parser.add_argument(
        "-c", "--config", type=str, default=None, help="指定配置文件路径"
    )

    args = parser.parse_args()

    # 初始化管理器
    manager = CrawlerManager(args.config)

    # 生成日报
    if args.report:
        from core.report import ReportGenerator

        reporter = ReportGenerator(manager.storage)
        report_file = reporter.generate_daily_report()
        print(f"日报已生成: {report_file}")
        return

    # 守护进程模式（定时调度）
    if args.daemon:
        print("\n" + "#" * 60)
        print("启动定时调度守护进程")
        print("#" * 60)
        print("按 Ctrl+C 停止\n")

        schedule_manager = ScheduleManager(manager.config, manager)
        schedule_manager.start()

        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\n停止守护进程...")
            schedule_manager.stop()
            print("守护进程已停止")
        return

    # 立即执行一次（用于测试）
    if args.now:
        print("\n立即执行一次所有爬虫...")
        manager.run_all()
        return

    # 如果没有指定任何选项，默认运行所有
    if not any([args.all, args.financial, args.ecommerce, args.social]):
        args.all = True

    # 根据参数运行相应爬虫
    if args.all:
        manager.run_all()
    else:
        if args.financial:
            manager.run_financial()
        if args.ecommerce:
            manager.run_ecommerce()
        if args.social:
            manager.run_social()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断程序")
        sys.exit(0)
    except Exception as e:
        print(f"\n程序出错: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
