# =============================================================================
# MEDUSA V2.7 - STOP LOSS MANAGER
# -----------------------------------------------------------------------------
# Dosya: src/risk_management/stop_loss_manager.py
# Doküman Referans: 5.5.1 (Dinamik Stop-Loss Yönetimi)
# Versiyon: 1.0.0
# =============================================================================

from enum import Enum
from typing import Optional
from dataclasses import dataclass
from ..core.entities.position import Position


class StopLossType(str, Enum):
    STATIC = "static"
    TRAILING = "trailing"
    ATR = "atr"


@dataclass
class StopLossConfig:
    type: StopLossType = StopLossType.TRAILING
    static_percent: float = 0.02  # %2
    atr_multiplier: float = 2.0
    trailing_distance: float = 0.015  # %1.5


class StopLossManager:
    """Stop-Loss yönetimi (Doküman 5.5.1)"""
    
    def __init__(self, config: StopLossConfig = None):
        self.config = config or StopLossConfig()
    
    def calculate_stop_loss(self, position: Position, current_price: float, atr_value: float = None) -> float:
        """Stop-loss seviyesini hesapla"""
        
        if self.config.type == StopLossType.STATIC:
            if position.side == "LONG":
                return position.entry_price * (1 - self.config.static_percent)
            else:  # SHORT
                return position.entry_price * (1 + self.config.static_percent)
        
        elif self.config.type == StopLossType.ATR and atr_value:
            if position.side == "LONG":
                return position.entry_price - (atr_value * self.config.atr_multiplier)
            else:  # SHORT
                return position.entry_price + (atr_value * self.config.atr_multiplier)
        
        elif self.config.type == StopLossType.TRAILING:
            # Basit trailing stop implementasyonu
            if position.side == "LONG":
                return current_price * (1 - self.config.trailing_distance)
            else:  # SHORT
                return current_price * (1 + self.config.trailing_distance)
        
        # Fallback
        if position.side == "LONG":
            return position.entry_price * 0.98
        else:
            return position.entry_price * 1.02
    
    def should_stop_loss(self, position: Position, current_price: float, stop_loss_price: float) -> bool:
        """Stop-loss tetiklendi mi?"""
        if position.side == "LONG":
            return current_price <= stop_loss_price
        else:  # SHORT
            return current_price >= stop_loss_price


# Singleton instance
_stop_loss_manager = None

def get_stop_loss_manager() -> StopLossManager:
    global _stop_loss_manager
    if _stop_loss_manager is None:
        _stop_loss_manager = StopLossManager()
    return _stop_loss_manager
