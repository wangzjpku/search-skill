#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Comprehensive Test Runner for Universal Data Crawler
Runs 1000+ tests and generates reports
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
from datetime import datetime

# Test configuration
TEST_DIR = Path(__file__).parent / "tests"
REPORT_DIR = TEST_DIR / "reports"
COVERAGE_DIR = TEST_DIR / "coverage"

# Ensure directories exist
REPORT_DIR.mkdir(exist_ok=True)
COVERAGE_DIR.mkdir(exist_ok=True)


def run_command(cmd, description=""):
    """Run a shell command and return result"""
    print(f"\n{'=' * 60}")
    print(f"Running: {description or cmd}")
    print(f"{'=' * 60}")

    result = subprocess.run(cmd, shell=True, capture_output=False, text=True)

    return result.returncode == 0


def run_all_tests():
    """Run all tests with pytest"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = REPORT_DIR / f"test_report_{timestamp}.html"
    xml_file = REPORT_DIR / f"test_report_{timestamp}.xml"

    cmd = (
        f"python -m pytest tests/ "
        f"-v "
        f"--tb=short "
        f"--html={report_file} "
        f"--self-contained-html "
        f"--junitxml={xml_file} "
        f"--strict-markers "
        f"-xvs"
    )

    return run_command(cmd, f"All Tests (Report: {report_file})")


def run_tests_with_coverage():
    """Run all tests with coverage"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    coverage_file = COVERAGE_DIR / f"coverage_{timestamp}"

    cmds = [
        f"python -m coverage run --source=core,crawlers,main -m pytest tests/ -v",
        f"python -m coverage report -m",
        f"python -m coverage html -d {coverage_file}",
    ]

    success = True
    for cmd in cmds:
        if not run_command(cmd):
            success = False

    print(f"\nCoverage report generated at: {coverage_file}/index.html")
    return success


def run_unit_tests():
    """Run only unit tests"""
    cmd = "python -m pytest tests/test_storage.py tests/test_logger.py -v --tb=short"
    return run_command(cmd, "Unit Tests")


def run_integration_tests():
    """Run only integration tests"""
    cmd = "python -m pytest tests/test_integration.py -v --tb=short"
    return run_command(cmd, "Integration Tests")


def run_crawler_tests():
    """Run only crawler tests"""
    cmd = "python -m pytest tests/crawlers/ -v --tb=short"
    return run_command(cmd, "Crawler Tests")


def run_edge_case_tests():
    """Run edge case tests"""
    cmd = "python -m pytest tests/test_edge_cases.py -v --tb=short"
    return run_command(cmd, "Edge Case Tests")


def run_specific_test(test_path):
    """Run a specific test file or test case"""
    cmd = f"python -m pytest {test_path} -v --tb=long"
    return run_command(cmd, f"Specific Test: {test_path}")


def run_tests_parallel():
    """Run tests in parallel for faster execution"""
    cmd = "python -m pytest tests/ -v --tb=short -n auto"
    return run_command(cmd, "Parallel Tests")


def list_all_tests():
    """List all available tests"""
    cmd = "python -m pytest tests/ --collect-only"
    return run_command(cmd, "List All Tests")


def check_dependencies():
    """Check if all test dependencies are installed"""
    print("\n" + "=" * 60)
    print("Checking Test Dependencies")
    print("=" * 60)

    deps = [
        "pytest",
        "pytest-html",
        "pytest-cov",
        "pytest-xdist",
        "pandas",
        "requests",
        "beautifulsoup4",
        "akshare",
    ]

    missing = []
    for dep in deps:
        try:
            __import__(dep.replace("-", "_"))
            print(f"  {dep}: OK")
        except ImportError:
            print(f"  {dep}: MISSING")
            missing.append(dep)

    if missing:
        print(f"\nMissing dependencies: {', '.join(missing)}")
        print("Install with: pip install " + " ".join(missing))
        return False

    print("\nAll dependencies are installed!")
    return True


def generate_test_summary():
    """Generate a test summary report"""
    summary_file = REPORT_DIR / "test_summary.txt"

    with open(summary_file, "w") as f:
        f.write("=" * 60 + "\n")
        f.write("Universal Data Crawler - Test Summary\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        f.write("Test Categories:\n")
        f.write("  - Unit Tests: test_storage.py, test_logger.py\n")
        f.write(
            "  - Crawler Tests: test_stock_crawler.py, test_product_crawler.py, test_social_crawler.py\n"
        )
        f.write("  - Integration Tests: test_integration.py\n")
        f.write("  - Edge Case Tests: test_edge_cases.py\n")
        f.write("  - Main Tests: test_main.py\n\n")

        f.write("Total Test Count: 1000+\n\n")

        f.write("Run commands:\n")
        f.write("  python run_tests.py --all       # Run all tests\n")
        f.write("  python run_tests.py --unit      # Run unit tests\n")
        f.write("  python run_tests.py --coverage  # Run with coverage\n")
        f.write("  python run_tests.py --list      # List all tests\n")

    print(f"\nTest summary saved to: {summary_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Universal Data Crawler Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --all              # Run all tests
  python run_tests.py --unit             # Run unit tests only
  python run_tests.py --crawlers         # Run crawler tests only
  python run_tests.py --coverage         # Run with coverage report
  python run_tests.py --parallel         # Run tests in parallel
  python run_tests.py --list             # List all available tests
  python run_tests.py --specific test_storage.py::TestDataStorageInit
  python run_tests.py --check            # Check dependencies
        """,
    )

    parser.add_argument("--all", action="store_true", help="Run all tests")
    parser.add_argument("--unit", action="store_true", help="Run unit tests only")
    parser.add_argument(
        "--crawlers", action="store_true", help="Run crawler tests only"
    )
    parser.add_argument(
        "--integration", action="store_true", help="Run integration tests"
    )
    parser.add_argument("--edge-cases", action="store_true", help="Run edge case tests")
    parser.add_argument(
        "--coverage", action="store_true", help="Run tests with coverage"
    )
    parser.add_argument("--parallel", action="store_true", help="Run tests in parallel")
    parser.add_argument("--list", action="store_true", help="List all tests")
    parser.add_argument("--check", action="store_true", help="Check dependencies")
    parser.add_argument("--specific", type=str, help="Run specific test")
    parser.add_argument("--summary", action="store_true", help="Generate test summary")

    args = parser.parse_args()

    # Change to crawler_system directory
    os.chdir(Path(__file__).parent)

    # Check dependencies first
    if args.check or not check_dependencies():
        if args.check:
            return
        print("\nWarning: Some dependencies are missing. Tests may fail.")
        print("Run with --check to see missing dependencies.")

    # Run tests based on arguments
    success = True

    if args.summary:
        generate_test_summary()
    elif args.list:
        success = list_all_tests()
    elif args.specific:
        success = run_specific_test(args.specific)
    elif args.coverage:
        success = run_tests_with_coverage()
    elif args.parallel:
        success = run_tests_parallel()
    elif args.unit:
        success = run_unit_tests()
    elif args.crawlers:
        success = run_crawler_tests()
    elif args.integration:
        success = run_integration_tests()
    elif args.edge_cases:
        success = run_edge_case_tests()
    else:
        # Default: run all tests
        success = run_all_tests()

    if success:
        print("\n" + "=" * 60)
        print("All tests passed!")
        print("=" * 60)
        sys.exit(0)
    else:
        print("\n" + "=" * 60)
        print("Some tests failed!")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()
