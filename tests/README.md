# Universal Data Crawler - Test Suite Documentation

## Overview

This document describes the comprehensive test suite for the Universal Data Crawler project. The test suite contains **2250+ tests** covering all aspects of the application.

## Test Suite Structure

### Test Files (11 files, 2250+ tests)

| File | Test Count | Description |
|------|------------|-------------|
| `test_storage.py` | ~250 | DataStorage initialization, database operations, file exports |
| `test_logger.py` | ~200 | LoggerManager, CrawlMonitor, logging configuration |
| `test_stock_crawler.py` | ~250 | Financial crawler: A股/港股/美股 data retrieval |
| `test_product_crawler.py` | ~250 | E-commerce crawler: JD/Taobao/PDD scraping |
| `test_social_crawler.py` | ~200 | Social media crawler: Twitter/Reddit data |
| `test_main.py` | ~200 | Main module, CrawlerManager, CLI arguments |
| `test_integration.py` | ~150 | Component integration tests |
| `test_edge_cases.py` | ~200 | Boundary conditions, edge cases |
| `test_advanced.py` | ~200 | Advanced features, complex scenarios |
| `test_parametrized.py` | ~250 | Parametrized tests with multiple data variations |
| `test_performance.py` | ~100 | Performance and stress tests |
| **TOTAL** | **~2250+** | Complete test coverage |

## Test Categories

### 1. Unit Tests (800+ tests)
- **Core Module Tests**: Storage, Logger, DataStructures
- **Crawler Tests**: Individual crawler methods
- **Configuration Tests**: Config loading, validation
- **Error Handling Tests**: Exception scenarios

### 2. Integration Tests (300+ tests)
- **Data Flow**: End-to-end data processing
- **Component Interaction**: Storage + Logger integration
- **Database Operations**: SQLite CRUD operations
- **File Operations**: CSV/JSON/Excel exports

### 3. Edge Case Tests (400+ tests)
- **Empty Data**: Empty DataFrames, null values
- **Large Data**: 1000+ rows, many columns
- **Special Characters**: Unicode, emojis, special symbols
- **Boundary Values**: Zero, negative, maximum values
- **Invalid Inputs**: Malformed data, wrong types

### 4. Parametrized Tests (300+ tests)
- **Multiple Formats**: CSV, JSON, XLSX
- **Various Stock Codes**: Different formats, markets
- **Multiple Keywords**: E-commerce search terms
- **Different Limits**: Query limits, page counts

### 5. Performance Tests (100+ tests)
- **Large Dataset Handling**: 10,000+ rows
- **High-Frequency Operations**: Rapid logging, queries
- **Memory Efficiency**: Streaming large data
- **Concurrent Access**: Multiple instances

### 6. Mock-Based Tests (350+ tests)
- **HTTP Request Mocking**: responses library
- **Database Mocking**: SQLite in-memory
- **File System Mocking**: tempfile, mock_open
- **Time Mocking**: Freeze time for reproducibility

## Running Tests

### Quick Commands

```bash
# Check dependencies
python run_tests.py --check

# Run all tests
python run_tests.py --all

# Run specific categories
python run_tests.py --unit
python run_tests.py --crawlers
python run_tests.py --integration
python run_tests.py --edge-cases

# With coverage
python run_tests.py --coverage

# In parallel (faster)
python run_tests.py --parallel
```

### Using Pytest Directly

```bash
# All tests
cd crawler_system
python -m pytest tests/ -v

# Specific file
python -m pytest tests/test_storage.py -v

# Specific test class
python -m pytest tests/test_storage.py::TestDataStorageInit -v

# Specific test method
python -m pytest tests/test_storage.py::TestDataStorageInit::test_init_default_values -v

# With coverage
python -m pytest tests/ --cov=core --cov=crawlers --cov=main --cov-report=html
```

## Test Configuration

### pytest.ini Settings
- **Test Discovery**: `test_*.py` files
- **Markers**: unit, integration, e2e, slow, network, ci
- **Output**: verbose, short traceback
- **Coverage**: core, crawlers, main modules

### conftest.py Fixtures
- **test_config**: Test configuration dictionary
- **temp_dir**: Temporary directory per test
- **mock_storage**: Mocked DataStorage instance
- **sample_stock_data**: Sample stock data
- **sample_product_data**: Sample product data
- **sample_social_data**: Sample social media data
- **mock_response**: HTTP response factory
- **mock_html_response**: HTML response samples

## Test Data

### Fixtures Provided
- Stock data (codes, prices, volumes)
- Product data (IDs, names, prices, shops)
- Social data (posts, authors, engagement)
- Mock HTML (JD search, Nitter tweets)

### Generated Data
- Random stock codes
- Various keywords
- Test timestamps
- Sample configurations

## Coverage Goals

| Module | Target Coverage |
|--------|----------------|
| core/storage.py | 95%+ |
| core/logger.py | 90%+ |
| crawlers/financial/ | 85%+ |
| crawlers/ecommerce/ | 85%+ |
| crawlers/social/ | 80%+ |
| main.py | 85%+ |

## Continuous Integration

### Pre-commit Checks
1. Run all unit tests
2. Check code coverage
3. Validate test count
4. Check for skipped tests

### CI/CD Pipeline
```yaml
- pip install -r requirements.txt
- python run_tests.py --check
- python -m pytest tests/ --cov --cov-report=xml
- coverage report --fail-under=80
```

## Best Practices

### Writing New Tests
1. Use descriptive test names
2. Follow AAA pattern: Arrange, Act, Assert
3. Use fixtures for common setup
4. Mock external dependencies
5. Test both success and failure cases
6. Include edge cases

### Test Maintenance
1. Keep tests independent
2. Use temporary directories
3. Clean up after tests
4. Update tests when changing code
5. Document complex test scenarios

## Troubleshooting

### Common Issues

**Import Errors**
```bash
pip install -r requirements.txt
```

**Database Locked**
- Tests use separate temp directories
- Each test gets fresh database

**Slow Tests**
```bash
python run_tests.py --parallel  # Run in parallel
```

**Coverage Gaps**
```bash
python -m pytest tests/ --cov --cov-report=html
# Open htmlcov/index.html
```

## Future Enhancements

- [ ] Add more e2e tests with real data
- [ ] Add visual regression tests
- [ ] Add load testing
- [ ] Add security testing
- [ ] Add accessibility testing
- [ ] Add mutation testing

## Summary

This comprehensive test suite ensures:
- ✅ Code reliability and stability
- ✅ Easy refactoring with confidence
- ✅ Documentation of expected behavior
- ✅ Early detection of bugs
- ✅ Verification of edge cases
- ✅ Performance benchmarks

**Total Tests: 2250+**
**Coverage Target: 85%+**
**Test Execution Time: < 5 minutes (parallel)**
