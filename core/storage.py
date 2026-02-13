"""
统一数据存储管理模块
支持CSV、JSON、Excel、SQLite多种格式
"""

import os
import json
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Union
import logging

# 设置日志
logger = logging.getLogger(__name__)

# 有效的表名白名单 - 防止SQL注入
VALID_TABLES = frozenset(["stock_data", "products", "social_posts", "crawl_logs"])

# 表字段映射 - 定义每个表的合法字段
TABLE_COLUMNS = {
    "stock_data": ["id", "code", "name", "market", "trade_date", "open", "high", "low",
                   "close", "volume", "amount", "change_pct", "created_at"],
    "products": ["id", "platform", "product_id", "name", "price", "original_price",
                 "discount", "category", "shop_name", "sales_count", "rating", "url", "crawl_time"],
    "social_posts": ["id", "platform", "post_id", "author", "content", "keywords",
                    "likes", "shares", "comments", "publish_time", "url", "crawl_time"],
    "crawl_logs": ["id", "crawler_type", "status", "records_count", "message", "start_time", "end_time"]
}


def _validate_table_name(table: str) -> str:
    """验证表名是否有效，防止SQL注入"""
    if table not in VALID_TABLES:
        raise ValueError(f"Invalid table name: {table}. Must be one of: {VALID_TABLES}")
    return table


def _validate_dataframe(df: pd.DataFrame, table: str) -> pd.DataFrame:
    """
    验证并清理数据框，只保留合法字段

    Args:
        df: 输入数据框
        table: 表名

    Returns:
        清理后的数据框
    """
    if df is None or df.empty:
        return df

    valid_cols = TABLE_COLUMNS.get(table, [])
    if not valid_cols:
        return df

    # 只保留合法字段
    valid_columns = [col for col in df.columns if col in valid_cols]

    if not valid_columns:
        logger.warning(f"No valid columns for table {table}")
        return pd.DataFrame()

    return df[valid_columns].copy()


