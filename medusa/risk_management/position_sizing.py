# =============================================================================
# MEDUSA V2.7 - POSITION SIZING
# -----------------------------------------------------------------------------
# Dosya: src/risk_management/position_sizing.py
# Doküman Referans: 5.2.2 (Pozisyon Büyüklüğü Hesaplama)
# Versiyon: 1.0.0
# =============================================================================

from typing import Literal
from enum import Enum


class PositionSizingMethod(str, Enum):
    FIXED_FRACTIONAL = "fixed_fractional"
    VOLATILITY = "volatility"
    KELLY = "kelly"


class PositionSizingCalculator:
    """Pozisyon büyüklüğü hesaplama (Doküman 5.2.2)"""
    
    def __init__(self, method: PositionSizingMethod = PositionSizingMethod.FIXED_FRACTIONAL):
        self.method = method
    
    def calculate(
        self,
        capital: float,
        entry_price: float,
        stop_loss_price: float,
        volatility: float = None,
        win_rate: float = None,
        avg_win: float = None,
        avg_loss: float = None
    ) -> float:
        """Pozisyon büyüklüğünü hesapla"""
        
        if self.method == PositionSizingMethod.FIXED_FRACTIONAL:
            return self._fixed_fractional(capital, entry_price, stop_loss_price)
        
        elif self.method == PositionSizingMethod.VOLATILITY and volatility:
            return self._volatility_based(capital, volatility)
        
        elif self.method == PositionSizingMethod.KELLY and all([win_rate, avg_win, avg_loss]):
            return self._kelly_criterion(capital, win_rate, avg_win, avg_loss)
        
        # Default: Fixed fractional
        return self._fixed_fractional(capital, entry_price, stop_loss_price)
    
    def _fixed_fractional(self, capital: float, entry_price: float, stop_loss_price: float) -> float:
        """Sabit kesirli yöntem (Doküman 5.2.2)"""
        risk_per_trade = capital * 0.02  # Sermayenin %2'si
        price_risk_per_unit = abs(entry_price - stop_loss_price)
        
        if price_risk_per_unit == 0:
            return 0
        
        position_size = risk_per_trade / price_risk_per_unit
        return round(position_size, 2)
    
    def _volatility_based(self, capital: float, volatility: float) -> float:
        """Volatilite bazlı pozisyon büyüklüğü"""
        # Basit implementasyon
        max_risk = capital * 0.02
        position_size = max_risk / (volatility * 100)  # Basitleştirilmiş
        return round(position_size, 2)
    
    def _kelly_criterion(self, capital: float, win_rate: float, avg_win: float, avg_loss: float) -> float:
        """Kelly kriteri"""
        if avg_loss == 0:
            return 0
        
        b = avg_win / avg_loss  # Win/Loss ratio
        p = win_rate  # Win probability
        q = 1 - p  # Loss probability
        
        kelly_fraction = (b * p - q) / b
        
        # Conservative: Half-Kelly
        conservative_fraction = kelly_fraction * 0.5
        
        position_size = capital * conservative_fraction
        return round(position_size, 2)


# Singleton
_position_sizing_calc = None

def get_position_sizing_calculator() -> PositionSizingCalculator:
    global _position_sizing_calc
    if _position_sizing_calc is None:
        _position_sizing_calc = PositionSizingCalculator()
    return _position_sizing_calc
