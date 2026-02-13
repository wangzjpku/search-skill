#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
报告生成模块
支持生成各种格式的爬虫报告
"""

import sys
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    import pandas as pd
    import matplotlib.pyplot as plt
    import matplotlib

    matplotlib.use("Agg")  # 非交互式后端
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    pd = None  # type: ignore

from core.logger import setup_logging

# 有效的表名白名单 - 防止SQL注入
VALID_TABLES = frozenset(["stock_data", "products", "social_posts", "crawl_logs"])


def _validate_table_name(table: str) -> str:
    """验证表名是否有效，防止SQL注入"""
    if table not in VALID_TABLES:
        raise ValueError(f"Invalid table name: {table}. Must be one of: {VALID_TABLES}")
    return table


class ReportGenerator:
    """报告生成器"""

    def __init__(self, storage):
        self.storage = storage
        self.logger = setup_logging().get_logger(__name__)
        # Handle both real storage and mock storage
        try:
            output_dir = storage.output_dir
            # Check if it's a Mock object
            if "Mock" in type(output_dir).__name__:
                output_dir = "output"
            else:
                output_dir = str(output_dir)
        except (AttributeError, TypeError):
            output_dir = "output"
        self.output_dir = Path(output_dir) / "reports"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate_daily_report(self, date: datetime = None) -> str:
        """
        生成日报

        Args:
            date: 报告日期，默认为今天

        Returns:
            报告文件路径
        """
        if date is None:
            date = datetime.now()

        report_date = date.strftime("%Y-%m-%d")
        self.logger.info(f"生成日报: {report_date}")

        # 收集数据
        report_data = self._collect_daily_data(date)

        # 生成HTML报告
        html_file = self._generate_html_report(report_data, date)

        # 生成图表
        if HAS_MATPLOTLIB:
            self._generate_charts(report_data, date)

        return str(html_file)

    def _collect_daily_data(self, date: datetime) -> Dict:
        """收集日报数据"""
        data = {
            "date": date.strftime("%Y-%m-%d"),
            "generated_at": datetime.now().isoformat(),
            "summary": {},
            "details": {},
        }

        # 查询爬虫日志
        try:
            logs_df = self.storage.query_data("crawl_logs", limit=100)
            if not logs_df.empty:
                # 筛选当天的日志
                today = date.strftime("%Y-%m-%d")
                logs_df["date"] = pd.to_datetime(logs_df["start_time"]).dt.date
                today_logs = logs_df[logs_df["date"].astype(str) == today]

                # 统计各类型爬虫
                for crawler_type in ["financial", "ecommerce", "social"]:
                    type_logs = today_logs[today_logs["crawler_type"] == crawler_type]
                    if not type_logs.empty:
                        data["summary"][crawler_type] = {
                            "count": len(type_logs),
                            "total_records": type_logs["records_count"].sum(),
                            "last_status": type_logs.iloc[0]["status"],
                            "last_message": type_logs.iloc[0]["message"],
                        }
        except (Exception, KeyError) as e:
            self.logger.error(f"收集日志数据失败: {e}")

        # 查询各表数据统计
        for table in ["stock_data", "products", "social_posts"]:
            _validate_table_name(table)  # 验证表名
            try:
                df = self.storage.query_data(table, limit=1)
                if not df.empty:
                    # 获取总记录数
                    import sqlite3

                    conn = sqlite3.connect(self.storage.db_path)
                    cursor = conn.cursor()
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    conn.close()

                    data["details"][table] = {
                        "total_records": count,
                        "sample_columns": list(df.columns),
                    }
            except (ValueError, Exception) as e:
                self.logger.error(f"查询 {table} 失败: {e}")

        return data

    def _generate_html_report(self, data: Dict, date: datetime) -> Path:
        """生成HTML报告"""
        report_file = self.output_dir / f"daily_report_{data['date']}.html"

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>爬虫日报 - {data["date"]}</title>
            <style>
                body {{
                    font-family: 'Microsoft YaHei', Arial, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    background: white;
                    padding: 30px;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #333;
                    border-bottom: 3px solid #4CAF50;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #666;
                    margin-top: 30px;
                }}
                .summary {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                    gap: 20px;
                    margin: 20px 0;
                }}
                .card {{
                    background: #f9f9f9;
                    padding: 20px;
                    border-radius: 8px;
                    border-left: 4px solid #4CAF50;
                }}
                .card h3 {{
                    margin-top: 0;
                    color: #4CAF50;
                }}
                .status-success {{
                    color: #4CAF50;
                    font-weight: bold;
                }}
                .status-failed {{
                    color: #f44336;
                    font-weight: bold;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                }}
                th, td {{
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #ddd;
                }}
                th {{
                    background-color: #4CAF50;
                    color: white;
                }}
                tr:hover {{
                    background-color: #f5f5f5;
                }}
                .footer {{
                    margin-top: 40px;
                    padding-top: 20px;
                    border-top: 1px solid #ddd;
                    color: #999;
                    font-size: 12px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 爬虫数据日报</h1>
                <p><strong>报告日期:</strong> {data["date"]}</p>
                <p><strong>生成时间:</strong> {data["generated_at"]}</p>
                
                <h2>📈 执行摘要</h2>
                <div class="summary">
        """

        # 添加摘要卡片
        for crawler_type, info in data["summary"].items():
            status_class = (
                "status-success"
                if info.get("last_status") == "success"
                else "status-failed"
            )
            status_text = "成功" if info.get("last_status") == "success" else "失败"

            html_content += f"""
                    <div class="card">
                        <h3>{self._get_crawler_name(crawler_type)}</h3>
                        <p><strong>执行次数:</strong> {info["count"]}</p>
                        <p><strong>总记录数:</strong> {info["total_records"]:,}</p>
                        <p><strong>最后状态:</strong> <span class="{status_class}">{status_text}</span></p>
                    </div>
            """

        html_content += """
                </div>
                
                <h2>📋 数据详情</h2>
                <table>
                    <tr>
                        <th>数据类型</th>
                        <th>总记录数</th>
                        <th>字段数</th>
                    </tr>
        """

        # 添加数据详情
        for table, info in data["details"].items():
            html_content += f"""
                    <tr>
                        <td>{self._get_table_name(table)}</td>
                        <td>{info["total_records"]:,}</td>
                        <td>{len(info["sample_columns"])}</td>
                    </tr>
            """

        html_content += f"""
                </table>
                
                {self._generate_charts_section() if HAS_MATPLOTLIB else ""}
                
                <div class="footer">
                    <p>此报告由 Universal Data Crawler 自动生成</p>
                    <p>输出目录: {self.storage.output_dir}</p>
                </div>
            </div>
        </body>
        </html>
        """

        # 写入文件
        report_file.write_text(html_content, encoding="utf-8")
        self.logger.info(f"HTML报告已生成: {report_file}")

        return report_file

    def _generate_charts(self, data: Dict, date: datetime):
        """生成图表"""
        try:
            # 创建图表目录
            charts_dir = self.output_dir / "charts"
            charts_dir.mkdir(exist_ok=True)

            # 数据分布饼图
            if data["summary"]:
                fig, ax = plt.subplots(figsize=(8, 6))

                labels = [self._get_crawler_name(k) for k in data["summary"].keys()]
                sizes = [v["total_records"] for v in data["summary"].values()]

                ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=90)
                ax.axis("equal")
                plt.title(f"数据分布 - {data['date']}")

                chart_file = charts_dir / f"data_distribution_{data['date']}.png"
                plt.savefig(chart_file, dpi=100, bbox_inches="tight")
                plt.close()

                self.logger.info(f"图表已生成: {chart_file}")

        except Exception as e:
            self.logger.error(f"生成图表失败: {e}")

    def _generate_charts_section(self) -> str:
        """生成图表HTML部分"""
        return """
                <h2>📊 数据可视化</h2>
                <div style="text-align: center; margin: 20px 0;">
                    <img src="charts/data_distribution_{data['date']}.png" 
                         alt="数据分布图" style="max-width: 100%; height: auto;">
                </div>
        """

    def _get_crawler_name(self, crawler_type: str) -> str:
        """获取爬虫中文名"""
        names = {
            "financial": "金融数据爬虫",
            "ecommerce": "电商数据爬虫",
            "social": "社交媒体爬虫",
        }
        return names.get(crawler_type, crawler_type)

    def _get_table_name(self, table: str) -> str:
        """获取表中文名"""
        names = {
            "stock_data": "股票数据",
            "products": "商品数据",
            "social_posts": "社交媒体数据",
            "crawl_logs": "爬虫日志",
        }
        return names.get(table, table)

    def generate_weekly_report(self, end_date: datetime = None) -> str:
        """生成周报"""
        if end_date is None:
            end_date = datetime.now()

        start_date = end_date - timedelta(days=7)

        self.logger.info(f"生成周报: {start_date.date()} 至 {end_date.date()}")

        # 收集周数据
        report_data = self._collect_weekly_data(start_date, end_date)

        # 生成HTML周报
        html_file = self._generate_weekly_html_report(report_data, start_date, end_date)

        # 生成图表
        if HAS_MATPLOTLIB:
            self._generate_weekly_charts(report_data, start_date, end_date)

        return str(html_file)

    def _collect_weekly_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """收集周报数据"""
        data = {
            "start_date": start_date.strftime("%Y-%m-%d"),
            "end_date": end_date.strftime("%Y-%m-%d"),
            "generated_at": datetime.now().isoformat(),
            "daily_stats": {},
            "weekly_summary": {},
        }

        try:
            logs_df = self.storage.query_data("crawl_logs", limit=1000)
            if not logs_df.empty and HAS_MATPLOTLIB:
                logs_df["date"] = pd.to_datetime(logs_df["start_time"]).dt.date

                # 按日期统计
                current = start_date.date()
                while current <= end_date.date():
                    date_str = str(current)
                    day_logs = logs_df[logs_df["date"].astype(str) == date_str]

                    if not day_logs.empty:
                        data["daily_stats"][date_str] = {
                            "total_runs": len(day_logs),
                            "success_runs": len(
                                day_logs[day_logs["status"] == "success"]
                            ),
                            "failed_runs": len(
                                day_logs[day_logs["status"] != "success"]
                            ),
                            "total_records": day_logs["records_count"].sum(),
                        }

                    current += timedelta(days=1)

                # 周汇总
                total_runs = len(logs_df)
                success_rate = (
                    (len(logs_df[logs_df["status"] == "success"]) / total_runs * 100)
                    if total_runs > 0
                    else 0
                )

                data["weekly_summary"] = {
                    "total_runs": total_runs,
                    "success_rate": f"{success_rate:.1f}%",
                    "total_records": logs_df["records_count"].sum(),
                    "crawler_types": logs_df["crawler_type"].value_counts().to_dict()
                    if "crawler_type" in logs_df.columns
                    else {},
                }

        except Exception as e:
            self.logger.error(f"收集周报数据失败: {e}")

        return data

    def _generate_weekly_html_report(
        self, data: Dict, start_date: datetime, end_date: datetime
    ) -> Path:
        """生成周报HTML"""
        report_file = (
            self.output_dir
            / f"weekly_report_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}.html"
        )

        # 生成每日统计表格行
        daily_rows = ""
        for date, stats in sorted(data["daily_stats"].items()):
            daily_rows += f"""
                <tr>
                    <td>{date}</td>
                    <td>{stats["total_runs"]}</td>
                    <td>{stats["success_runs"]}</td>
                    <td>{stats["failed_runs"]}</td>
                    <td>{stats["total_records"]:,}</td>
                </tr>
            """

        # 生成爬虫类型统计
        crawler_stats = ""
        for crawler_type, count in (
            data["weekly_summary"].get("crawler_types", {}).items()
        ):
            crawler_stats += f"<li><strong>{crawler_type}</strong>: {count} 次运行</li>"

        html_content = f"""
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>爬虫周报 - {data["start_date"]} 至 {data["end_date"]}</title>
            <style>
                body {{
                    font-family: 'Microsoft YaHei', Arial, sans-serif;
                    margin: 0;
                    padding: 20px;
                    background-color: #f5f5f5;
                }}
                .container {{
                    max-width: 1200px;
                    margin: 0 auto;
                    background: white;
                    padding: 30px;
                    border-radius: 8px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #333;
                    border-bottom: 3px solid #2196F3;
                    padding-bottom: 10px;
                }}
                h2 {{
                    color: #666;
                    margin-top: 30px;
                }}
                .summary-cards {{
                    display: grid;
                    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
                    gap: 20px;
                    margin: 20px 0;
                }}
                .card {{
                    background: #e3f2fd;
                    padding: 20px;
                    border-radius: 8px;
                    text-align: center;
                }}
                .card h3 {{
                    margin: 0;
                    color: #1976D2;
                    font-size: 14px;
                }}
                .card .value {{
                    font-size: 32px;
                    font-weight: bold;
                    color: #333;
                    margin: 10px 0;
                }}
                table {{
                    width: 100%;
                    border-collapse: collapse;
                    margin: 20px 0;
                }}
                th, td {{
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #ddd;
                }}
                th {{
                    background-color: #2196F3;
                    color: white;
                }}
                tr:hover {{
                    background-color: #f5f5f5;
                }}
                .footer {{
                    margin-top: 40px;
                    padding-top: 20px;
                    border-top: 1px solid #ddd;
                    color: #999;
                    font-size: 12px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>📊 爬虫系统周报</h1>
                <p><strong>报告周期:</strong> {data["start_date"]} 至 {data["end_date"]}</p>
                <p><strong>生成时间:</strong> {data["generated_at"]}</p>
                
                <h2>📈 周汇总</h2>
                <div class="summary-cards">
                    <div class="card">
                        <h3>总运行次数</h3>
                        <div class="value">{data["weekly_summary"].get("total_runs", 0)}</div>
                    </div>
                    <div class="card">
                        <h3>成功率</h3>
                        <div class="value">{data["weekly_summary"].get("success_rate", "0%")}</div>
                    </div>
                    <div class="card">
                        <h3>总记录数</h3>
                        <div class="value">{data["weekly_summary"].get("total_records", 0):,}</div>
                    </div>
                </div>
                
                <h2>📋 每日统计</h2>
                <table>
                    <tr>
                        <th>日期</th>
                        <th>运行次数</th>
                        <th>成功</th>
                        <th>失败</th>
                        <th>记录数</th>
                    </tr>
                    {daily_rows}
                </table>
                
                <h2>🔧 爬虫类型统计</h2>
                <ul>
                    {crawler_stats}
                </ul>
                
                <div class="footer">
                    <p>此报告由 Universal Data Crawler 自动生成</p>
                </div>
            </div>
        </body>
        </html>
        """

        report_file.write_text(html_content, encoding="utf-8")
        self.logger.info(f"周报HTML已生成: {report_file}")

        return report_file

    def _generate_weekly_charts(
        self, data: Dict, start_date: datetime, end_date: datetime
    ):
        """生成周报图表"""
        try:
            charts_dir = self.output_dir / "charts"
            charts_dir.mkdir(exist_ok=True)

            if data["daily_stats"] and HAS_MATPLOTLIB:
                # 每日记录数趋势图
                dates = list(data["daily_stats"].keys())
                records = [
                    stats["total_records"] for stats in data["daily_stats"].values()
                ]

                fig, ax = plt.subplots(figsize=(10, 5))
                ax.bar(dates, records, color="#2196F3")
                ax.set_xlabel("日期")
                ax.set_ylabel("记录数")
                ax.set_title(
                    f"每日数据记录量 ({data['start_date']} 至 {data['end_date']})"
                )
                plt.xticks(rotation=45, ha="right")
                plt.tight_layout()

                chart_file = (
                    charts_dir / f"weekly_trend_{start_date.strftime('%Y%m%d')}.png"
                )
                plt.savefig(chart_file, dpi=100, bbox_inches="tight")
                plt.close()

                self.logger.info(f"周报图表已生成: {chart_file}")

        except Exception as e:
            self.logger.error(f"生成周报图表失败: {e}")

    def generate_summary_json(self) -> Dict:
        """生成JSON格式的汇总数据"""
        try:
            summary = {"generated_at": datetime.now().isoformat(), "databases": {}}

            for table in ["stock_data", "products", "social_posts", "crawl_logs"]:
                _validate_table_name(table)  # 验证表名
                try:
                    import sqlite3

                    conn = sqlite3.connect(self.storage.db_path)
                    cursor = conn.cursor()

                    # 获取记录数
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]

                    # 获取最新记录时间
                    cursor.execute(f"SELECT MAX(created_at) FROM {table}")
                    last_update = cursor.fetchone()[0]

                    conn.close()

                    summary["databases"][table] = {
                        "total_records": count,
                        "last_update": last_update,
                    }
                except (ValueError, Exception) as e:
                    self.logger.error(f"查询 {table} 失败: {e}")

            return summary

        except (ValueError, Exception) as e:
            self.logger.error(f"生成JSON汇总失败: {e}")
            return {}


if __name__ == "__main__":
    # 测试
    from core.storage import DataStorage

    storage = DataStorage()
    reporter = ReportGenerator(storage)

    report_file = reporter.generate_daily_report()
    print(f"Report generated: {report_file}")
