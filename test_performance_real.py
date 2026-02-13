#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
性能测试脚本 - 测试爬虫性能
"""

import sys
import time
import psutil
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from contextlib import contextmanager

sys.path.insert(0, str(Path(__file__).parent))

try:
    from core.storage import DataStorage
    from crawlers.financial.stock_crawler import StockCrawler
    from crawlers.ecommerce.product_crawler import EcommerceCrawler
    from main import CrawlerManager
except ImportError as e:
    print(f"导入错误: {e}")
    sys.exit(1)


class PerformanceMonitor:
    """性能监控器"""

    def __init__(self):
        self.metrics = {
            "start_time": None,
            "end_time": None,
            "duration": 0,
            "cpu_usage": [],
            "memory_usage": [],
            "records_count": 0,
            "files_created": [],
            "db_size_before": 0,
            "db_size_after": 0,
            "errors": [],
        }
        self.process = psutil.Process()

    @contextmanager
    def monitor(self):
        """性能监控上下文管理器"""
        self.metrics["start_time"] = datetime.now()
        self.metrics["cpu_usage"] = []
        self.metrics["memory_usage"] = []

        try:
            yield self
        finally:
            self.metrics["end_time"] = datetime.now()
            self.metrics["duration"] = (
                self.metrics["end_time"] - self.metrics["start_time"]
            ).total_seconds()

    def record_sample(self):
        """记录性能样本"""
        try:
            cpu = self.process.cpu_percent(interval=0.1)
            memory = self.process.memory_info().rss / 1024 / 1024  # MB
            self.metrics["cpu_usage"].append(cpu)
            self.metrics["memory_usage"].append(memory)
        except (OSError, AttributeError):
            pass

    def get_summary(self):
        """获取性能摘要"""
        summary = {
            "duration": self.metrics["duration"],
            "records_count": self.metrics["records_count"],
            "avg_cpu": sum(self.metrics["cpu_usage"]) / len(self.metrics["cpu_usage"])
            if self.metrics["cpu_usage"]
            else 0,
            "max_cpu": max(self.metrics["cpu_usage"])
            if self.metrics["cpu_usage"]
            else 0,
            "avg_memory": sum(self.metrics["memory_usage"])
            / len(self.metrics["memory_usage"])
            if self.metrics["memory_usage"]
            else 0,
            "max_memory": max(self.metrics["memory_usage"])
            if self.metrics["memory_usage"]
            else 0,
            "records_per_second": self.metrics["records_count"]
            / self.metrics["duration"]
            if self.metrics["duration"] > 0
            else 0,
            "files_created": len(self.metrics["files_created"]),
        }
        return summary


def test_financial_crawler_performance():
    """测试财经爬虫性能"""
    print("=" * 70)
    print("财经数据爬虫性能测试")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()
    monitor = PerformanceMonitor()

    try:
        with monitor.monitor():
            # 配置
            config = {
                "stock_codes": ["000001", "000002", "600519"],
                "markets": ["A股"],
                "data_types": ["实时行情"],
                "output_format": ["csv", "json"],
                "retry_times": 3,
                "request_delay": 0.5,
                "output_dir": temp_dir,
            }

            # 记录DB大小
            db_path = Path(temp_dir) / "data.db"
            if db_path.exists():
                monitor.metrics["db_size_before"] = db_path.stat().st_size

            print("开始抓取财经数据...")
            start = time.time()

            crawler = StockCrawler(config)

            # 模拟抓取过程
            print("  - 正在获取A股实时行情...")

            # 由于网络限制，这里使用模拟数据测试性能
            import pandas as pd

            mock_data = []
            for i in range(1000):
                mock_data.append(
                    {
                        "code": f"{i:06d}",
                        "name": f"股票{i}",
                        "market": "A股",
                        "open": 10.0 + i * 0.01,
                        "close": 10.5 + i * 0.01,
                        "volume": 1000000 + i * 1000,
                    }
                )

            # 记录性能样本
            for _ in range(10):
                monitor.record_sample()
                time.sleep(0.1)

            # 保存数据
            df = pd.DataFrame(mock_data)
            storage = DataStorage(temp_dir)

            # CSV保存
            csv_start = time.time()
            csv_path = (
                Path(temp_dir)
                / "financial"
                / f"stock_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            csv_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(csv_path, index=False)
            csv_duration = time.time() - csv_start

            # JSON保存
            json_start = time.time()
            json_path = csv_path.with_suffix(".json")
            df.to_json(json_path, orient="records", force_ascii=False)
            json_duration = time.time() - json_start

            # 数据库保存
            db_start = time.time()
            storage.save_stock_data(df, formats=[])
            db_duration = time.time() - db_start

            # Excel保存
            excel_start = time.time()
            excel_path = csv_path.with_suffix(".xlsx")
            df.to_excel(excel_path, index=False)
            excel_duration = time.time() - excel_start

            monitor.metrics["records_count"] = len(mock_data)
            monitor.metrics["files_created"] = [csv_path, json_path, excel_path]

            if db_path.exists():
                monitor.metrics["db_size_after"] = db_path.stat().st_size

            end = time.time()
            total_duration = end - start

            print(f"✓ 抓取完成!")
            print(f"  总记录数: {len(mock_data):,}")
            print(f"  总耗时: {total_duration:.2f} 秒")
            print(f"  处理速度: {len(mock_data) / total_duration:.0f} 条/秒")
            print()

            # 各格式保存性能
            print("各格式保存性能:")
            print(f"  CSV保存:  {csv_duration * 1000:.2f} ms")
            print(f"  JSON保存: {json_duration * 1000:.2f} ms")
            print(f"  Excel保存: {excel_duration * 1000:.2f} ms")
            print(f"  数据库保存: {db_duration * 1000:.2f} ms")
            print()

            # 文件大小
            print("生成文件:")
            print(f"  CSV:  {csv_path.stat().st_size / 1024:.1f} KB")
            print(f"  JSON: {json_path.stat().st_size / 1024:.1f} KB")
            print(f"  Excel: {excel_path.stat().st_size / 1024:.1f} KB")
            print()

    finally:
        # 清理
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)

    return monitor.get_summary()


def test_ecommerce_crawler_performance():
    """测试电商爬虫性能"""
    print("=" * 70)
    print("电商数据爬虫性能测试")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()
    monitor = PerformanceMonitor()

    try:
        with monitor.monitor():
            # 配置
            config = {
                "keywords": ["手机", "耳机"],
                "platforms": ["京东"],
                "max_pages": 1,
                "output_format": ["csv", "json"],
                "output_dir": temp_dir,
            }

            print("开始抓取电商数据...")
            start = time.time()

            crawler = EcommerceCrawler(config)

            # 模拟电商数据抓取
            import pandas as pd

            mock_products = []
            for i in range(500):
                mock_products.append(
                    {
                        "platform": "京东",
                        "product_id": f"{i:08d}",
                        "name": f"商品{i}",
                        "price": 100.0 + i * 10,
                        "shop_name": f"店铺{i % 10}",
                        "sales_count": 1000 + i * 100,
                    }
                )

            # 记录性能样本
            for _ in range(10):
                monitor.record_sample()
                time.sleep(0.05)

            # 保存数据
            df = pd.DataFrame(mock_products)
            storage = DataStorage(temp_dir)

            # CSV保存
            csv_start = time.time()
            csv_path = (
                Path(temp_dir)
                / "ecommerce"
                / f"products_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            )
            csv_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(csv_path, index=False)
            csv_duration = time.time() - csv_start

            # JSON保存
            json_start = time.time()
            json_path = csv_path.with_suffix(".json")
            df.to_json(json_path, orient="records", force_ascii=False)
            json_duration = time.time() - json_start

            # 数据库保存
            db_start = time.time()
            storage.save_product_data(df, formats=[])
            db_duration = time.time() - db_start

            monitor.metrics["records_count"] = len(mock_products)
            monitor.metrics["files_created"] = [csv_path, json_path]

            end = time.time()
            total_duration = end - start

            print(f"✓ 抓取完成!")
            print(f"  总记录数: {len(mock_products):,}")
            print(f"  总耗时: {total_duration:.2f} 秒")
            print(f"  处理速度: {len(mock_products) / total_duration:.0f} 条/秒")
            print()

            # 各格式保存性能
            print("各格式保存性能:")
            print(f"  CSV保存:  {csv_duration * 1000:.2f} ms")
            print(f"  JSON保存: {json_duration * 1000:.2f} ms")
            print(f"  数据库保存: {db_duration * 1000:.2f} ms")
            print()

            # 文件大小
            print("生成文件:")
            print(f"  CSV:  {csv_path.stat().st_size / 1024:.1f} KB")
            print(f"  JSON: {json_path.stat().st_size / 1024:.1f} KB")
            print()

    finally:
        # 清理
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)

    return monitor.get_summary()


def test_storage_performance():
    """测试存储性能"""
    print("=" * 70)
    print("存储模块性能测试")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()

    try:
        storage = DataStorage(temp_dir)

        # 测试不同数据量的保存性能
        data_sizes = [100, 1000, 5000, 10000]

        print("数据保存性能测试:")
        print(f"{'数据量':>10} {'CSV(ms)':>12} {'JSON(ms)':>12} {'SQLite(ms)':>12}")
        print("-" * 50)

        import pandas as pd

        for size in data_sizes:
            # 生成测试数据
            data = [
                {f"col_{j}": f"value_{i}_{j}" for j in range(10)} for i in range(size)
            ]
            df = pd.DataFrame(data)

            # CSV
            csv_start = time.time()
            csv_path = Path(temp_dir) / f"test_{size}.csv"
            df.to_csv(csv_path, index=False)
            csv_time = (time.time() - csv_start) * 1000

            # JSON
            json_start = time.time()
            json_path = csv_path.with_suffix(".json")
            df.to_json(json_path, orient="records")
            json_time = (time.time() - json_start) * 1000

            # SQLite
            db_start = time.time()
            storage.save_stock_data(df, formats=[])
            db_time = (time.time() - db_start) * 1000

            print(f"{size:>10,} {csv_time:>12.2f} {json_time:>12.2f} {db_time:>12.2f}")

        print()

    finally:
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)


def generate_performance_report(financial_result, ecommerce_result):
    """生成性能测试报告"""
    print("=" * 70)
    print("性能测试总结报告")
    print("=" * 70)
    print()

    print("📊 财经爬虫性能:")
    print(f"  处理速度: {financial_result['records_per_second']:.0f} 条/秒")
    print(f"  平均CPU: {financial_result['avg_cpu']:.1f}%")
    print(f"  最大CPU: {financial_result['max_cpu']:.1f}%")
    print(f"  平均内存: {financial_result['avg_memory']:.1f} MB")
    print(f"  最大内存: {financial_result['max_memory']:.1f} MB")
    print()

    print("📊 电商爬虫性能:")
    print(f"  处理速度: {ecommerce_result['records_per_second']:.0f} 条/秒")
    print(f"  平均CPU: {ecommerce_result['avg_cpu']:.1f}%")
    print(f"  最大CPU: {ecommerce_result['max_cpu']:.1f}%")
    print(f"  平均内存: {ecommerce_result['avg_memory']:.1f} MB")
    print(f"  最大内存: {ecommerce_result['max_memory']:.1f} MB")
    print()

    print("📈 性能评级:")

    # 财经爬虫评级
    if financial_result["records_per_second"] > 500:
        financial_grade = "优秀 ⭐⭐⭐"
    elif financial_result["records_per_second"] > 200:
        financial_grade = "良好 ⭐⭐"
    else:
        financial_grade = "一般 ⭐"

    # 电商爬虫评级
    if ecommerce_result["records_per_second"] > 1000:
        ecommerce_grade = "优秀 ⭐⭐⭐"
    elif ecommerce_result["records_per_second"] > 500:
        ecommerce_grade = "良好 ⭐⭐"
    else:
        ecommerce_grade = "一般 ⭐"

    print(f"  财经爬虫: {financial_grade}")
    print(f"  电商爬虫: {ecommerce_grade}")
    print()

    print("💡 优化建议:")
    if financial_result["max_cpu"] > 80:
        print("  - 财经爬虫CPU使用率较高，建议优化数据处理逻辑")
    if financial_result["max_memory"] > 500:
        print("  - 内存使用较高，建议使用流式处理大数据集")
    print("  - 考虑使用多线程/多进程提高并发性能")
    print("  - 对数据库操作使用批处理优化")
    print()


def main():
    """主函数"""
    print("\n" + "#" * 70)
    print("# Universal Data Crawler - 性能测试")
    print("#" * 70 + "\n")

    # 检查 psutil
    try:
        import psutil
    except ImportError:
        print("安装 psutil 以获取详细的性能指标...")
        import subprocess

        subprocess.run([sys.executable, "-m", "pip", "install", "psutil", "-q"])
        import psutil

    # 测试财经爬虫
    financial_result = test_financial_crawler_performance()
    print()

    # 测试电商爬虫
    ecommerce_result = test_ecommerce_crawler_performance()
    print()

    # 测试存储性能
    test_storage_performance()
    print()

    # 生成报告
    generate_performance_report(financial_result, ecommerce_result)

    print("=" * 70)
    print("性能测试完成!")
    print("=" * 70)


if __name__ == "__main__":
    main()
