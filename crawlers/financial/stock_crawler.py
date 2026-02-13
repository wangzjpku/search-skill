"""
股票金融数据爬虫 - 增强版
使用AKShare库获取A股、港股、美股数据
支持实时行情、历史数据、技术指标、资金流向
支持代理和备用数据源
"""

import sys
import time
import logging
import random
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, List, Dict

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    import akshare as ak
    import pandas as pd
    import numpy as np
except ImportError as e:
    print(f"错误: 缺少必要的库 - {e}")
    print("请运行: pip install akshare pandas numpy")
    sys.exit(1)

from core.storage import DataStorage

# 设置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


class StockCrawler:
    """股票数据爬虫 - 增强版，支持代理和多数据源"""

    # 备用数据源API
    BACKUP_APIS = {
        "sina": "https://hq.sinajs.cn/list={}",
        "tencent": "https://web.sqt.gtimg.cn/q={}",
    }

    def __init__(self, config=None, storage=None):
        self.config = config or {}
        # 如果提供了 storage 实例则使用，否则创建新的
        self.storage = storage if storage is not None else DataStorage()
        self.stock_codes = self.config.get("stock_codes", [])
        self.markets = self.config.get("markets", ["A股"])
        self.data_types = self.config.get("data_types", ["实时行情", "历史数据"])
        self.retry_times = self.config.get("retry_times", 3)
        self.request_delay = self.config.get("request_delay", 1)
        self.timeout = self.config.get("timeout", 15)

        # 代理配置
        self.proxy_enabled = self.config.get("proxy", {}).get("enabled", False)
        self.proxy_pool = self.config.get("proxy", {}).get("pool", [])

        # User-Agent池
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0",
        ]

    def _get_headers(self) -> Dict:
        """获取随机请求头"""
        return {
            "User-Agent": random.choice(self.user_agents),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }

    def _get_proxies(self) -> Optional[Dict]:
        """获取代理（如果启用）"""
        if not self.proxy_enabled or not self.proxy_pool:
            return None
        proxy = random.choice(self.proxy_pool)
        if not proxy.startswith("http"):
            proxy = f"http://{proxy}"
        return {"http": proxy, "https": proxy}

    def safe_request(self, func, *args, **kwargs):
        """带重试机制的安全请求"""
        last_result = None
        for i in range(self.retry_times):
            try:
                time.sleep(self.request_delay)
                result = func(*args, **kwargs)
                last_result = result
                if result is not None and not (
                    isinstance(result, pd.DataFrame) and result.empty
                ):
                    return result
            except Exception as e:
                logger.warning(f"请求失败 ({i + 1}/{self.retry_times}): {e}")
                if i == self.retry_times - 1:
                    logger.error(f"请求最终失败: {e}")
                    return None
                time.sleep(2**i)  # 指数退避
        # Return empty DataFrame if that's what we got after all retries
        if isinstance(last_result, pd.DataFrame):
            return last_result
        return None

    def get_stock_data_sina(self, codes: List[str]) -> pd.DataFrame:
        """
        使用新浪财经API获取股票数据（备用数据源）

        Args:
            codes: 股票代码列表

        Returns:
            股票数据DataFrame
        """
        import requests

        results = []
        # 新浪财经API格式：sh000001, sz000001 等
        sina_codes = []
        for code in codes:
            if code.startswith("6"):
                sina_codes.append(f"sh{code}")
            else:
                sina_codes.append(f"sz{code}")

        # 批量请求（每次最多50个）
        batch_size = 50
        for i in range(0, len(sina_codes), batch_size):
            batch = sina_codes[i : i + batch_size]
            codes_str = ",".join(batch)
            url = f"https://hq.sinajs.cn/list={codes_str}"

            try:
                headers = self._get_headers()
                headers["Referer"] = "https://finance.sina.com.cn/"
                headers["Host"] = "hq.sinajs.cn"

                response = requests.get(
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    proxies=self._get_proxies(),
                )

                if response.status_code == 200:
                    # 尝试多种编码
                    try:
                        response.encoding = "gbk"
                    except:
                        response.encoding = "utf-8"

                    lines = response.text.strip().split("\n")

                    for line in lines:
                        if "=" not in line:
                            continue
                        try:
                            code_part = line.split("=")[0].split("hq_str_")[-1]
                            data_part = line.split('"')[1]
                            if not data_part:
                                continue

                            fields = data_part.split(",")
                            if len(fields) >= 32:
                                results.append(
                                    {
                                        "code": code_part[2:],  # 去掉sh/sz前缀
                                        "name": fields[0],
                                        "open": float(fields[1]) if fields[1] else 0,
                                        "last_close": float(fields[2])
                                        if fields[2]
                                        else 0,
                                        "price": float(fields[3]) if fields[3] else 0,
                                        "high": float(fields[4]) if fields[4] else 0,
                                        "low": float(fields[5]) if fields[5] else 0,
                                        "volume": int(float(fields[8]))
                                        if fields[8]
                                        else 0,
                                        "amount": float(fields[9]) if fields[9] else 0,
                                        "date": fields[30],
                                        "time": fields[31],
                                        "market": "A股",
                                    }
                                )
                        except (ValueError, IndexError) as e:
                            logger.debug(f"解析新浪数据失败: {e}")
                            continue

                else:
                    logger.warning(f"新浪API返回状态码: {response.status_code}")

            except Exception as e:
                logger.warning(f"新浪财经API请求失败: {e}")

            time.sleep(0.3)  # 避免请求过快

        return pd.DataFrame(results) if results else pd.DataFrame()

    def get_stock_data_tencent(self, codes: List[str]) -> pd.DataFrame:
        """
        使用腾讯财经API获取股票数据（备用数据源）

        Args:
            codes: 股票代码列表

        Returns:
            股票数据DataFrame
        """
        import requests

        results = []
        # 腾讯财经API格式：sh000001, sz000001 等
        tencent_codes = []
        for code in codes:
            if code.startswith("6"):
                tencent_codes.append(f"sh{code}")
            else:
                tencent_codes.append(f"sz{code}")

        codes_str = ",".join(tencent_codes)
        url = f"https://web.sqt.gtimg.cn/q={codes_str}"

        try:
            headers = self._get_headers()
            response = requests.get(
                url, headers=headers, timeout=self.timeout, proxies=self._get_proxies()
            )

            if response.status_code == 200:
                response.encoding = "gbk"
                lines = response.text.strip().split("\n")

                for line in lines:
                    if "~" not in line:
                        continue
                    try:
                        parts = line.split("~")
                        if len(parts) >= 45:
                            results.append(
                                {
                                    "code": parts[2],
                                    "name": parts[1],
                                    "price": float(parts[3]) if parts[3] else 0,
                                    "last_close": float(parts[4]) if parts[4] else 0,
                                    "open": float(parts[5]) if parts[5] else 0,
                                    "volume": int(float(parts[6])) if parts[6] else 0,
                                    "high": float(parts[33]) if parts[33] else 0,
                                    "low": float(parts[34]) if parts[34] else 0,
                                    "amount": float(parts[37]) if parts[37] else 0,
                                    "market": "A股",
                                }
                            )
                    except (ValueError, IndexError) as e:
                        logger.debug(f"解析腾讯数据失败: {e}")
                        continue

        except Exception as e:
            logger.warning(f"腾讯财经API请求失败: {e}")

        return pd.DataFrame(results) if results else pd.DataFrame()

    def get_a_share_list(self):
        """获取A股股票列表"""
        try:
            df = self.safe_request(ak.stock_zh_a_spot_em)
            return df
        except Exception as e:
            logger.warning(f"获取A股列表失败（AKShare不可用）: {e}")
            # 返回空的DataFrame，让后续代码使用默认股票列表
            return pd.DataFrame()

    def get_hk_share_list(self):
        """获取港股列表"""
        return self.safe_request(ak.stock_hk_spot_em)

    def get_us_share_list(self):
        """获取美股列表"""
        return self.safe_request(ak.stock_us_spot_em)

    def get_stock_history(self, code, market="A股", start_date=None, end_date=None):
        """获取个股历史数据"""
        if start_date is None:
            start_date = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")
        if end_date is None:
            end_date = datetime.now().strftime("%Y%m%d")

        try:
            if market == "A股":
                df = self.safe_request(
                    ak.stock_zh_a_hist,
                    symbol=code,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                    adjust="qfq",
                )
                if df is not None:
                    df["code"] = code
                    df["market"] = "A股"
                    return df
            elif market == "港股":
                df = self.safe_request(
                    ak.stock_hk_hist,
                    symbol=code,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                )
                if df is not None:
                    df["code"] = code
                    df["market"] = "港股"
                    return df
            elif market == "美股":
                df = self.safe_request(
                    ak.stock_us_hist,
                    symbol=code,
                    period="daily",
                    start_date=start_date,
                    end_date=end_date,
                )
                if df is not None:
                    df["code"] = code
                    df["market"] = "美股"
                    return df
        except Exception as e:
            logger.error(f"获取{code}历史数据失败: {e}")

        return pd.DataFrame()

    def get_stock_individual_info(self, code):
        """获取个股基本信息"""
        try:
            info = ak.stock_individual_info_em(symbol=code)
            return info
        except Exception as e:
            logger.error(f"获取{code}基本信息失败: {e}")
            return pd.DataFrame()

    def get_financial_data(self, code):
        """获取财务数据"""
        financial_data = {}

        # 主要财务指标
        try:
            df = self.safe_request(ak.stock_financial_analysis_indicator, symbol=code)
            if df is not None:
                financial_data["main_indicators"] = df
        except Exception as e:
            logger.error(f"获取{code}主要财务指标失败: {e}")

        # 资产负债表
        try:
            df = self.safe_request(ak.stock_balance_sheet_by_report_em, symbol=code)
            if df is not None:
                financial_data["balance_sheet"] = df
        except Exception as e:
            logger.error(f"获取{code}资产负债表失败: {e}")

        # 利润表
        try:
            df = self.safe_request(ak.stock_profit_sheet_by_report_em, symbol=code)
            if df is not None:
                financial_data["profit_sheet"] = df
        except Exception as e:
            logger.error(f"获取{code}利润表失败: {e}")

        return financial_data

    def get_news(self, code):
        """获取个股新闻"""
        try:
            df = self.safe_request(ak.stock_news_em, symbol=code)
            if df is not None:
                df["code"] = code
                return df
        except Exception as e:
            logger.error(f"获取{code}新闻失败: {e}")
        return pd.DataFrame()

    def get_realtime_spot(self):
        """获取实时行情 - 支持主API和备用API自动切换"""
        all_data = []

        if "A股" in self.markets:
            logger.info("正在获取A股实时行情...")
            df = None

            # 首先尝试获取股票列表
            stock_list = self.stock_codes
            if not stock_list:
                try:
                    stock_list_df = self.get_a_share_list()
                    if stock_list_df is not None and not stock_list_df.empty:
                        # 获取前100只股票
                        stock_list = stock_list_df["代码"].head(100).tolist() if "代码" in stock_list_df.columns else stock_list_df["symbol"].head(100).tolist()
                        logger.info(f"获取到股票列表: {len(stock_list)} 只")
                except Exception as e:
                    logger.warning(f"获取股票列表失败: {e}")
                    # 使用默认股票列表
                    stock_list = ["000001", "000002", "600000", "600519", "000858", "601318", "600036", "601398", "601939", "600036"]

            # 优先使用新浪财经API（更稳定）
            if stock_list:
                logger.info(f"使用新浪财经API获取 {len(stock_list)} 只股票数据...")
                try:
                    df = self.get_stock_data_sina(stock_list)
                    if df is not None and not df.empty:
                        df["market"] = "A股"
                        all_data.append(df)
                        logger.info(f"获取到 {len(df)} 条A股数据 (新浪API)")
                    else:
                        logger.warning("新浪API返回空数据")
                except Exception as e:
                    logger.warning(f"新浪API失败: {e}")

                # 新浪失败，尝试腾讯
                if df is None or (isinstance(df, pd.DataFrame) and df.empty):
                    logger.info("尝试使用腾讯财经API获取A股数据...")
                    try:
                        df = self.get_stock_data_tencent(stock_list)
                        if df is not None and not df.empty:
                            df["market"] = "A股"
                            all_data.append(df)
                            logger.info(f"获取到 {len(df)} 条A股数据 (腾讯API)")
                    except Exception as e:
                        logger.error(f"所有API均失败: {e}")

        if "港股" in self.markets:
            logger.info("正在获取港股实时行情...")
            try:
                df = self.get_hk_share_list()
                if df is not None:
                    df["market"] = "港股"
                    all_data.append(df)
                    logger.info(f"获取到 {len(df)} 条港股数据")
            except Exception as e:
                logger.error(f"获取港股行情失败: {e}")

        if "美股" in self.markets:
            logger.info("正在获取美股实时行情...")
            try:
                df = self.get_us_share_list()
                if df is not None:
                    df["market"] = "美股"
                    all_data.append(df)
                    logger.info(f"获取到 {len(df)} 条美股数据")
            except Exception as e:
                logger.error(f"获取美股行情失败: {e}")

        if all_data:
            return pd.concat(all_data, ignore_index=True)
        return pd.DataFrame()

    def get_sector_data(self):
        """获取行业板块数据"""
        sector_data = {}

        try:
            # 行业板块行情
            df = self.safe_request(ak.stock_board_industry_name_em)
            if df is not None:
                sector_data["industry"] = df
                logger.info(f"获取到 {len(df)} 个行业板块")
        except Exception as e:
            logger.error(f"获取行业板块失败: {e}")

        try:
            # 概念板块行情
            df = self.safe_request(ak.stock_board_concept_name_em)
            if df is not None:
                sector_data["concept"] = df
                logger.info(f"获取到 {len(df)} 个概念板块")
        except Exception as e:
            logger.error(f"获取概念板块失败: {e}")

        return sector_data

    def get_market_sentiment(self):
        """获取市场情绪数据"""
        sentiment_data = {}

        try:
            # 涨停股统计
            df = self.safe_request(
                ak.stock_zt_pool_em, date=datetime.now().strftime("%Y%m%d")
            )
            if df is not None:
                sentiment_data["limit_up"] = df
        except Exception as e:
            logger.error(f"获取涨停股失败: {e}")

        try:
            # 跌停股统计
            df = self.safe_request(
                ak.stock_zt_pool_dtgc_em, date=datetime.now().strftime("%Y%m%d")
            )
            if df is not None:
                sentiment_data["limit_down"] = df
        except Exception as e:
            logger.error(f"获取跌停股失败: {e}")

        return sentiment_data

    def run_full_crawl(self):
        """运行完整爬取"""
        print("=" * 60)
        print("开始爬取金融数据...")
        print("=" * 60)

        start_time = datetime.now()
        all_data = []
        total_records = 0

        # 1. 获取实时行情
        if "实时行情" in self.data_types:
            print("\n【1/4】获取实时行情数据...")
            spot_data = self.get_realtime_spot()
            if not spot_data.empty:
                all_data.append(spot_data)
                total_records += len(spot_data)
                print(f"✓ 实时行情数据: {len(spot_data)} 条")
            else:
                print("✗ 实时行情数据获取失败")

        # 2. 获取板块数据
        if "板块数据" in self.data_types:
            print("\n【2/4】获取板块数据...")
            sector_data = self.get_sector_data()
            for key, df in sector_data.items():
                if not df.empty:
                    df["data_type"] = key
                    all_data.append(df)
                    total_records += len(df)
                    print(f"✓ {key}板块: {len(df)} 条")

        # 3. 获取指定股票的历史数据
        if "历史数据" in self.data_types and self.stock_codes:
            print(f"\n【3/4】获取{len(self.stock_codes)}只股票历史数据...")
            for i, code in enumerate(self.stock_codes, 1):
                print(f"  [{i}/{len(self.stock_codes)}] 正在获取 {code}...", end=" ")
                hist_data = self.get_stock_history(code, "A股")
                if not hist_data.empty:
                    all_data.append(hist_data)
                    total_records += len(hist_data)
                    print(f"✓ {len(hist_data)}条")
                else:
                    print("✗ 失败")
                time.sleep(0.5)

        # 4. 获取市场情绪
        if "市场情绪" in self.data_types:
            print("\n【4/4】获取市场情绪数据...")
            sentiment_data = self.get_market_sentiment()
            for key, df in sentiment_data.items():
                if not df.empty:
                    df["data_type"] = key
                    all_data.append(df)
                    total_records += len(df)
                    print(f"✓ {key}: {len(df)} 条")

        # 合并并保存数据
        print("\n" + "-" * 60)
        print("正在保存数据...")

        if all_data:
            try:
                combined_df = pd.concat(all_data, ignore_index=True, sort=False)
                saved_files = self.storage.save_stock_data(
                    combined_df,
                    formats=self.config.get("output_format", ["csv", "json"]),
                )

                print(f"\n✓ 数据已保存到:")
                for f in saved_files:
                    print(f"    - {f}")

                # 记录日志
                self.storage.log_crawl(
                    crawler_type="financial",
                    status="success",
                    records_count=total_records,
                    message=f"保存文件: {', '.join(saved_files)}",
                    start_time=start_time,
                )

                print(f"\n✓ 总计获取: {total_records} 条数据")
                print("=" * 60)
                return True

            except Exception as e:
                logger.error(f"保存数据失败: {e}")
                self.storage.log_crawl(
                    crawler_type="financial",
                    status="failed",
                    records_count=0,
                    message=f"保存失败: {e}",
                    start_time=start_time,
                )
                return False
        else:
            print("\n✗ 未获取到任何数据")
            self.storage.log_crawl(
                crawler_type="financial",
                status="failed",
                records_count=0,
                message="未获取到数据",
                start_time=start_time,
            )
            return False

    def run_quick_spot(self):
        """快速获取实时行情"""
        print("获取实时行情...")
        start_time = datetime.now()

        data = self.get_realtime_spot()
        if not data.empty:
            saved_files = self.storage.save_stock_data(data, formats=["csv", "json"])
            print(f"已保存 {len(data)} 条实时行情数据")

            self.storage.log_crawl(
                crawler_type="financial_spot",
                status="success",
                records_count=len(data),
                start_time=start_time,
            )
            return saved_files
        return []


def main():
    """独立运行入口"""
    print("股票数据爬虫启动...")

    # 默认配置
    config = {
        "stock_codes": ["000001", "000002", "600519", "000858"],
        "markets": ["A股", "港股", "美股"],
        "data_types": ["实时行情", "历史数据"],
        "output_format": ["csv", "json"],
        "retry_times": 3,
        "request_delay": 1,
    }

    crawler = StockCrawler(config)
    crawler.run_full_crawl()

    print("\n爬虫运行完成！")


if __name__ == "__main__":
    main()
