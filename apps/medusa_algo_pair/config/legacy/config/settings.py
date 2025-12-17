from dataclasses import dataclass

@dataclass
class GMNConfig:
    # --- SİSTEM KİMLİĞİ ---
    SYSTEM_NAME: str = "GMN_V27"
    VERSION: str = "v27.0.2 (Live Execution)"
    MAGIC_NUMBER: int = 272727
    
    # --- SERMAYE & RİSK ---
    INITIAL_CAPITAL: float = 100000.0
    MAX_POS: int = 5
    MAX_SECTOR_EXPOSURE: int = 1
    MAX_RISK_PER_TRADE_RATIO: float = 0.015
    
    # --- ZAMANLAMA ---
    SIGNAL_TIMEFRAME: str = "15min"
    COINT_WINDOW: int = 2520
    REFLEX_INTERVAL: float = 1.0
    STRATEGY_INTERVAL: int = 600
    
    # --- BIST KISITLARI ---
    Z_ENTRY: float = 1.25
    Z_EXIT: float = 0.1
    STOP_LOSS_Z: float = 3.0
    MAX_HOLDING_HOURS: int = 2
    HARD_EOD_HOUR: int = 17
    HARD_EOD_MINUTE: int = 50

    # --- MALİYETLER ---
    TOTAL_COMMISSION_RATE: float = 0.00045
    SLIPPAGE_TICKS: int = 2 
    
    # --- SQL BAĞLANTILARI (DÜZELTİLDİ) ---
    # Hata Nedeni: 'SOLMAZ_VICTUS\akadi' yerine 'localhost' kullanılıyor.
    
    # Hot DB (Canlı Veri)
    DB_CONN_HOT: str = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=VIOP_HOT_DB;Trusted_Connection=yes;'
    
    # Cold DB (Arşiv)
    DB_CONN_COLD: str = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=VIOP_COLD_DB;Trusted_Connection=yes;'

    # --- SİMÜLASYON ZAMAN KONTROLÜ ---
    SIM_START_DATE: str = "2025-01-01 09:30"
    SIM_END_DATE: str = "2025-04-01 17:50"

    # --- YARDIMCI ---
    BIST_CONTRACT_SIZE: int = 100
    TICK_VALUE_DEFAULT: float = 0.01