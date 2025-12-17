"""MEDUSA V2.7 Configuration Manager - v2.0.6

This module provides centralized configuration management for MEDUSA V2.7.
It adapts legacy settings from GMN_V27_System and provides modern Pydantic
settings management.
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional, Union

# Pydantic v2.12+ için doğru importlar
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


# ============================================================================
# LEGACY ADAPTER: Read from GMN_V27_System/medusa_ayar.py
# ============================================================================

class LegacySettingsAdapter:
    """Adapter for reading legacy medusa_ayar.py configuration."""

    def __init__(self, legacy_path: Optional[str] = None):
        self.legacy_path = legacy_path or Path(__file__).parent.parent.parent / "GMN_V27_System" / "medusa_ayar.py"
        self._cached_settings = None

    def _parse_legacy_file(self) -> Dict[str, Any]:
        """Parse the legacy Python configuration file."""
        if not os.path.exists(self.legacy_path):
            return {}

        try:
            # Simple parsing for key-value assignments
            with open(self.legacy_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # Extract simple assignments (e.g., SYMBOL_LIST = [...])
            settings = {}
            lines = content.split('\n')
            for line in lines:
                line = line.strip()
                if '=' in line and not line.startswith('#'):
                    try:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip().rstrip(',')

                        # Try to eval the value (safe for simple types)
                        if value.startswith('[') and value.endswith(']'):
                            # List
                            value = eval(value)
                        elif value.startswith('{') and value.endswith('}'):
                            # Dict
                            value = eval(value)
                        elif value.lower() in ('true', 'false'):
                            # Boolean
                            value = value.lower() == 'true'
                        elif value.replace('.', '', 1).isdigit():
                            # Number
                            value = float(value) if '.' in value else int(value)
                        elif value.startswith("'") and value.endswith("'") or value.startswith('"') and value.endswith('"'):
                            # String
                            value = value[1:-1]

                        settings[key] = value
                    except:
                        continue

            return settings
        except Exception as e:
            print(f"Warning: Could not parse legacy settings: {e}")
            return {}

    def get_legacy_settings(self) -> Dict[str, Any]:
        """Get legacy settings as dictionary."""
        if self._cached_settings is None:
            self._cached_settings = self._parse_legacy_file()
        return self._cached_settings


# ============================================================================
# MODERN SETTINGS MODELS (Pydantic)
# ============================================================================

class DatabaseConfig(BaseModel):
    """Database connection configuration."""
    server: str = Field(default="localhost", description="SQL Server hostname")
    database: str = Field(default="VIOP_PAIRTradeDB", description="Database name")
    username: str = Field(default="", description="Database username")
    password: str = Field(default="", description="Database password")
    driver: str = Field(default="ODBC Driver 17 for SQL Server", description="ODBC driver")        

    @property
    def connection_string(self) -> str:
        """Generate ODBC connection string."""
        if self.username and self.password:
            return f"DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};UID={self.username};PWD={self.password}"
        else:
            return f"DRIVER={{{self.driver}}};SERVER={self.server};DATABASE={self.database};Trusted_Connection=yes"


class TradingConfig(BaseModel):
    """Trading strategy configuration."""
    symbol_list: list = Field(default=["GARAN", "AKBNK", "YKBNK", "THYAO"], description="Trading symbols")
    timeframes: list = Field(default=["M1", "M5"], description="Timeframes to use")
    cointegration_lookback: int = Field(default=90, description="Days for cointegration test")     
    z_entry_threshold: float = Field(default=2.0, description="Z-score entry threshold")
    z_exit_threshold: float = Field(default=0.5, description="Z-score exit threshold")

    # Sector mapping for risk management
    sector_map: Dict[str, str] = Field(
        default={
            "GARAN": "BANK",
            "AKBNK": "BANK",
            "YKBNK": "BANK",
            "THYAO": "AIRLINE",
            "ASELS": "DEFENSE",
            "TCELL": "TELECOM"
        },
        description="Symbol to sector mapping"
    )


class RiskConfig(BaseModel):
    """Risk management configuration."""
    initial_capital: float = Field(default=240000.0, description="Initial capital in TL")
    max_capital_usage: float = Field(default=0.30, description="Max % of capital at risk")
    risk_per_trade: float = Field(default=0.02, description="Risk % per trade")
    max_concurrent_positions: int = Field(default=6, description="Max open positions")
    daily_loss_limit: float = Field(default=0.02, description="Max daily loss %")
    force_close_time: str = Field(default="17:50", description="Daily forced close time")

    # Stop-loss configuration
    stop_loss_type: str = Field(default="TRAILING_ATR", description="Static, ATR, or TRAILING_ATR")
    stop_loss_percent: float = Field(default=0.02, description="For static SL")
    atr_multiplier: float = Field(default=2.0, description="For ATR-based SL")


class MT5Config(BaseModel):
    """MetaTrader 5 connection configuration."""
    server: str = Field(default="", description="Broker server")
    login: int = Field(default=0, description="MT5 account number")
    password: str = Field(default="", description="MT5 password")
    terminal_path: str = Field(default="C:/Program Files/MetaTrader 5/terminal64.exe", description="MT5 terminal path")


# ============================================================================
# MAIN SETTINGS CLASS
# ============================================================================

class MedusaSettings(BaseSettings):
    """Main settings class for MEDUSA V2.7."""

    # Component configurations
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    trading: TradingConfig = Field(default_factory=TradingConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    mt5: MT5Config = Field(default_factory=MT5Config)

    # System settings
    environment: str = Field(default="development", description="dev, test, production")
    log_level: str = Field(default="INFO", description="Logging level")
    reflex_interval: float = Field(default=1.0, description="Risk check interval in seconds")      

    # Legacy adapter
    _legacy_adapter: Optional[LegacySettingsAdapter] = None

    # Pydantic v2.12+ için yeni config model
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="MEDUSA_",
        case_sensitive=False
    )

    def __init__(self, **data):
        """Initialize settings with legacy adapter."""
        super().__init__(**data)

        # Initialize legacy adapter
        self._legacy_adapter = LegacySettingsAdapter()
        legacy_settings = self._legacy_adapter.get_legacy_settings()

        # Override with legacy settings if available
        if legacy_settings:
            self._apply_legacy_settings(legacy_settings)

    def _apply_legacy_settings(self, legacy: Dict[str, Any]):
        """Apply legacy settings to modern configuration."""
        # Map legacy keys to new structure
        mapping = {
            "SYMBOL_LIST": ("trading", "symbol_list"),
            "SERVER": ("database", "server"),
            "DATABASE": ("database", "database"),
            "INITIAL_CAPITAL": ("risk", "initial_capital"),
            "MAX_POSITIONS": ("risk", "max_concurrent_positions"),
            # Add more mappings as needed
        }

        for legacy_key, (section, attr) in mapping.items():
            if legacy_key in legacy:
                try:
                    if section == "database":
                        setattr(self.database, attr, legacy[legacy_key])
                    elif section == "trading":
                        setattr(self.trading, attr, legacy[legacy_key])
                    elif section == "risk":
                        setattr(self.risk, attr, legacy[legacy_key])
                    elif section == "mt5":
                        setattr(self.mt5, attr, legacy[legacy_key])
                except:
                    continue


# ============================================================================
# GLOBAL SETTINGS INSTANCE AND HELPER FUNCTIONS
# ============================================================================

_settings_instance: Optional[MedusaSettings] = None


def get_settings() -> MedusaSettings:
    """Get or create the global settings instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = MedusaSettings()
    return _settings_instance


def reload_settings() -> MedusaSettings:
    """Reload settings from environment and legacy files."""
    global _settings_instance
    _settings_instance = MedusaSettings()
    return _settings_instance


# ============================================================================
# TESTING AND DEBUGGING
# ============================================================================

if __name__ == "__main__":
    # Test the settings module
    settings = get_settings()
    print("✅ MEDUSA Settings loaded successfully!")
    print(f"Environment: {settings.environment}")
    print(f"Database: {settings.database.database}")
    print(f"Symbols: {settings.trading.symbol_list[:3]}...")
    print(f"Initial Capital: {settings.risk.initial_capital:,.2f} TL")
