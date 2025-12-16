from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum

class PositionDirection(Enum):
    """Pozisyon yönü enum'ı"""
    LONG = "LONG"
    SHORT = "SHORT"

@dataclass
class Position:
    """FAANG Standartlarında Position Entity"""
    
    # Primary fields
    ticket_id: int
    symbol: str
    volume: float
    entry_price: float
    side: PositionDirection
    open_time: datetime
    
    # Optional fields
    sl_price: Optional[float] = None
    tp_price: Optional[float] = None
    current_zscore: Optional[float] = None
    risk_amount: float = 0.0
    
    # Calculated properties
    @property
    def is_long(self) -> bool:
        """Pozisyon long mu?"""
        return self.side == PositionDirection.LONG
    
    @property
    def is_short(self) -> bool:
        """Pozisyon short mu?"""
        return self.side == PositionDirection.SHORT
    
    def calculate_unrealized_pnl(self, current_price: float) -> float:
        """
        Gerçekleşmemiş kar/zarar hesapla
        Document 5.2.2'ye göre PnL hesabı
        """
        if self.is_long:
            return (current_price - self.entry_price) * self.volume
        else:  # SHORT
            return (self.entry_price - current_price) * self.volume
    
    def should_stop_loss(self, current_price: float) -> bool:
        """
        Stop loss tetiklendi mi?
        LONG için: current_price <= sl_price
        SHORT için: current_price >= sl_price
        """
        if self.sl_price is None:
            return False
        
        if self.is_long:
            return current_price <= self.sl_price
        else:  # SHORT
            return current_price >= self.sl_price
    
    def should_take_profit(self, current_price: float) -> bool:
        """
        Take profit tetiklendi mi?
        LONG için: current_price >= tp_price
        SHORT için: current_price <= tp_price
        """
        if self.tp_price is None:
            return False
        
        if self.is_long:
            return current_price >= self.tp_price
        else:  # SHORT
            return current_price <= self.tp_price
    
    def calculate_duration(self) -> float:
        """
        Pozisyon süresini saniye cinsinden hesapla
        """
        if not hasattr(self, '_duration_cache'):
            duration = (datetime.now() - self.open_time).total_seconds()
            self._duration_cache = duration
        return self._duration_cache
    
    def get_risk_reward_ratio(self) -> Optional[float]:
        """
        Risk/Ödül oranını hesapla
        """
        if self.sl_price is None or self.tp_price is None:
            return None
        
        if self.is_long:
            risk = self.entry_price - self.sl_price
            reward = self.tp_price - self.entry_price
        else:  # SHORT
            risk = self.sl_price - self.entry_price
            reward = self.entry_price - self.tp_price
        
        if risk == 0:
            return None
        
        return reward / risk
