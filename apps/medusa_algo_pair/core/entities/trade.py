# trade.py - MEDUSA V2.7 Platinum
# İşlem Entity - Tamamlanmış işlem kaydı
# Doküman Referansı: Bölüm 2.5.3 - İşlem Geçmişi Tablosu

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from enum import Enum

class ExitReason(Enum):
    """Pozisyon kapanış nedenleri."""
    SIGNAL = "SIGNAL"              # Strateji sinyali ile çıkış
    STOP_LOSS = "STOP_LOSS"        # Stop-Loss tetiklendi
    TAKE_PROFIT = "TAKE_PROFIT"    # Take-Profit tetiklendi
    FORCE_CLOSE_1750 = "FORCE_CLOSE_1750"  # 17:50 zorunlu kapanış
    MANUAL_CLOSE = "MANUAL_CLOSE"  # Manuel kapatma
    RISK_LIMIT = "RISK_LIMIT"      # Risk limiti aşıldı
    SECTOR_LIMIT = "SECTOR_LIMIT"  # Sektör limiti ihlali
    DAILY_LOSS_BREACH = "DAILY_LOSS_BREACH"  # Günlük zarar limiti
    OTHER = "OTHER"                # Diğer nedenler

@dataclass
class Trade:
    """
    Tamamlanmış (kapanmış) işlem entity'si.
    Raporlama ve analiz için kullanılır.
    """
    
    # Zorunlu alanlar
    ticket_id: int                # Broker emir numarası
    symbol: str                   # İşlem gören sembol
    entry_time: datetime          # Pozisyon giriş zamanı
    exit_time: datetime           # Pozisyon çıkış zamanı
    entry_price: float            # Giriş fiyatı
    exit_price: float             # Çıkış fiyatı
    pnl: float                    # Kar/Zarar (TL cinsinden)
    exit_reason: ExitReason       # Kapanış nedeni
    
    # Otomatik/Opsiyonel alanlar
    log_id: Optional[int] = field(default=None)  # TRADE_LOGS tablosu ID
    duration: Optional[int] = field(default=None)  # Pozisyon süresi (saniye)
    volume: Optional[float] = field(default=None)  # İşlem hacmi
    commission: Optional[float] = field(default=0.0)  # Komisyon
    swap: Optional[float] = field(default=0.0)    # Swap maliyeti
    
    def __post_init__(self):
        """Duration otomatik hesaplanır."""
        if self.duration is None:
            self.duration = int((self.exit_time - self.entry_time).total_seconds())
    
    # Hesaplanan özellikler
    @property
    def is_profitable(self) -> bool:
        """İşlemin kârlı olup olmadığını döndürür."""
        return self.pnl > 0
    
    @property
    def pnl_percentage(self) -> float:
        """Yüzde olarak PnL."""
        if self.entry_price == 0:
            return 0.0
        invested = self.entry_price * (self.volume or 1.0)
        return (self.pnl / invested) * 100 if invested != 0 else 0.0
    
    @property
    def duration_minutes(self) -> float:
        """Dakika cinsinden süre."""
        return self.duration / 60 if self.duration else 0
    
    @property
    def duration_hours(self) -> float:
        """Saat cinsinden süre."""
        return self.duration / 3600 if self.duration else 0
    
    @property
    def duration_days(self) -> float:
        """Gün cinsinden süre."""
        return self.duration / 86400 if self.duration else 0
    
    @property
    def net_pnl(self) -> float:
        """Net PnL (komisyon ve swap düşülmüş)."""
        return self.pnl - self.commission - self.swap
    
    # Yardımcı metodlar
    def to_dict(self) -> dict:
        """Trade'i dictionary formatına dönüştürür."""
        return {
            "log_id": self.log_id,
            "ticket_id": self.ticket_id,
            "symbol": self.symbol,
            "entry_time": self.entry_time.isoformat(),
            "exit_time": self.exit_time.isoformat(),
            "entry_price": self.entry_price,
            "exit_price": self.exit_price,
            "volume": self.volume,
            "pnl": self.pnl,
            "net_pnl": self.net_pnl,
            "pnl_percentage": self.pnl_percentage,
            "exit_reason": self.exit_reason.value,
            "duration": self.duration,
            "duration_minutes": self.duration_minutes,
            "duration_hours": self.duration_hours,
            "commission": self.commission,
            "swap": self.swap,
            "is_profitable": self.is_profitable,
        }
    
    @classmethod
    def from_position(cls, position, exit_price: float, 
                     exit_reason: ExitReason, exit_time: Optional[datetime] = None,
                     commission: float = 0.0, swap: float = 0.0) -> 'Trade':
        """Position entity'den Trade oluşturur."""
        exit_time = exit_time or datetime.now()
        pnl = position.calculate_pnl(exit_price)
        
        return cls(
            ticket_id=position.ticket_id,
            symbol=position.symbol,
            entry_time=position.open_time,
            exit_time=exit_time,
            entry_price=position.entry_price,
            exit_price=exit_price,
            pnl=pnl,
            exit_reason=exit_reason,
            volume=position.volume,
            commission=commission,
            swap=swap,
        )
    
    @classmethod
    def create_from_dict(cls, data: dict) -> 'Trade':
        """Dictionary'den Trade oluşturur."""
        # Zaman string'lerini datetime'a çevir
        if isinstance(data.get('entry_time'), str):
            data['entry_time'] = datetime.fromisoformat(data['entry_time'].replace('Z', '+00:00'))
        if isinstance(data.get('exit_time'), str):
            data['exit_time'] = datetime.fromisoformat(data['exit_time'].replace('Z', '+00:00'))
        
        # ExitReason string'ini enum'a çevir
        if isinstance(data.get('exit_reason'), str):
            try:
                data['exit_reason'] = ExitReason(data['exit_reason'])
            except ValueError:
                data['exit_reason'] = ExitReason.OTHER
        
        return cls(**data)
    
    def get_performance_summary(self) -> dict:
        """İşlem performans özetini döndürür."""
        return {
            "symbol": self.symbol,
            "duration": f"{self.duration_hours:.2f} hours",
            "pnl": f"{self.pnl:.2f} TL",
            "pnl_percent": f"{self.pnl_percentage:.2f}%",
            "net_pnl": f"{self.net_pnl:.2f} TL",
            "exit_reason": self.exit_reason.value,
            "profitable": self.is_profitable,
            "roi": self.pnl_percentage,  # Return on Investment
        }
    
    def __str__(self) -> str:
        """Trade'in string gösterimi."""
        profit_str = "PROFIT" if self.is_profitable else "LOSS"
        return (f"Trade({self.symbol}, {profit_str}: {self.pnl:.2f}TL, "
                f"Duration: {self.duration_hours:.1f}h, "
                f"Reason: {self.exit_reason.value})")

