import sys
import os
from pathlib import Path
from faang_test_framework import test_case

# Proje kökünü ekle
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# -----------------------------------------------------------------------------
# SETTINGS TESTS
# -----------------------------------------------------------------------------

@test_case("Settings Singleton Pattern", "test_configuration", "Test settings singleton", "config", 1)
def test_settings_singleton():
    from medusa.config.settings import get_settings, settings
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2, "Settings should be singleton"
    assert s1 is settings, "Global settings should be singleton instance"

@test_case("Settings Environment Detection", "test_configuration", "Test env detection", "config", 1)
def test_settings_environment():
    from medusa.config.settings import get_settings
    settings = get_settings()
    assert hasattr(settings, "ENV"), "Settings should have ENV attribute"
    # Varsayılan ENV development olmalı (Test ortamında override edilmediyse)
    if os.environ.get("ENV") != "testing":
        assert settings.ENV == "development", f"Default ENV should be development, got {settings.ENV}"

@test_case("Config Environment Overrides", "test_configuration", "Test env overrides with cache clear", "config", 1)
def test_config_environment_overrides():
    import os
    from medusa.config.settings import get_settings, MedusaSettings
    
    # 1. Mevcut ortamı yedekle
    original_env = os.environ.copy()
    
    try:
        # 2. Test için ortam değişkenlerini ayarla
        os.environ["ENV"] = "testing"
        os.environ["LOG_LEVEL"] = "DEBUG"
        
        # 3. KRİTİK ADIM: Önbelleği temizle!
        get_settings.cache_clear()
        
        # 4. Yeni ayarları al
        new_settings = get_settings()
        
        # 5. Kontrol et
        # Not: Pydantic case-insensitive olabilir veya settings.py içinde işlem yapılıyor olabilir
        assert new_settings.ENV.lower() == "testing", f"ENV should be testing, got {new_settings.ENV}"
        assert new_settings.LOG_LEVEL == "DEBUG", f"LOG_LEVEL should be DEBUG, got {new_settings.LOG_LEVEL}"
        
    finally:
        # 6. Temizlik: Ortamı geri yükle ve önbelleği tekrar temizle
        os.environ.clear()
        os.environ.update(original_env)
        get_settings.cache_clear()

# -----------------------------------------------------------------------------
# ATTRIBUTE TESTS
# -----------------------------------------------------------------------------

@test_case("Settings Required Attributes", "test_configuration", "Check attributes", "config", 1)
def test_settings_required():
    from medusa.config.settings import settings
    assert hasattr(settings, "APP_NAME")
    assert hasattr(settings, "DB_DRIVER")
    assert hasattr(settings, "MT5_LOGIN"), "Should have MT5_LOGIN"
    assert hasattr(settings, "MT5_SERVER"), "Should have MT5_SERVER"
    assert hasattr(settings, "PAPER_TRADING"), "Should have PAPER_TRADING"

@test_case("Settings Debug Attribute", "test_configuration", "Check DEBUG", "config", 1)
def test_settings_debug():
    from medusa.config.settings import settings
    assert hasattr(settings, "DEBUG"), "Should have DEBUG attribute"

@test_case("Settings Log Level", "test_configuration", "Check LOG_LEVEL", "config", 1)
def test_settings_log_level():
    from medusa.config.settings import settings
    assert hasattr(settings, "LOG_LEVEL"), "Should have LOG_LEVEL attribute"

# -----------------------------------------------------------------------------
# MODULE TESTS
# -----------------------------------------------------------------------------

@test_case("AI Config Validation", "test_configuration", "Test AI config", "config", 1)
def test_ai_config_validation():
    from medusa.config.ai_config import AIConfig, LSTMMode
    config = AIConfig()
    assert hasattr(config, "enabled"), "Should have enabled"
    # Enum veya String kontrolü
    mode_str = str(config.mode).lower().split('.')[-1]
    assert mode_str == "hybrid", f"Invalid mode: {config.mode}"

@test_case("Config Layer Integration", "test_configuration", "Test integration", "config", 1)
def test_config_layer_integration():
    from medusa.config.settings import settings
    
    # AI modu kontrolü
    ai_mode = str(settings.ai.mode).lower().split('.')[-1]
    assert ai_mode == "hybrid", f"AI should be in hybrid mode, got {ai_mode}"
    
    assert settings.trading.max_positions <= 6, "Max positions limit exceeded"

@test_case("Trading Config Attributes", "test_configuration", "Check trading attributes", "config", 1)
def test_trading_config_attrs():
    from medusa.config.trading_config import TradingConfig
    config = TradingConfig()
    # Pydantic model dump kullanarak kontrol et veya getattr
    assert hasattr(config, "risk_per_trade") or hasattr(config, "risk"), "Missing risk param"
    assert hasattr(config, "SECTOR_MAP"), "Missing SECTOR_MAP"

@test_case("Risk Config Attributes", "test_configuration", "Check risk attributes", "config", 1)
def test_risk_config_attrs():
    from medusa.config.risk_config import RiskConfig
    config = RiskConfig()
    assert hasattr(config, "max_sector_exposure"), "Missing max_sector_exposure"

@test_case("Database Config Schema", "test_configuration", "Check DB config", "config", 1)
def test_database_config():
    from medusa.config.database_config import DatabaseConfig
    config = DatabaseConfig()
    assert hasattr(config, "hot_db_name")

@test_case("Trading Config Limits", "test_configuration", "Check trading limits", "config", 1)
def test_trading_config():
    from medusa.config.trading_config import TradingConfig
    config = TradingConfig()
    assert config.max_positions <= 6

@test_case("Risk Config Validation", "test_configuration", "Check risk config", "config", 1)
def test_risk_config():
    from medusa.config.risk_config import RiskConfig
    config = RiskConfig()
    assert config.daily_loss_limit <= 0
