import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from pydantic import Field, BaseModel
from typing import Set, Dict, List

# =============================================================================
# ALT KONFİGÜRASYON MODELLERİ
# =============================================================================

class DatabaseConfig(BaseModel):
    driver: str = "{ODBC Driver 17 for SQL Server}"
    server: str = "localhost"
    hot_db_name: str = "VIOP_HOT_DB" 
    cold_db_name: str = "VIOP_COLD_DB"
    trusted_connection: str = "yes"
    timeout: int = 30
    schema_version: str = "2.7.0"

class TradingConfig(BaseModel):
    enabled: bool = False
    paper_trading: bool = True
    max_positions: int = 6
    allowed_roots: Set[str] = {
        "GARAN", "THYAO", "ISCTR", "AKBNK", "YKBNK", 
        "VAKBN", "HALKB", "EKGYO", "PETKM", "TCELL", 
        "KOZAL", "KOZAA", "KRDMD", "EREGL", "ASELS",
        "SAHOL", "KCHOL", "SISE",  "BIMAS", "TUPRS"
    }
    SECTOR_MAP: Dict[str, str] = {
        "GARAN": "BANK", "AKBNK": "BANK", "ISCTR": "BANK",
        "YKBNK": "BANK", "VAKBN": "BANK", "HALKB": "BANK",
        "THYAO": "ULASTIRMA", "PGSUS": "ULASTIRMA",
        "KCHOL": "HOLDING", "SAHOL": "HOLDING",
        "ASELS": "TEKNOLOJI", "TCELL": "ILETISIM"
    }
    
    @property
    def risk_per_trade(self) -> float:
        return 0.02

class RiskConfig(BaseModel):
    daily_loss_limit: float = -5000.0
    max_drawdown_limit: float = -10000.0
    risk_per_trade: float = 0.02
    position_sizing_method: str = "fixed"
    force_close_time: str = "17:50"
    sector_limit: int = 1
    max_sector_exposure: int = 1
    stop_loss_type: str = "trailing"

class AIConfig(BaseModel):
    enabled: bool = True
    mode: str = "hybrid"
    adaptive_weighting: bool = True
    min_confidence_threshold: float = 0.6
    max_confidence_threshold: float = 0.9
    
    def calculate_alpha_weight(self, confidence: float, loss: float) -> float:
        if confidence > 0.7 and loss < 0.1: return 0.8
        elif confidence > 0.4: return 0.5
        else: return 0.2

# =============================================================================
# ANA AYAR SINIFI (MEDUSA SETTINGS)
# =============================================================================

class MedusaSettings(BaseSettings):
    # --- Environment & App Info ---
    APP_NAME: str = "MEDUSA_V2.7_PLATINUM"
    VERSION: str = "2.7.0"
    ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # --- MT5 Config ---
    MT5_LOGIN: int = 0
    MT5_PASSWORD: str = ""
    MT5_SERVER: str = ""
    MT5_PATH: str = ""
    
    # --- Flags ---
    TRADING_ENABLED: bool = False
    PAPER_TRADING: bool = True
    
    # --- Global Limits ---
    MAX_POSITIONS: int = 6
    DAILY_LOSS_LIMIT: float = -5000.0

    # --- Modüler Yapılandırmalar ---
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    ai: AIConfig = Field(default_factory=AIConfig)

    # --- DB Helpers (Modern) ---
    @property
    def db_connection_string(self) -> str:
        return (
            f"DRIVER={self.database.driver};"
            f"SERVER={self.database.server};"
            f"DATABASE={{{self.database.hot_db_name}}};" 
            f"Trusted_Connection={self.database.trusted_connection};"
        )

    # --- LEGACY COMPATIBILITY (KRİTİK ALIASLAR) ---
    # SignalEngine ve TradingEngine bu eski isimleri arıyor:
    
    @property
    def connection_string_hot(self) -> str:
        """Eski kodlar için alias"""
        return self.db_connection_string

    @property
    def hot_db_name(self) -> str:
        """Eski kodlar için alias"""
        return self.database.hot_db_name

    @property
    def allowed_roots(self) -> List[str]:
        """Eski kodlar için alias"""
        return list(self.trading.allowed_roots)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

@lru_cache()
def get_settings():
    return MedusaSettings()

settings = get_settings()
