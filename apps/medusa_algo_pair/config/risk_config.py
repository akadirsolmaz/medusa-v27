# risk_config.py - MEDUSA V2.7 Platinum
# Risk limitleri ve kurallar?
# Dok?man Referans?: B?l?m 5 - Finansal Protokoller ve Risk Y?netimi

from typing import Dict, Any
from datetime import time

# === SERMAYE Y?NET?M? ===
CAPITAL_CONFIG = {
    "INITIAL_CAPITAL": 240000.0,  # Ba?lang?? sermayesi (TL)
    "MAX_CAPITAL_USAGE_PERCENT": 0.30,  # Maksimum sermaye kullan?m? (%30)
    "RISK_PER_TRADE_PERCENT": 0.02,  # Pozisyon ba??na risk (%2)
    "DAILY_LOSS_LIMIT_PERCENT": 0.02,  # G?nl?k zarar limiti (%2)
}

# === POZ?SYON L?M?TLER? ===
POSITION_LIMITS = {
    "MAX_CONCURRENT_POSITIONS": 6,  # Maksimum e?zamanl? pozisyon
    "MAX_POSITIONS_PER_SYMBOL": 1,  # Sembol ba??na maksimum pozisyon
    "MAX_SECTOR_EXPOSURE": 1,  # Sekt?r ba??na maksimum pozisyon
    "MIN_POSITION_SIZE": 1,  # Minimum pozisyon b?y?kl??? (lot)
    "MAX_POSITION_SIZE": 100,  # Maksimum pozisyon b?y?kl??? (lot)
}

# === OPERASYONEL ZAMAN KISITLARI ===
TIME_CONSTRAINTS = {
    "DAILY_FORCE_CLOSE_TIME": time(17, 50),  # 17:50 zorunlu kapan??
    "MARKET_OPEN_TIME": time(10, 0),  # Piyasa a??l??
    "MARKET_CLOSE_TIME": time(18, 0),  # Piyasa kapan??
    "EXPIRY_DAYS_BEFORE_CLOSE": 3,  # Vadeye kala kapan?? (i? g?n?)
    "WEEKEND_CLOSE_TIME": time(17, 30),  # Cuma kapan??
}

# === STOP-LOSS KONF?G?RASYONU ===
STOP_LOSS_CONFIG = {
    "STOP_LOSS_TYPE": "TRAILING_ATR",  # TRAILING_ATR, ATR, STATIC
    "STATIC_SL_PERCENT": 0.02,  # Statik SL y?zdesi (%2)
    "ATR_MULTIPLIER": 2.0,  # ATR kat say?s?
    "TRAILING_ACTIVATION_PERCENT": 0.01,  # Trailing aktivasyon y?zdesi (%1)
    "TRAILING_DISTANCE_PERCENT": 0.005,  # Trailing mesafe y?zdesi (%0.5)
}

# === ANA KONF?G?RASYON FONKS?YONU ===
def get_risk_config() -> Dict[str, Any]:
    """Ana risk konfig?rasyonunu d?nd?r?r."""
    config = {
        "capital": CAPITAL_CONFIG.copy(),
        "position_limits": POSITION_LIMITS.copy(),
        "time_constraints": TIME_CONSTRAINTS.copy(),
        "stop_loss": STOP_LOSS_CONFIG.copy()
    }
    return config

if __name__ == "__main__":
    # Test
    config = get_risk_config()
    print(f"Risk Config keys: {list(config.keys())}")
    print(f"Initial Capital: {config['capital']['INITIAL_CAPITAL']}")
    print(f"Max Positions: {config['position_limits']['MAX_CONCURRENT_POSITIONS']}")
    print(f"Daily Force Close: {config['time_constraints']['DAILY_FORCE_CLOSE_TIME']}")
    print(f"Stop Loss Type: {config['stop_loss']['STOP_LOSS_TYPE']}")
