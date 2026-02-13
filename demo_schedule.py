#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务功能演示脚本
演示如何使用新的定时调度和汇报功能
"""

import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

from main import CrawlerManager
from core.scheduler import ScheduleManager
from core.report import ReportGenerator


def demo_scheduler():
    """演示定时调度功能"""
    print("=" * 70)
    print("定时调度功能演示")
    print("=" * 70)
    print()

    # 创建爬虫管理器
    manager = CrawlerManager()

    # 创建调度管理器
    schedule_mgr = ScheduleManager(manager.config, manager)

    print("1. 设置定时任务")
    print("-" * 50)
    schedule_mgr.setup_scheduled_tasks()

    # 列出任务
    jobs = schedule_mgr.scheduler.list_jobs()
    if jobs:
        print(f"已配置 {len(jobs)} 个定时任务:")
        for job in jobs:
            next_run = job["next_run"]
            next_run_str = (
                next_run.strftime("%Y-%m-%d %H:%M:%S") if next_run else "Unknown"
            )
            print(f"  - {job['name']}: 下次运行 {next_run_str}")
    else:
        print("定时任务已禁用或没有启用的爬虫")

    print()
    print("2. 启动调度器")
    print("-" * 50)
    print("调度器将在后台运行，按指定时间执行任务")
    print("按 Ctrl+C 可以停止调度器")
    print()

    # 实际启动调度器（演示时注释掉）
    # schedule_mgr.start()
    # try:
    #     while True:
    #         pass
    # except KeyboardInterrupt:
    #     schedule_mgr.stop()


def demo_report():
    """演示报告生成功能"""
    print()
    print("=" * 70)
    print("报告生成功能演示")
    print("=" * 70)
    print()

    # 创建爬虫管理器
    manager = CrawlerManager()

    # 创建报告生成器
    reporter = ReportGenerator(manager.storage)

    print("1. 生成JSON汇总")
    print("-" * 50)
    summary = reporter.generate_summary_json()
    print(f"生成时间: {summary.get('generated_at')}")
    print(f"数据库统计:")
    for db_name, info in summary.get("databases", {}).items():
        print(f"  - {db_name}: {info.get('total_records', 0)} 条记录")

    print()
    print("2. 生成HTML日报")
    print("-" * 50)
    print("正在生成日报...")
    # 实际生成报告（演示时注释掉）
    # report_file = reporter.generate_daily_report()
    # print(f"日报已生成: {report_file}")
    print("(演示模式: 未实际生成)")


def demo_cli():
    """演示命令行用法"""
    print()
    print("=" * 70)
    print("命令行用法演示")
    print("=" * 70)
    print()

    print("1. 启动定时调度守护进程:")
    print("   python main.py -d")
    print()

    print("2. 生成日报:")
    print("   python main.py -r")
    print()

    print("3. 立即执行一次所有爬虫（测试定时配置）:")
    print("   python main.py --now")
    print()

    print("4. 常规运行:")
    print("   python main.py -a     # 运行所有爬虫")
    print("   python main.py -f     # 仅金融爬虫")
    print("   python main.py -e     # 仅电商爬虫")


def main():
    """主函数"""
    print("\n" + "#" * 70)
    print("# Universal Data Crawler - 定时调度和汇报功能演示")
    print("#" * 70 + "\n")

    # 演示定时调度
    demo_scheduler()

    # 演示报告生成
    demo_report()

    # 演示命令行用法
    demo_cli()

    print()
    print("=" * 70)
    print("演示完成!")
    print("=" * 70)
    print()
    print("配置说明:")
    print("  编辑 config/config.json 修改定时设置:")
    print("  - schedule.enabled: 启用/禁用定时任务")
    print("  - schedule.financial_time: 金融爬虫定时时间")
    print("  - schedule.ecommerce_time: 电商爬虫定时时间")
    print("  - schedule.social_time: 社交媒体爬虫定时时间")
    print("  - schedule.daily_report: 是否生成日报")
    print("  - notification.email: 邮件通知配置")
    print()


if __name__ == "__main__":
    main()
