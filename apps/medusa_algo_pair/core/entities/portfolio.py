# portfolio.py - MEDUSA V2.7 Platinum
# Portföy Entity - Sermaye ve risk sınırları varlığı
# Doküman Referansı: Bölüm 2.5.4 - Sistem Parametreleri Tablosu

from dataclasses import dataclass, field
from typing import Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@dataclass
class Portfolio:
    """Portföy entity - Sermaye yönetimi ve risk limitleri."""
    
    portfolio_id: str = field(default_factory=lambda: f"portfolio_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
    initial_capital: float = 240000.0  # Başlangıç sermayesi (TL)
    current_capital: float = field(init=False)
    risk_per_trade_percent: float = 0.02  # Pozisyon başına risk (%2)
    daily_loss_limit_percent: float = 0.02  # Günlük zarar limiti (%2)
    max_concurrent_positions: int = 6  # Maksimum eşzamanlı pozisyon
    sector_limits: Dict[str, int] = field(default_factory=lambda: {"BANK": 1, "TEKNOLOJI": 1, "ENERJI": 1})
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def __post_init__(self):
        """Entity başlatıldıktan sonra çalışır."""
        self.current_capital = self.initial_capital
        logger.info(f"Portföy oluşturuldu: {self.portfolio_id}, Sermaye: {self.initial_capital} TL")
    
    def update_capital(self, pnl: float) -> None:
        """Portföy sermayesini günceller."""
        self.current_capital += pnl
        self.updated_at = datetime.now()
        logger.info(f"Portföy güncellendi: {self.portfolio_id}, Yeni sermaye: {self.current_capital:.2f} TL, PnL: {pnl:.2f} TL")
    
    def get_available_capital(self) -> float:
        """Kullanılabilir sermayeyi döndürür."""
        return self.current_capital * 0.3  # Maksimum %30 risk maruziyeti
    
    def can_open_position(self, position_risk: float) -> bool:
        """Yeni pozisyon açılabilir mi kontrol eder."""
        if position_risk > self.current_capital * self.risk_per_trade_percent:
            logger.warning(f"Pozisyon riski limiti aşıyor: {position_risk:.2f} > {self.current_capital * self.risk_per_trade_percent:.2f}")
            return False
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        """Portföyü dictionary formatına dönüştürür."""
        return {
            "portfolio_id": self.portfolio_id,
            "initial_capital": self.initial_capital,
            "current_capital": self.current_capital,
            "risk_per_trade_percent": self.risk_per_trade_percent,
            "daily_loss_limit_percent": self.daily_loss_limit_percent,
            "max_concurrent_positions": self.max_concurrent_positions,
            "sector_limits": self.sector_limits,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "available_capital": self.get_available_capital()
        }

# Factory function
def create_portfolio(initial_capital: Optional[float] = None, **kwargs) -> Portfolio:
    """Portföy entity oluşturur."""
    params = kwargs.copy()
    if initial_capital is not None:
        params["initial_capital"] = initial_capital
    return Portfolio(**params)

if __name__ == "__main__":
    # Test
    portfolio = create_portfolio()
    print(f"Portföy ID: {portfolio.portfolio_id}")
    print(f"Sermaye: {portfolio.current_capital} TL")
    print(f"Kullanılabilir: {portfolio.get_available_capital():.2f} TL")