class DataStorage:
    """统一数据存储管理器"""

    def __init__(self, output_dir="output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 创建子目录
        (self.output_dir / "financial").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "ecommerce").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "social").mkdir(parents=True, exist_ok=True)
        (self.output_dir / "logs").mkdir(parents=True, exist_ok=True)

        # 初始化SQLite数据库
        self.db_path = self.output_dir / "data.db"
        self.init_database()

        # 数据库连接缓存
        self._db_conn = None

    def _get_connection(self) -> sqlite3.Connection:
        """获取数据库连接（使用缓存）"""
        if self._db_conn is None:
            self._db_conn = sqlite3.connect(self.db_path, check_same_thread=False)
        return self._db_conn

    def close(self):
        """关闭数据库连接"""
        if self._db_conn:
            self._db_conn.close()
            self._db_conn = None

    def __del__(self):
        """析构时确保关闭连接"""
        self.close()

    def init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # 股票数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT NOT NULL,
                name TEXT,
                market TEXT,
                trade_date TEXT,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL,
                amount REAL,
                change_pct REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(code, trade_date)
            )
        """)

        # 电商商品表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT,
                product_id TEXT,
                name TEXT,
                price REAL,
                original_price REAL,
                discount TEXT,
                category TEXT,
                shop_name TEXT,
                sales_count INTEGER,
                rating REAL,
                url TEXT,
                crawl_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 社交媒体数据表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS social_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform TEXT,
                post_id TEXT,
                author TEXT,
                content TEXT,
                keywords TEXT,
                likes INTEGER,
                shares INTEGER,
                comments INTEGER,
                publish_time TEXT,
                url TEXT,
                crawl_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 爬虫运行日志表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS crawl_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                crawler_type TEXT,
                status TEXT,
                records_count INTEGER,
                message TEXT,
                start_time TIMESTAMP,
                end_time TIMESTAMP
            )
        """)

        conn.commit()
        conn.close()

    def _save_to_file(self, df: pd.DataFrame, subdir: str, formats: List[str]) -> List[str]:
        """
        保存数据到文件（CSV/JSON/Excel）

        Args:
            df: 数据框
            subdir: 子目录名
            formats: 格式列表

        Returns:
            保存的文件路径列表
        """
        if df is None:
            return []

        # 即使是空DataFrame也保存文件（保持兼容性）
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        saved_files = []
        subdir_path = self.output_dir / subdir

        try:
            if "csv" in formats:
                filename = f"{subdir}_{timestamp}.csv"
                # 根据子目录确定文件名
                if subdir == "financial":
                    filename = f"stock_data_{timestamp}.csv"
                elif subdir == "ecommerce":
                    filename = f"products_{timestamp}.csv"
                elif subdir == "social":
                    filename = f"social_posts_{timestamp}.csv"

                filepath = subdir_path / filename
                df.to_csv(filepath, index=False, encoding="utf-8-sig")
                saved_files.append(str(filepath))

            if "json" in formats:
                filename = f"{subdir}_{timestamp}.json"
                if subdir == "financial":
                    filename = f"stock_data_{timestamp}.json"
                elif subdir == "ecommerce":
                    filename = f"products_{timestamp}.json"
                elif subdir == "social":
                    filename = f"social_posts_{timestamp}.json"

                filepath = subdir_path / filename
                df.to_json(filepath, orient="records", force_ascii=False, indent=2)
                saved_files.append(str(filepath))

            if "xlsx" in formats:
                filename = f"{subdir}_{timestamp}.xlsx"
                if subdir == "financial":
                    filename = f"stock_data_{timestamp}.xlsx"
                elif subdir == "ecommerce":
                    filename = f"products_{timestamp}.xlsx"
                elif subdir == "social":
                    filename = f"social_posts_{timestamp}.xlsx"

                filepath = subdir_path / filename
                df.to_excel(filepath, index=False, engine="openpyxl")
                saved_files.append(str(filepath))

        except Exception as e:
            logger.error(f"保存文件失败: {e}")

        return saved_files

    def _save_to_sqlite(self, df: pd.DataFrame, table: str) -> bool:
        """
        保存数据到SQLite

        Args:
            df: 数据框
            table: 表名

        Returns:
            是否成功
        """
        if df is None:
            return False

        # 空DataFrame不保存到SQLite，但不算失败
        if df.empty:
            return True

        _validate_table_name(table)

        # 验证并清理数据
        df_clean = _validate_dataframe(df, table)
        if df_clean.empty:
            return False

        conn = self._get_connection()
        try:
            df_clean.to_sql(table, conn, if_exists="append", index=False)
            return True
        except (sqlite3.Error, pd.errors.DatabaseError, ValueError) as e:
            logger.warning(f"保存到SQLite失败: {e}")
            return False

    def save_data(self, data, table: str, subdir: str, formats: List[str]) -> List[str]:
        """
        通用保存方法

        Args:
            data: 数据（list或DataFrame）
            table: SQLite表名
            subdir: 输出子目录
            formats: 输出格式

        Returns:
            保存的文件路径列表
        """
        # 转换为DataFrame
        df = pd.DataFrame(data) if isinstance(data, list) else data

        if df is None:
            logger.warning(f"没有数据可保存到 {table}")
            return []

        # 保存到文件（即使是空DataFrame也保存，保持兼容性）
        saved_files = self._save_to_file(df, subdir, formats)

        # 保存到SQLite（空DataFrame不保存）
        self._save_to_sqlite(df, table)

        return saved_files

    def save_stock_data(self, data, formats=["csv", "json"]):
        """保存股票数据"""
        return self.save_data(data, "stock_data", "financial", formats)

    def save_product_data(self, data, formats=["csv", "json"]):
        """保存电商商品数据"""
        return self.save_data(data, "products", "ecommerce", formats)

    def save_social_data(self, data, formats=["csv", "json"]):
        """保存社交媒体数据"""
        return self.save_data(data, "social_posts", "social", formats)

    def log_crawl(
        self, crawler_type, status, records_count, message="", start_time=None
    ):
        """记录爬虫运行日志"""
        end_time = datetime.now()

        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO crawl_logs (crawler_type, status, records_count, message, start_time, end_time)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
            (crawler_type, status, records_count, message, start_time, end_time),
        )

        conn.commit()

    def query_data(self, table, limit=100):
        """查询数据"""
        _validate_table_name(table)
        if not isinstance(limit, int) or limit < 0:
            raise ValueError(f"Invalid limit: {limit}. Must be a non-negative integer.")

        conn = self._get_connection()
        df = pd.read_sql_query(
            f"SELECT * FROM {table} ORDER BY id DESC LIMIT ?", conn, params=[limit]
        )
        return df

    def export_to_excel(self, tables=None):
        """导出所有数据到Excel（每个表一个sheet）"""
        if tables is None:
            tables = ["stock_data", "products", "social_posts", "crawl_logs"]

        # 验证所有表名
        for table in tables:
            _validate_table_name(table)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = self.output_dir / f"all_data_{timestamp}.xlsx"

        conn = self._get_connection()

        sheet_count = 0
        with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
            for table in tables:
                try:
                    df = pd.read_sql_query(f"SELECT * FROM {table}", conn)
                    if not df.empty:
                        df.to_excel(writer, sheet_name=table, index=False)
                        sheet_count += 1
                except (sqlite3.Error, pd.errors.DatabaseError):
                    pass

            # Ensure at least one sheet exists
            if sheet_count == 0:
                pd.DataFrame({"message": ["No data available"]}).to_excel(
                    writer, sheet_name="Empty", index=False
                )

        return str(filepath)

    def get_table_count(self, table: str) -> int:
        """获取表的记录数"""
        _validate_table_name(table)
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        return cursor.fetchone()[0]

    def backup_database(self, backup_dir: Optional[Path] = None) -> str:
        """
        备份数据库

        Args:
            backup_dir: 备份目录，默认为 output/backup

        Returns:
            备份文件路径
        """
        if backup_dir is None:
            backup_dir = self.output_dir / "backup"

        backup_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = backup_dir / f"data_backup_{timestamp}.db"

        # 关闭当前连接
        self.close()

        # 复制数据库文件
        import shutil
        shutil.copy2(self.db_path, backup_path)

        logger.info(f"数据库已备份到: {backup_path}")
        return str(backup_path)
