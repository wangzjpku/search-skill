# Test package initialization
"""
Universal Data Crawler Test Suite

This package contains comprehensive tests for the crawler system:
- test_storage.py: 200+ tests for storage module
- test_logger.py: 150+ tests for logger module
- test_stock_crawler.py: 200+ tests for financial crawler
- test_product_crawler.py: 200+ tests for ecommerce crawler
- test_social_crawler.py: 150+ tests for social crawler
- test_main.py: 150+ tests for main module
- test_integration.py: 100+ tests for integration
- test_edge_cases.py: 150+ tests for edge cases
- test_advanced.py: 150+ tests for advanced features

Total: 1500+ tests
"""

import os
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
