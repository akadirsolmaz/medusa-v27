"""
Database Configuration Module
"""

class DatabaseConfig:
    """Database configuration"""
    
    def __init__(self):
        self.schema_version = "2.7.0"
        self.hot_db_name = "VIOP_HOT_DB"
        self.cold_db_name = "VIOP_HOT_DB_Archive"
        self.db_driver = "ODBC Driver 17 for SQL Server"
        self.db_server = "localhost"
        self.db_timeout = 30
        self.hot_data_retention_days = 30
        self.cold_data_retention_days = 365
        self.connection_pool_size = 5
        self.max_connection_attempts = 3
        
    def get_table_name(self, symbol: str, timeframe: str) -> str:
        """
        Generate table name according to Document 2.2 format
        Format: F_[BIST_SEMBOLU]_[ZAMAN_DİLİMİ]
        """
        return f"F_{symbol}_{timeframe}"
        
    def validate_connection(self) -> bool:
        """Validate database connection settings"""
        required = ['hot_db_name', 'db_driver', 'db_server']
        for attr in required:
            if not getattr(self, attr):
                return False
        return True
