from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional, Set
from .position import Position

@dataclass
class Portfolio:
    """FAANG Standartlarında Portfolio Entity"""
    
    # Primary fields
    portfolio_id: str = "main-portfolio"
    initial_capital: float = 100000.00
    current_capital: float = field(default_factory=lambda: 100000.00)
    max_positions: int = 6  # Document 1.3
    risk_per_trade: float = 0.02  # 2% - Document 5.2.2
    
    # Runtime fields
    positions: List[Position] = field(default_factory=list)
    sector_exposures: Dict[str, int] = field(default_factory=dict)
    
    # Calculated properties
    @property
    def total_equity(self) -> float:
        """Toplam portföy değeri"""
        # Burada pozisyon PnL'lerini de eklemeliyiz
        return self.current_capital
    
    @property
    def used_margin(self) -> float:
        """Kullanılan teminat"""
        # Varsayım: her pozisyon %10 teminat gerektiriyor
        total_volume = sum(p.volume for p in self.positions)
        return total_volume * 0.10
    
    @property
    def free_margin(self) -> float:
        """Serbest teminat"""
        return self.total_equity - self.used_margin
    
    # Position management methods
    def add_position(self, position: Position) -> bool:
        """Pozisyon ekle"""
        if len(self.positions) >= self.max_positions:
            return False
        
        # Sector limit kontrolü (Document 5.4.1)
        # Burada sector kontrolü yapılacak
        self.positions.append(position)
        return True
    
    def remove_position(self, ticket_id: int) -> bool:
        """Pozisyon kaldır"""
        for i, pos in enumerate(self.positions):
            if pos.ticket_id == ticket_id:
                self.positions.pop(i)
                return True
        return False
    
    def get_position(self, ticket_id: int) -> Optional[Position]:
        """Pozisyon getir"""
        for pos in self.positions:
            if pos.ticket_id == ticket_id:
                return pos
        return None
    
    def get_position_count(self) -> int:
        """Pozisyon sayısını getir"""
        return len(self.positions)
    
    def can_add_position(self) -> bool:
        """Yeni pozisyon eklenebilir mi?"""
        return len(self.positions) < self.max_positions
    
    # Risk calculation methods
    def calculate_total_risk(self) -> float:
        """Toplam riski hesapla"""
        return sum(p.risk_amount for p in self.positions)
    
    def calculate_risk_percentage(self) -> float:
        """Risk yüzdesini hesapla"""
        if self.initial_capital == 0:
            return 0.0
        return (self.calculate_total_risk() / self.initial_capital) * 100
    
    def get_positions_at_risk(self, current_prices: Dict[str, float]) -> List[Position]:
        """Riske giren pozisyonları getir"""
        at_risk = []
        for position in self.positions:
            current_price = current_prices.get(position.symbol)
            if current_price and position.should_stop_loss(current_price):
                at_risk.append(position)
        return at_risk
    
    def calculate_position_size(self, entry_price: float, stop_loss_price: float) -> float:
        """
        Pozisyon büyüklüğü hesapla
        Document 5.2.2: Fixed Fractional yöntem
        """
        risk_amount = self.current_capital * self.risk_per_trade
        price_risk_per_unit = abs(entry_price - stop_loss_price)
        
        if price_risk_per_unit == 0:
            return 0.0
        
        position_size = risk_amount / price_risk_per_unit
        return round(position_size, 2)
    
    def calculate_max_drawdown(self, historical_equity: List[float]) -> float:
        """Maksimum çekilme hesapla"""
        if not historical_equity:
            return 0.0
        
        peak = historical_equity[0]
        max_dd = 0.0
        
        for value in historical_equity:
            if value > peak:
                peak = value
            dd = (peak - value) / peak * 100
            if dd > max_dd:
                max_dd = dd
        
        return max_dd
