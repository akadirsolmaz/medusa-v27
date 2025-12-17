# database_config.py - MEDUSA V2.7 Platinum
# Veritaban? ba?lant? ayarlar?
# Dok?man Referans?: B?l?m 2.1 - Veri Modeli ve Veritaban? Mimarisi

from typing import Dict, Any, Optional
import os

# === SQL SERVER KONF?G?RASYONU ===
SQL_SERVER_CONFIG = {
    "driver": "{ODBC Driver 17 for SQL Server}",
    "server": "localhost",  # SQL Server instance
    "database": "VIOP_HOT_DB",
    "trusted_connection": "yes",  # Windows Authentication
    "timeout": 30,  # Ba?lant? timeout (saniye)
    "autocommit": True,
    "charset": "UTF-8",
}

# === ALTERNAT?F BA?LANTI STRING'LER? ===
CONNECTION_STRINGS = {
    "windows_auth": (
        "DRIVER={driver};"
        "SERVER={server};"
        "DATABASE={database};"
        "Trusted_Connection={trusted_connection};"
        "Timeout={timeout};"
    ),
    "sql_auth": (
        "DRIVER={driver};"
        "SERVER={server};"
        "DATABASE={database};"
        "UID={username};"
        "PWD={password};"
        "Timeout={timeout};"
    )
}

# === TABLO KONF?G?RASYONLARI ===
TABLE_CONFIGS = {
    "price_tables": {
        "naming_pattern": "F_{symbol}_{timeframe}",  # F_ALARK_M1, F_GARAN_M5
        "timeframes": ["M1", "M5"],  # Desteklenen zaman dilimleri
        "retention_days": 90,  # Hot data retention (g?n)
    },
    "operational_tables": {
        "SIGNALS": {
            "schema": "dbo",
            "indexes": ["IX_SIGNALS_Time", "IX_SIGNALS_Symbol_Status"]
        },
        "ACTIVE_POSITIONS": {
            "schema": "dbo",
            "indexes": ["IX_ACTIVE_POSITIONS_Symbol_OpenTime"]
        },
        "TRADE_LOGS": {
            "schema": "dbo",
            "indexes": ["IX_TRADE_LOGS_ExitTime_Symbol", "IX_TRADE_LOGS_ExitReason_ExitTime"]
        },
        "SYSTEM_PARAMS": {
            "schema": "dbo",
            "indexes": ["IX_SYSTEM_PARAMS_UpdatedTime"]
        }
    }
}

# === PERFORMANS AYARLARI ===
PERFORMANCE_CONFIG = {
    "connection_pool_size": 10,  # Connection pool boyutu
    "query_timeout": 60,  # Sorgu timeout (saniye)
    "batch_size": 1000,  # Toplu insert boyutu
    "max_retries": 3,  # Maksimum retry say?s?
    "retry_delay": 1,  # Retry gecikmesi (saniye)
}

# === BACKUP KONF?G?RASYONU ===
BACKUP_CONFIG = {
    "backup_path": r"C:\Backup\VIOP_HOT_DB",
    "full_backup_schedule": "daily",  # daily, weekly, monthly
    "transaction_log_backup_interval": 15,  # dakika
    "retention_days": 30,  # Backup retention (g?n)
}

# === YARDIMCI FONKS?YONLAR ===
def get_connection_string(auth_type: str = "windows_auth", 
                         credentials: Optional[Dict[str, str]] = None) -> str:
    """Ba?lant? string'i olu?turur."""
    if auth_type not in CONNECTION_STRINGS:
        raise ValueError(f"Ge?ersiz auth_type: {auth_type}")
    
    template = CONNECTION_STRINGS[auth_type]
    config = SQL_SERVER_CONFIG.copy()
    
    if credentials:
        config.update(credentials)
    
    return template.format(**config)

def get_table_name(symbol: str, timeframe: str) -> str:
    """Fiyat tablosu ad?n? olu?turur."""
    pattern = TABLE_CONFIGS["price_tables"]["naming_pattern"]
    return pattern.format(symbol=symbol, timeframe=timeframe)

def validate_timeframe(timeframe: str) -> bool:
    """Zaman diliminin ge?erli olup olmad???n? kontrol eder."""
    valid_timeframes = TABLE_CONFIGS["price_tables"]["timeframes"]
    return timeframe in valid_timeframes

def get_operational_table_config(table_name: str) -> Dict[str, Any]:
    """Operasyonel tablo konfig?rasyonunu d?nd?r?r."""
    tables = TABLE_CONFIGS["operational_tables"]
    if table_name not in tables:
        raise ValueError(f"Bilinmeyen tablo: {table_name}")
    
    return tables[table_name].copy()

# === ?EVRESEL DE???KENLER ===
def load_from_env() -> Dict[str, Any]:
    """?evresel de?i?kenlerden konfig?rasyon y?kler."""
    env_config = {}
    
    # SQL Server bilgileri
    env_config["server"] = os.getenv("DB_SERVER", SQL_SERVER_CONFIG["server"])
    env_config["database"] = os.getenv("DB_DATABASE", SQL_SERVER_CONFIG["database"])
    
    # E?er SQL Auth kullan?lacaksa
    username = os.getenv("DB_USERNAME")
    password = os.getenv("DB_PASSWORD")
    
    if username and password:
        env_config["username"] = username
        env_config["password"] = password
        env_config["auth_type"] = "sql_auth"
    else:
        env_config["auth_type"] = "windows_auth"
    
    return env_config

if __name__ == "__main__":
    print("Database Config Test:")
    
    # Ba?lant? string testi
    conn_str = get_connection_string()
    print(f"Ba?lant? String (Windows Auth): {conn_str[:80]}...")
    
    # Tablo ad? testi
    table_name = get_table_name("ALARK", "M1")
    print(f"Fiyat Tablosu: {table_name}")
    
    # Zaman dilimi validasyonu
    print(f"M1 ge?erli mi? {validate_timeframe('M1')}")
    print(f"H1 ge?erli mi? {validate_timeframe('H1')}")
    
    # Operational table config
    try:
        signals_config = get_operational_table_config("SIGNALS")
        print(f"SIGNALS tablo konfig?: {signals_config['indexes']}")
    except ValueError as e:
        print(f"Hata: {e}")

# === ANA KONF?G?RASYON FONKS?YONU ===
def get_db_config() -> Dict[str, Any]:
    """Ana veritaban? konfig?rasyonunu d?nd?r?r."""
    config = {
        "sql_server": SQL_SERVER_CONFIG.copy(),
        "connection_strings": CONNECTION_STRINGS.copy(),
        "table_configs": TABLE_CONFIGS.copy(),
        "performance": PERFORMANCE_CONFIG.copy(),
        "backup": BACKUP_CONFIG.copy()
    }
    
    # ?evresel de?i?kenlerden y?kle
    env_config = load_from_env()
    if env_config:
        config.update({"env": env_config})
    
    return config

if __name__ == "__main__":
    # Test
    config = get_db_config()
    print(f"Database Config keys: {list(config.keys())}")
    print(f"SQL Server: {config['sql_server']['server']}")
    print(f"Table naming pattern: {config['table_configs']['price_tables']['naming_pattern']}")
