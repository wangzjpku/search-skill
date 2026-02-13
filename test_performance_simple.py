#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Performance Test Script
Tests crawler performance with local data
"""

import sys
import time
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

try:
    import pandas as pd
    from core.storage import DataStorage
except ImportError as e:
    print(f"Import error: {e}")
    sys.exit(1)


def test_financial_performance():
    """Test financial data crawler performance"""
    print("=" * 70)
    print("Financial Data Crawler Performance Test")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()
    start_time = time.time()

    try:
        print("Generating mock financial data...")

        # Generate mock stock data
        mock_data = []
        for i in range(1000):
            mock_data.append(
                {
                    "code": f"{i:06d}",
                    "name": f"Stock{i}",
                    "market": "A股",
                    "open": 10.0 + i * 0.01,
                    "high": 10.5 + i * 0.01,
                    "low": 9.8 + i * 0.01,
                    "close": 10.3 + i * 0.01,
                    "volume": 1000000 + i * 1000,
                    "amount": 10000000.0 + i * 10000,
                    "change_pct": 0.5 + (i % 10) * 0.1,
                }
            )

        df = pd.DataFrame(mock_data)
        storage = DataStorage(temp_dir)

        # Test CSV save
        csv_start = time.time()
        csv_path = Path(temp_dir) / "financial" / f"stock_data_test.csv"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_path, index=False)
        csv_time = time.time() - csv_start

        # Test JSON save
        json_start = time.time()
        json_path = csv_path.with_suffix(".json")
        df.to_json(json_path, orient="records", force_ascii=False)
        json_time = time.time() - json_start

        # Test Excel save
        excel_start = time.time()
        excel_path = csv_path.with_suffix(".xlsx")
        df.to_excel(excel_path, index=False)
        excel_time = time.time() - excel_start

        # Test DB save
        db_start = time.time()
        storage.save_stock_data(df, formats=[])
        db_time = time.time() - db_start

        total_time = time.time() - start_time

        print(f"[OK] Test completed!")
        print(f"  Records: {len(mock_data):,}")
        print(f"  Total time: {total_time:.2f} seconds")
        print(f"  Throughput: {len(mock_data) / total_time:.0f} records/second")
        print()

        print("Save performance by format:")
        print(f"  CSV:   {csv_time * 1000:.2f} ms")
        print(f"  JSON:  {json_time * 1000:.2f} ms")
        print(f"  Excel: {excel_time * 1000:.2f} ms")
        print(f"  DB:    {db_time * 1000:.2f} ms")
        print()

        print("File sizes:")
        print(f"  CSV:   {csv_path.stat().st_size / 1024:.1f} KB")
        print(f"  JSON:  {json_path.stat().st_size / 1024:.1f} KB")
        print(f"  Excel: {excel_path.stat().st_size / 1024:.1f} KB")
        print()

        return {
            "records": len(mock_data),
            "total_time": total_time,
            "throughput": len(mock_data) / total_time,
            "csv_time": csv_time,
            "json_time": json_time,
            "excel_time": excel_time,
            "db_time": db_time,
        }

    finally:
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)


def test_ecommerce_performance():
    """Test ecommerce crawler performance"""
    print("=" * 70)
    print("E-commerce Data Crawler Performance Test")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()
    start_time = time.time()

    try:
        print("Generating mock product data...")

        # Generate mock product data
        mock_products = []
        for i in range(500):
            mock_products.append(
                {
                    "platform": "JD",
                    "product_id": f"{i:08d}",
                    "name": f"Product {i}",
                    "price": 100.0 + i * 10,
                    "original_price": 120.0 + i * 10,
                    "discount": "8折",
                    "category": "Electronics",
                    "shop_name": f"Shop {i % 10}",
                    "sales_count": 1000 + i * 100,
                    "rating": 4.5 + (i % 5) * 0.1,
                    "url": f"https://item.jd.com/{i}.html",
                }
            )

        df = pd.DataFrame(mock_products)
        storage = DataStorage(temp_dir)

        # Test CSV save
        csv_start = time.time()
        csv_path = Path(temp_dir) / "ecommerce" / f"products_test.csv"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(csv_path, index=False)
        csv_time = time.time() - csv_start

        # Test JSON save
        json_start = time.time()
        json_path = csv_path.with_suffix(".json")
        df.to_json(json_path, orient="records", force_ascii=False)
        json_time = time.time() - json_start

        # Test DB save
        db_start = time.time()
        storage.save_product_data(df, formats=[])
        db_time = time.time() - db_start

        total_time = time.time() - start_time

        print(f"[OK] Test completed!")
        print(f"  Records: {len(mock_products):,}")
        print(f"  Total time: {total_time:.2f} seconds")
        print(f"  Throughput: {len(mock_products) / total_time:.0f} records/second")
        print()

        print("Save performance by format:")
        print(f"  CSV:  {csv_time * 1000:.2f} ms")
        print(f"  JSON: {json_time * 1000:.2f} ms")
        print(f"  DB:   {db_time * 1000:.2f} ms")
        print()

        print("File sizes:")
        print(f"  CSV:  {csv_path.stat().st_size / 1024:.1f} KB")
        print(f"  JSON: {json_path.stat().st_size / 1024:.1f} KB")
        print()

        return {
            "records": len(mock_products),
            "total_time": total_time,
            "throughput": len(mock_products) / total_time,
            "csv_time": csv_time,
            "json_time": json_time,
            "db_time": db_time,
        }

    finally:
        if Path(temp_dir).exists():
            shutil.rmtree(temp_dir)


def test_storage_scalability():
    """Test storage scalability with different data sizes"""
    print("=" * 70)
    print("Storage Scalability Test")
    print("=" * 70)
    print()

    temp_dir = tempfile.mkdtemp()
    storage = DataStorage(temp_dir)

    try:
        data_sizes = [100, 1000, 5000, 10000]

        print("Data size performance test:")
        print(f"{'Records':>10} {'CSV (ms)':>12} {'JSON (ms)':>12} {'SQLite (ms)':>12}")
        print("-" * 50)

        for size in data_sizes:
            # Generate test data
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


def generate_report(financial_result, ecommerce_result):
    """Generate performance report"""
    print("=" * 70)
    print("Performance Test Summary Report")
    print("=" * 70)
    print()

    print("Financial Crawler Performance:")
    print(f"  Throughput: {financial_result['throughput']:.0f} records/second")
    print(f"  Total time: {financial_result['total_time']:.2f} seconds")
    print(f"  Records: {financial_result['records']:,}")
    print()

    print("E-commerce Crawler Performance:")
    print(f"  Throughput: {ecommerce_result['throughput']:.0f} records/second")
    print(f"  Total time: {ecommerce_result['total_time']:.2f} seconds")
    print(f"  Records: {ecommerce_result['records']:,}")
    print()

    print("Performance Rating:")

    # Financial rating
    if financial_result["throughput"] > 500:
        financial_grade = "Excellent ***"
    elif financial_result["throughput"] > 200:
        financial_grade = "Good **"
    else:
        financial_grade = "Average *"

    # E-commerce rating
    if ecommerce_result["throughput"] > 1000:
        ecommerce_grade = "Excellent ***"
    elif ecommerce_result["throughput"] > 500:
        ecommerce_grade = "Good **"
    else:
        ecommerce_grade = "Average *"

    print(f"  Financial: {financial_grade}")
    print(f"  E-commerce: {ecommerce_grade}")
    print()

    print("Recommendations:")
    print("  - CSV format is fastest for data export")
    print("  - Excel format is slower but good for reports")
    print("  - SQLite is efficient for large datasets")
    print("  - Consider batch processing for >10000 records")
    print()


def main():
    """Main function"""
    print("\n" + "#" * 70)
    print("# Universal Data Crawler - Performance Test")
    print("#" * 70 + "\n")

    # Test financial crawler
    financial_result = test_financial_performance()
    print()

    # Test ecommerce crawler
    ecommerce_result = test_ecommerce_performance()
    print()

    # Test storage scalability
    test_storage_scalability()
    print()

    # Generate report
    generate_report(financial_result, ecommerce_result)

    print("=" * 70)
    print("Performance test completed!")
    print("=" * 70)
    print()

    # Save results to file
    results = {
        "timestamp": datetime.now().isoformat(),
        "financial": financial_result,
        "ecommerce": ecommerce_result,
    }

    results_file = Path("performance_test_results.json")
    import json

    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"Results saved to: {results_file}")


if __name__ == "__main__":
    main()