if __name__ == "__main__":
    # Test
    from datetime import datetime, timedelta
    
    # Örnek Trade oluştur
    test_trade = Trade(
        log_id=1,
        ticket_id=123456,
        symbol="F_AKBNK1224",
        entry_time=datetime.now() - timedelta(hours=3),
        exit_time=datetime.now(),
        entry_price=150.25,
        exit_price=155.75,
        volume=10.5,
        pnl=57.75,  # (155.75 - 150.25) * 10.5
        exit_reason=ExitReason.TAKE_PROFIT,
        commission=12.50,
        swap=1.25
    )
    
    print("Trade Entity Test:")
    print(f"Trade: {test_trade}")
    print(f"Duration: {test_trade.duration_hours:.2f} hours")
    print(f"PnL: {test_trade.pnl:.2f} TL ({test_trade.pnl_percentage:.2f}%)")
    print(f"Net PnL: {test_trade.net_pnl:.2f} TL")
    print(f"Profitable: {test_trade.is_profitable}")
    print(f"Exit Reason: {test_trade.exit_reason.value}")
    
    # Summary
    summary = test_trade.get_performance_summary()
    print(f"\nPerformance Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    
    # Dictionary conversion
    trade_dict = test_trade.to_dict()
    print(f"\nDictionary keys: {list(trade_dict.keys())}")
