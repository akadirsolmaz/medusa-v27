# C:\Projects\MEDUSA\apps\medusa_algo_pair\config\settings.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM v2.7
# Module: settings.py (Configuration Center)
# Author: GMN & Medusa AI
# Last Updated: 2025-12-17
# Version: 2.7.2 (Pydantic Extra=Ignore Fix)
# -----------------------------------------------------------------------------
# GÖREVİ: 
# .env dosyasını ve çevresel değişkenleri okuyarak uygulama ayarlarını yönetir.
#
# DEPENDENCIES:
# - pydantic, pydantic_settings
# =============================================================================

import os
from typing import Set, Dict, List
from functools import lru_cache
from pydantic import Field, BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

# 1. Alt Konfigürasyon Modelleri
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

class RiskConfig(BaseModel):
    daily_loss_limit: float = -5000.0
    max_drawdown_limit: float = -10000.0
    risk_per_trade: float = 0.02
    position_sizing_method: str = "fixed"
    force_close_time: str = "17:50"

class AIConfig(BaseModel):
    enabled: bool = True
    mode: str = "hybrid"

# 2. Ana Ayarlar Sınıfı
class MedusaSettings(BaseSettings):
    APP_NAME: str = "MEDUSA_V2.7_PLATINUM"
    VERSION: str = "2.7.0"
    ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"

    # Alt Modüller
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    ai: AIConfig = Field(default_factory=AIConfig)

    # Connection String Helper
    @property
    def db_connection_string(self) -> str:
        return (
            f"DRIVER={self.database.driver};"
            f"SERVER={self.database.server};"
            f"DATABASE={{{self.database.hot_db_name}}};" 
            f"Trusted_Connection={self.database.trusted_connection};"
        )

    # Pydantic Yapılandırması (KRİTİK DÜZELTME: extra='ignore')
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_nested_delimiter="__",
        extra="ignore"  # <--- BURASI HATAYI ÇÖZER (Fazlalıkları yoksay)
    )

@lru_cache()
def get_settings():
    return MedusaSettings()
