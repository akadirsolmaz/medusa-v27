# portfolio_manager.py - MEDUSA V2.7 Platinum
# Portf?y Y?netimi ve Sermaye Tahsisi
# Dok?man Referans?: B?l?m 5.2 - Sermaye Y?netimi ve Pozisyon Kontrolleri

from typing import Dict, List, Optional, Tuple
from decimal import Decimal
import logging
from datetime import datetime

from core.entities.position import Position, PositionStatus
from core.entities.portfolio import Portfolio

logger = logging.getLogger(__name__)

class PortfolioManager:
    """Portf?y y?netimi, sermaye tahsisi ve pozisyon b?y?kl??? hesaplama."""
    
    def __init__(self, config: Dict):
        """
        PortfolioManager ba?lat?c?.
        
        Args:
            config: Risk ve sermaye konfig?rasyonu
        """
        self.config = config
        self.portfolio = Portfolio(
            initial_capital=config.get('initial_capital', 240000.0),
            current_capital=config.get('initial_capital', 240000.0),
            risk_per_trade_percent=config.get('risk_per_trade_percent', 0.02)
        )
        
        # Performans metrikleri
        self.daily_pnl = 0.0
        self.monthly_pnl = 0.0
        self.max_drawdown = 0.0
        self.sharpe_ratio = 0.0
        
        logger.info(f"PortfolioManager initialized with capital: {self.portfolio.current_capital:,.2f} TL")
    
    def allocate_capital(self, signal_score: float, volatility: float) -> float:
        """
        Sinyal g?c?ne g?re sermaye tahsisi yapar.
        
        Args:
            signal_score: Sinyal g?c? (Z-Score veya AI confidence)
            volatility: Piyasa oynakl???
            
        Returns:
            Tahsis edilen sermaye miktar? (TL)
        """
        # Base allocation
        base_allocation = self.portfolio.current_capital * self.portfolio.risk_per_trade_percent
        
        # Signal score adjustment (0.5-1.5x)
        score_multiplier = 0.5 + (abs(signal_score) / 4.0)  # 2.0 Z-Score -> 1.0x
        
        # Volatility adjustment (y?ksek oynakl?kta daha az risk)
        if volatility > 0.02:  # %2'den y?ksek volatilite
            vol_multiplier = 0.7
        elif volatility < 0.005:  # %0.5'den d???k volatilite
            vol_multiplier = 1.2
        else:
            vol_multiplier = 1.0
        
        allocated_capital = base_allocation * score_multiplier * vol_multiplier
        
        # Maximum capital usage limit
        max_usage = self.portfolio.current_capital * self.config.get('max_capital_usage_percent', 0.30)
        allocated_capital = min(allocated_capital, max_usage)
        
        logger.debug(f"Capital allocation: {allocated_capital:,.2f} TL "
                    f"(score: {signal_score:.2f}, vol: {volatility:.4f}, "
                    f"multiplier: {score_multiplier:.2f}x{vol_multiplier:.2f})")
        
        return allocated_capital
    
    def calculate_position_size(self, 
                               allocated_capital: float,
                               entry_price: float,
                               stop_loss_price: float) -> float:
        """
        Fixed fractional y?ntemle pozisyon b?y?kl??? hesaplar.
        
        Args:
            allocated_capital: Tahsis edilen sermaye (TL)
            entry_price: Giri? fiyat?
            stop_loss_price: Stop-loss fiyat?
            
        Returns:
            Pozisyon b?y?kl??? (lot/kontrat adedi)
        """
        if entry_price <= 0 or stop_loss_price <= 0:
            raise ValueError("Fiyatlar pozitif olmal?")
        
        # Risk per unit
        risk_per_unit = abs(entry_price - stop_loss_price)
        
        if risk_per_unit == 0:
            logger.warning("Risk per unit is 0, using minimum position size")
            return self.config.get('min_position_size', 1.0)
        
        # Position size calculation
        position_size = allocated_capital / risk_per_unit
        
        # Apply limits
        min_size = self.config.get('min_position_size', 1.0)
        max_size = self.config.get('max_position_size', 100.0)
        
        position_size = max(min_size, min(position_size, max_size))
        position_size = round(position_size, 2)  # 2 decimal places
        
        logger.debug(f"Position size: {position_size} lots "
                    f"(capital: {allocated_capital:,.2f}, "
                    f"risk/unit: {risk_per_unit:.2f})")
        
        return position_size
    
    def update_portfolio_value(self, 
                              positions: List[Position],
                              current_prices: Dict[str, float]) -> None:
        """
        Portf?y de?erini g?nceller.
        
        Args:
            positions: Aktif pozisyonlar listesi
            current_prices: Sembol-fiyat e?lemesi
        """
        total_value = self.portfolio.current_capital
        unrealized_pnl = 0.0
        
        for position in positions:
            if position.status == PositionStatus.OPEN:
                symbol = position.symbol
                if symbol in current_prices:
                    current_price = current_prices[symbol]
                    position_pnl = position.calculate_pnl(current_price)
                    unrealized_pnl += position_pnl
        
        # Update portfolio
        self.portfolio.unrealized_pnl = unrealized_pnl
        self.portfolio.total_value = total_value + unrealized_pnl
        
        # Update daily PnL (simplified)
        self.daily_pnl = unrealized_pnl
        
        logger.info(f"Portfolio updated: Total={self.portfolio.total_value:,.2f} TL, "
                   f"Unrealized PnL={unrealized_pnl:,.2f} TL")
    
    def check_drawdown_limit(self) -> Tuple[bool, float]:
        """
        Maksimum ?ekilme (drawdown) limitini kontrol eder.
        
        Returns:
            (limit_a??ld?_m?, current_drawdown)
        """
        peak_value = self.portfolio.peak_value
        current_value = self.portfolio.total_value
        
        if peak_value == 0:
            self.portfolio.peak_value = current_value
            return False, 0.0
        
        if current_value > peak_value:
            self.portfolio.peak_value = current_value
            drawdown = 0.0
        else:
            drawdown = (peak_value - current_value) / peak_value
        
        # Update max drawdown
        if drawdown > self.max_drawdown:
            self.max_drawdown = drawdown
        
        # Check limit
        drawdown_limit = self.config.get('max_drawdown_percent', 0.10)  # %10 default
        limit_exceeded = drawdown > drawdown_limit
        
        if limit_exceeded:
            logger.warning(f"Drawdown limit exceeded: {drawdown*100:.1f}% > {drawdown_limit*100:.1f}%")
        
        return limit_exceeded, drawdown
    
    def get_portfolio_summary(self) -> Dict:
        """Portf?y ?zetini d?nd?r?r."""
        return {
            'current_capital': float(self.portfolio.current_capital),
            'total_value': float(self.portfolio.total_value),
            'unrealized_pnl': float(self.portfolio.unrealized_pnl),
            'peak_value': float(self.portfolio.peak_value),
            'max_drawdown': self.max_drawdown,
            'daily_pnl': self.daily_pnl,
            'monthly_pnl': self.monthly_pnl,
            'sharpe_ratio': self.sharpe_ratio,
            'risk_per_trade_percent': self.portfolio.risk_per_trade_percent,
            'max_capital_usage_percent': self.config.get('max_capital_usage_percent', 0.30)
        }
    
    def reset_daily_metrics(self):
        """G?nl?k metrikleri s?f?rlar."""
        self.daily_pnl = 0.0
        logger.info("Daily portfolio metrics reset")
    
    def log_portfolio_status(self):
        """Portf?y durumunu loglar."""
        summary = self.get_portfolio_summary()
        logger.info("=" * 50)
        logger.info("PORTFOLIO STATUS")
        logger.info("=" * 50)
        for key, value in summary.items():
            if 'percent' in key or 'ratio' in key:
                logger.info(f"{key:25}: {value*100:.2f}%")
            elif 'capital' in key or 'value' in key or 'pnl' in key:
                logger.info(f"{key:25}: {value:,.2f} TL")
            else:
                logger.info(f"{key:25}: {value}")
        logger.info("=" * 50)

if __name__ == "__main__":
    # Test
    import logging
    logging.basicConfig(level=logging.INFO)
    
    test_config = {
        'initial_capital': 240000.0,
        'risk_per_trade_percent': 0.02,
        'max_capital_usage_percent': 0.30,
        'min_position_size': 1.0,
        'max_position_size': 100.0,
        'max_drawdown_percent': 0.10
    }
    
    pm = PortfolioManager(test_config)
    
    print("PortfolioManager Test:")
    print("-" * 40)
    
    # Capital allocation test
    allocated = pm.allocate_capital(signal_score=2.5, volatility=0.015)
    print(f"Allocated capital for Z=2.5: {allocated:,.2f} TL")
    
    # Position size calculation
    position_size = pm.calculate_position_size(
        allocated_capital=allocated,
        entry_price=85.50,
        stop_loss_price=84.00
    )
    print(f"Position size: {position_size} lots")
    
    # Portfolio summary
    summary = pm.get_portfolio_summary()
    print(f"\nPortfolio Summary:")
    for key, value in summary.items():
        print(f"  {key:25}: {value}")
