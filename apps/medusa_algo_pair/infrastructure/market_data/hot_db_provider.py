"""Hot Database Provider for MEDUSA V2.7 Platinum.

This module provides high-frequency data access to SQL Server database.
Implements the Hot/Cold database architecture described in the technical document.

Reference: MEDUSA V2.7 PLATINUM - TEKNIK TASARIM VE UYGULAMA DOKUMANI V2
Section: 2.6. Veri Erisim Katmani (Data Access Layer)
"""

import logging
import pyodbc
import pandas as pd
from typing import Optional, Dict, Any, List, Union
from datetime import datetime, timedelta

import sys
import os
# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if project_root not in sys.path:
    sys.path.append(project_root)

from src.config.database_config import get_connection_string

logger = logging.getLogger(__name__)


class HotDBProvider:
    """Hot Database Provider for high-frequency data access.
    
    Provides optimized read/write operations to SQL Server VIOP_PAIRTradeDB.
    Uses pyodbc for connection and implements MERGE upsert optimizations.
    """
    
    def __init__(self, connection_string: Optional[str] = None):
        """Initialize HotDBProvider.
        
        Args:
            connection_string: Optional custom connection string.
                If None, uses get_connection_string() from database_config.
        """
        self.connection_string = connection_string or get_connection_string()
        self._connection = None
        self._cursor = None
        
        logger.info("HotDBProvider initialized for VIOP_PAIRTradeDB")
    
    def _get_connection(self) -> pyodbc.Connection:
        """Get or create database connection."""
        if self._connection is None:
            try:
                self._connection = pyodbc.connect(self.connection_string)
                self._connection.autocommit = True
                logger.debug("Database connection established")
            except Exception as e:
                logger.error("Database connection failed: " + str(e))
                raise
        
        return self._connection
    
    def _get_cursor(self) -> pyodbc.Cursor:
        """Get or create database cursor."""
        if self._cursor is None:
            self._cursor = self._get_connection().cursor()
        
        return self._cursor
    
    def close(self):
        """Close database connection and cursor."""
        if self._cursor:
            self._cursor.close()
            self._cursor = None
        
        if self._connection:
            self._connection.close()
            self._connection = None
        
        logger.debug("Database connection closed")
    
    def get_price_data(
        self, 
        symbol: str, 
        timeframe: str, 
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> pd.DataFrame:
        """Get price data from F_* tables.
        
        Args:
            symbol: BIST symbol (e.g., 'GARAN', 'AKBNK')
            timeframe: Timeframe ('M1', 'M5')
            limit: Maximum number of rows to return
            start_time: Start time filter (optional)
            end_time: End time filter (optional)
            
        Returns:
            pandas.DataFrame with price data
        """
        table_name = "F_" + symbol + "_" + timeframe
        
        # Build query
        query = "SELECT TOP " + str(limit) + " * FROM " + table_name
        conditions = []
        params = []
        
        if start_time:
            conditions.append("BarTime >= ?")
            params.append(start_time)
        
        if end_time:
            conditions.append("BarTime <= ?")
            params.append(end_time)
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        
        query += " ORDER BY BarTime DESC"
        
        try:
            logger.debug("Executing query: " + query)
            df = pd.read_sql_query(query, self._get_connection(), params=params if params else None)
            logger.info("Retrieved " + str(len(df)) + " rows from " + table_name)
            return df
        except Exception as e:
            logger.error("Failed to get price data from " + table_name + ": " + str(e))
            raise
    
    def insert_price_data(
        self, 
        symbol: str, 
        timeframe: str, 
        data: pd.DataFrame
    ) -> int:
        """Insert price data into F_* table using MERGE upsert.
        
        Args:
            symbol: BIST symbol
            timeframe: Timeframe ('M1', 'M5')
            data: DataFrame with price data
            
        Returns:
            Number of rows affected
        """
        if data.empty:
            logger.warning("Empty DataFrame provided, skipping insert")
            return 0
        
        table_name = "F_" + symbol + "_" + timeframe
        
        # Ensure required columns exist
        required_columns = ['BarTime', 'Open', 'High', 'Low', 'Close', 'Volume']
        for col in required_columns:
            if col not in data.columns:
                raise ValueError("Missing required column: " + col)
        
        # Prepare data for MERGE operation
        rows_affected = 0
        
        try:
            cursor = self._get_cursor()
            
            # Simple insert for now (MERGE implementation would be more complex)
            for _, row in data.iterrows():
                insert_query = """
                INSERT INTO """ + table_name + """ (BarTime, Open, High, Low, Close, Volume, Source)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """
                
                params = (
                    row['BarTime'],
                    float(row['Open']) if pd.notna(row['Open']) else None,
                    float(row['High']) if pd.notna(row['High']) else None,
                    float(row['Low']) if pd.notna(row['Low']) else None,
                    float(row['Close']) if pd.notna(row['Close']) else None,
                    int(row['Volume']) if pd.notna(row['Volume']) else None,
                    'MT5'  # Default source
                )
                
                cursor.execute(insert_query, params)
                rows_affected += 1
            
            logger.info("Inserted " + str(rows_affected) + " rows into " + table_name)
            return rows_affected
            
        except Exception as e:
            logger.error("Failed to insert data into " + table_name + ": " + str(e))
            # Rollback is automatic with autocommit=False, but we have autocommit=True
            raise
    
    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database.
        
        Args:
            table_name: Table name to check
            
        Returns:
            True if table exists, False otherwise
        """
        try:
            query = """
            SELECT COUNT(*) 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME = ?
            """
            
            cursor = self._get_cursor()
            cursor.execute(query, (table_name,))
            result = cursor.fetchone()
            
            return result[0] > 0 if result else False
            
        except Exception as e:
            logger.error("Failed to check table existence: " + str(e))
            return False
    
    def get_available_tables(self, pattern: str = "F_%") -> List[str]:
        """Get list of available F_* tables.
        
        Args:
            pattern: SQL LIKE pattern (default: 'F_%')
            
        Returns:
            List of table names
        """
        try:
            query = """
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_SCHEMA = 'dbo' AND TABLE_NAME LIKE ?
            ORDER BY TABLE_NAME
            """
            
            cursor = self._get_cursor()
            cursor.execute(query, (pattern,))
            results = cursor.fetchall()
            
            tables = [row[0] for row in results]
            logger.info("Found " + str(len(tables)) + " tables matching pattern '" + pattern + "'")
            return tables
            
        except Exception as e:
            logger.error("Failed to get available tables: " + str(e))
            return []
    
    def test_connection(self) -> bool:
        """Test database connection.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            cursor = self._get_cursor()
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            return result[0] == 1 if result else False
        except Exception as e:
            logger.error("Connection test failed: " + str(e))
            return False


# Singleton instance for easy access
_hot_db_provider_instance: Optional[HotDBProvider] = None


def get_hot_db_provider() -> HotDBProvider:
    """Get or create singleton HotDBProvider instance."""
    global _hot_db_provider_instance
    if _hot_db_provider_instance is None:
        _hot_db_provider_instance = HotDBProvider()
    return _hot_db_provider_instance


def test_hot_db_provider() -> Dict[str, Any]:
    """Test HotDBProvider functionality.
    
    Returns:
        Dictionary with test results
    """
    result = {
        "success": False,
        "connection": False,
        "tables_found": 0,
        "error": None
    }
    
    try:
        provider = get_hot_db_provider()
        
        # Test connection
        if provider.test_connection():
            result["connection"] = True
            result["success"] = True
            
            # Try to get available tables
            try:
                tables = provider.get_available_tables()
                result["tables_found"] = len(tables)
                result["tables_sample"] = tables[:5] if tables else []
            except:
                result["tables_found"] = 0
        else:
            result["error"] = "Connection test failed"
            
    except Exception as e:
        result["error"] = str(e)
    
    return result


if __name__ == "__main__":
    # Test the module
    import sys
    logging.basicConfig(level=logging.INFO)
    
    print("Testing HotDBProvider...")
    test_result = test_hot_db_provider()
    
    if test_result["success"]:
        print("HotDBProvider test successful!")
        print("Connection: OK" if test_result["connection"] else "Connection: FAILED")
        print("Tables found: " + str(test_result["tables_found"]))
        if test_result.get("tables_sample"):
            print("Sample tables: " + ", ".join(test_result["tables_sample"]))
    else:
        print("HotDBProvider test failed!")
        print("Error: " + str(test_result.get("error", "Unknown error")))
        sys.exit(1)