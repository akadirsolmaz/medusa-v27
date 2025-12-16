# =============================================================================
# MEDUSA V2.7 - PORTFOLIO MANAGER
# -----------------------------------------------------------------------------
# Dosya: src/application/services/portfolio_manager.py
# Doküman Referans: 3.3.3 (Portföy Yönetimi)
# Versiyon: 1.0.0
# =============================================================================

from typing import Dict, List, Optional
from dataclasses import dataclass
from ...core.entities.position import Position
from ...core.entities.portfolio import Portfolio


@dataclass
class PortfolioConfig:
    max_positions: int = 6
    max_sector_exposure: int = 1  # Aynı sektörden maksimum pozisyon
    max_capital_usage: float = 0.3  % Maksimum sermaye kullanımı (%30)
    daily_loss_limit: float = -0.02  % Günlük zarar limiti (%2)


class PortfolioManager:
    """Portföy yöneticisi (Doküman 3.3.3)"""
    
    def __init__(self, config: PortfolioConfig = None):
        self.config = config or PortfolioConfig()
        self.portfolio = Portfolio()
    
    def can_open_position(self, symbol: str, position_size: float, current_capital: float) -> bool:
        """Yeni pozisyon açılabilir mi?"""
        
        # 1. Maksimum pozisyon kontrolü
        if len(self.portfolio.positions) >= self.config.max_positions:
            return False
        
        # 2. Sermaye kullanım kontrolü
        total_risk = self._calculate_total_risk()
        new_position_risk = position_size
        
        if (total_risk + new_position_risk) > (current_capital * self.config.max_capital_usage):
            return False
        
        # 3. Sektör maruziyeti kontrolü (basitleştirilmiş)
        # Burada SECTOR_MAP kullanılacak
        symbol_sector = self._get_symbol_sector(symbol)
        sector_positions = self._count_positions_by_sector(symbol_sector)
        
        if sector_positions >= self.config.max_sector_exposure:
            return False
        
        return True
    
    def update_portfolio(self, positions: List[Position], capital: float) -> None:
        """Portföyü güncelle"""
        self.portfolio.positions = positions
        self.portfolio.capital = capital
    
    def get_portfolio_summary(self) -> Dict:
        """Portföy özetini getir"""
        total_positions = len(self.portfolio.positions)
        used_capital = sum(p.position_size for p in self.portfolio.positions)
        
        return {
            "total_positions": total_positions,
            "used_capital": used_capital,
            "capital_usage_percent": (used_capital / self.portfolio.capital * 100) if self.portfolio.capital > 0 else 0,
            "max_positions": self.config.max_positions,
            "available_slots": self.config.max_positions - total_positions
        }
    
    def _calculate_total_risk(self) -> float:
        """Toplam riski hesapla"""
        return sum(p.position_size for p in self.portfolio.positions)
    
    def _get_symbol_sector(self, symbol: str) -> str:
        """Sembolün sektörünü bul (basitleştirilmiş)"""
        # Burada config'ten SECTOR_MAP okunacak
        sector_map = {
            "AKBNK": "BANK",
            "GARAN": "BANK", 
            "THYAO": "HAVAYOLU",
            "ASELS": "SAVUNMA"
        }
        return sector_map.get(symbol, "OTHER")
    
    def _count_positions_by_sector(self, sector: str) -> int:
        """Belirli sektördeki pozisyon sayısını hesapla"""
        count = 0
        for position in self.portfolio.positions:
            pos_sector = self._get_symbol_sector(position.symbol)
            if pos_sector == sector:
                count += 1
        return count


# Singleton
_portfolio_manager = None

def get_portfolio_manager() -> PortfolioManager:
    global _portfolio_manager
    if _portfolio_manager is None:
        _portfolio_manager = PortfolioManager()
    return _portfolio_manager
