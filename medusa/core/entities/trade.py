from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class ExitReason(Enum):
    """Çıkış nedeni enum'ı (Document 5.8)"""
    SIGNAL = "SIGNAL"
    STOP_LOSS = "STOP_LOSS"
    TAKE_PROFIT = "TAKE_PROFIT"
    FORCE_CLOSE = "FORCE_CLOSE"
    FORCE_CLOSE_1750 = "FORCE_CLOSE_1750"
    DAILY_LOSS_BREACH = "DAILY_LOSS_BREACH"
    SECTOR_LIMIT_REJECTED = "SECTOR_LIMIT_REJECTED"

@dataclass
class Trade:
    """FAANG Standartlarında Trade Entity"""
    
    # Primary fields
    trade_id: str  # UUID formatında
    ticket_id: int
    symbol: str
    entry_time: datetime
    exit_time: datetime
    entry_price: float
    exit_price: float
    volume: float
    pnl: float
    exit_reason: ExitReason
    
    # Optional fields
    commission: float = 0.0
    swap: float = 0.0
    entry_zscore: Optional[float] = None
    exit_zscore: Optional[float] = None
    
    # Calculated properties
    @property
    def duration_seconds(self) -> float:
        """Pozisyon süresi (saniye)"""
        return (self.exit_time - self.entry_time).total_seconds()
    
    @property
    def net_pnl(self) -> float:
        """Net kar/zarar (komisyon ve swap dahil)"""
        return self.pnl - self.commission - self.swap
    
    @property
    def return_percentage(self) -> float:
        """Yüzde getiri"""
        if self.entry_price == 0:
            return 0.0
        return ((self.exit_price - self.entry_price) / self.entry_price) * 100
    
    def is_profitable(self) -> bool:
        """İşlem karlı mı?"""
        return self.net_pnl > 0
    
    def is_loss(self) -> bool:
        """İşlem zararlı mı?"""
        return self.net_pnl < 0
    
    def get_holding_period(self) -> str:
        """Tutma süresini formatlı string olarak döndür"""
        seconds = self.duration_seconds
        if seconds < 60:
            return f"{seconds:.0f}s"
        elif seconds < 3600:
            return f"{seconds/60:.1f}m"
        elif seconds < 86400:
            return f"{seconds/3600:.1f}h"
        else:
            return f"{seconds/86400:.1f}d"
