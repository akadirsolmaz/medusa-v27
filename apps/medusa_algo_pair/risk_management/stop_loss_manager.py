# stop_loss_manager.py - MEDUSA V2.7 Platinum
# Dinamik Stop-Loss Y?netimi
# Dok?man Referans?: B?l?m 5.5 - Dinamik Stop-Loss ve Kar Alma Mekanizmalar?

from typing import Dict, Optional, Tuple
from enum import Enum
import logging
import numpy as np

from core.entities.position import Position

logger = logging.getLogger(__name__)

class StopLossType(Enum):
    """Stop-Loss t?rleri."""
    STATIC = "STATIC"
    ATR = "ATR"
    TRAILING_ATR = "TRAILING_ATR"
    TRAILING_PERCENT = "TRAILING_PERCENT"

class StopLossManager:
    """Dinamik stop-loss y?netimi."""
    
    def __init__(self, config: Dict):
        """
        StopLossManager ba?lat?c?.
        
        Args:
            config: Stop-loss konfig?rasyonu
        """
        self.config = config
        self.stop_loss_type = StopLossType(config.get('stop_loss_type', 'TRAILING_ATR'))
        
        # Parameters
        self.static_sl_percent = config.get('static_sl_percent', 0.02)
        self.atr_multiplier = config.get('atr_multiplier', 2.0)
        self.trailing_activation_percent = config.get('trailing_activation_percent', 0.01)
        self.trailing_distance_percent = config.get('trailing_distance_percent', 0.005)
        
        # ATR cache
        self.atr_cache: Dict[str, float] = {}
        
        logger.info(f"StopLossManager initialized with type: {self.stop_loss_type.value}")
    
    def calculate_initial_stop_loss(self,
                                   position: Position,
                                   atr_value: Optional[float] = None) -> float:
        """
        Pozisyon i?in ba?lang?? stop-loss seviyesini hesaplar.
        
        Args:
            position: Pozisyon entity
            atr_value: ATR de?eri (opsiyonel)
            
        Returns:
            Stop-loss fiyat?
        """
        entry_price = position.entry_price
        
        if self.stop_loss_type == StopLossType.STATIC:
            # Statik y?zde-based stop-loss
            if position.volume > 0:  # Long position
                sl_price = entry_price * (1 - self.static_sl_percent)
            else:  # Short position
                sl_price = entry_price * (1 + self.static_sl_percent)
                
        elif self.stop_loss_type == StopLossType.ATR:
            # ATR-based stop-loss
            if atr_value is None:
                atr_value = self._get_atr_value(position.symbol)
            
            if position.volume > 0:  # Long position
                sl_price = entry_price - (atr_value * self.atr_multiplier)
            else:  # Short position
                sl_price = entry_price + (atr_value * self.atr_multiplier)
                
        elif self.stop_loss_type in [StopLossType.TRAILING_ATR, StopLossType.TRAILING_PERCENT]:
            # Trailing stop-loss (initial is same as ATR)
            if atr_value is None:
                atr_value = self._get_atr_value(position.symbol)
            
            if position.volume > 0:  # Long position
                sl_price = entry_price - (atr_value * self.atr_multiplier)
            else:  # Short position
                sl_price = entry_price + (atr_value * self.atr_multiplier)
        else:
            raise ValueError(f"Unknown stop-loss type: {self.stop_loss_type}")
        
        # Round to appropriate decimal places
        sl_price = round(sl_price, 3)  # 3 decimal for TL prices
        
        logger.debug(f"Initial SL for {position.symbol}: {sl_price:.3f} "
                    f"(entry: {entry_price:.3f}, type: {self.stop_loss_type.value})")
        
        return sl_price
    
    def update_trailing_stop_loss(self,
                                 position: Position,
                                 current_price: float,
                                 atr_value: Optional[float] = None) -> Optional[float]:
        """
        Trailing stop-loss seviyesini g?nceller.
        
        Args:
            position: Pozisyon entity
            current_price: Mevcut piyasa fiyat?
            atr_value: ATR de?eri (opsiyonel)
            
        Returns:
            Yeni stop-loss fiyat? veya None (g?ncelleme gerekmiyorsa)
        """
        if position.sl_price is None:
            return None
        
        if self.stop_loss_type not in [StopLossType.TRAILING_ATR, StopLossType.TRAILING_PERCENT]:
            return None
        
        entry_price = position.entry_price
        current_sl = position.sl_price
        
        # Check if trailing should be activated
        if position.volume > 0:  # Long position
            profit_percent = (current_price - entry_price) / entry_price
            if profit_percent < self.trailing_activation_percent:
                return None  # Not enough profit to activate trailing
            
            # Calculate new stop-loss
            if self.stop_loss_type == StopLossType.TRAILING_ATR:
                if atr_value is None:
                    atr_value = self._get_atr_value(position.symbol)
                new_sl = current_price - (atr_value * self.atr_multiplier)
            else:  # TRAILING_PERCENT
                new_sl = current_price * (1 - self.trailing_distance_percent)
            
            # Only update if new SL is higher than current SL
            if new_sl > current_sl:
                logger.debug(f"Trailing SL updated for {position.symbol}: "
                           f"{current_sl:.3f} -> {new_sl:.3f}")
                return new_sl
        
        else:  # Short position
            profit_percent = (entry_price - current_price) / entry_price
            if profit_percent < self.trailing_activation_percent:
                return None
            
            # Calculate new stop-loss
            if self.stop_loss_type == StopLossType.TRAILING_ATR:
                if atr_value is None:
                    atr_value = self._get_atr_value(position.symbol)
                new_sl = current_price + (atr_value * self.atr_multiplier)
            else:  # TRAILING_PERCENT
                new_sl = current_price * (1 + self.trailing_distance_percent)
            
            # Only update if new SL is lower than current SL
            if new_sl < current_sl:
                logger.debug(f"Trailing SL updated for {position.symbol}: "
                           f"{current_sl:.3f} -> {new_sl:.3f}")
                return new_sl
        
        return None
    
    def should_stop_loss_be_triggered(self,
                                     position: Position,
                                     current_price: float) -> Tuple[bool, Optional[str]]:
        """
        Stop-loss tetiklenmeli mi kontrol eder.
        
        Args:
            position: Pozisyon entity
            current_price: Mevcut piyasa fiyat?
            
        Returns:
            (triggered, reason)
        """
        if position.sl_price is None:
            return False, None
        
        if position.volume > 0:  # Long position
            if current_price <= position.sl_price:
                reason = f"SL triggered: {current_price:.3f} <= {position.sl_price:.3f}"
                return True, reason
        
        else:  # Short position
            if current_price >= position.sl_price:
                reason = f"SL triggered: {current_price:.3f} >= {position.sl_price:.3f}"
                return True, reason
        
        return False, None
    
    def _get_atr_value(self, symbol: str, period: int = 14) -> float:
        """
        Sembol i?in ATR de?erini getirir (sim?le edilmi?).
        
        Args:
            symbol: Sembol ad?
            period: ATR period
            
        Returns:
            ATR de?eri
        """
        # Burada ger?ekte HotDBProvider'dan ATR hesaplanacak
        # ?imdilik sim?le edilmi? de?er d?nd?r?yoruz
        if symbol in self.atr_cache:
            return self.atr_cache[symbol]
        
        # Sim?le edilmi? ATR de?erleri
        atr_values = {
            "F_GARAN1224": 0.85,
            "F_AKBNK1224": 1.20,
            "F_THYAO1224": 1.50,
            "F_ISCTR1224": 0.95,
            "F_SAHOL1224": 1.10
        }
        
        atr = atr_values.get(symbol, 1.0)
        self.atr_cache[symbol] = atr
        
        return atr
    
    def get_stop_loss_info(self, position: Position) -> Dict:
        """Stop-loss bilgilerini d?nd?r?r."""
        return {
            'type': self.stop_loss_type.value,
            'current_sl': position.sl_price,
            'distance_percent': self._calculate_sl_distance(position) if position.sl_price else None,
            'parameters': {
                'static_sl_percent': self.static_sl_percent,
                'atr_multiplier': self.atr_multiplier,
                'trailing_activation_percent': self.trailing_activation_percent,
                'trailing_distance_percent': self.trailing_distance_percent
            }
        }
    
    def _calculate_sl_distance(self, position: Position) -> float:
        """Stop-loss mesafesini y?zde olarak hesaplar."""
        if position.sl_price is None:
            return 0.0
        
        if position.volume > 0:  # Long
            distance = (position.entry_price - position.sl_price) / position.entry_price
        else:  # Short
            distance = (position.sl_price - position.entry_price) / position.entry_price
        
        return distance * 100  # Return as percentage

if __name__ == "__main__":
    # Test
    import logging
    logging.basicConfig(level=logging.INFO)
    
    from datetime import datetime
    
    test_config = {
        'stop_loss_type': 'TRAILING_ATR',
        'static_sl_percent': 0.02,
        'atr_multiplier': 2.0,
        'trailing_activation_percent': 0.01,
        'trailing_distance_percent': 0.005
    }
    
    slm = StopLossManager(test_config)
    
    print("StopLossManager Test:")
    print("-" * 40)
    
    # Test position
    test_position = Position(
        ticket_id=1001,
        symbol="F_GARAN1224",
        volume=10.0,
        entry_price=85.50,
        open_time=datetime.now()
    )
    
    # Calculate initial SL
    initial_sl = slm.calculate_initial_stop_loss(test_position)
    test_position.sl_price = initial_sl
    print(f"Initial SL: {initial_sl:.3f}")
    
    # Test SL trigger
    triggered, reason = slm.should_stop_loss_be_triggered(test_position, 84.00)
    print(f"SL triggered at 84.00? {triggered} ({reason})")
    
    # Test trailing SL update
    new_sl = slm.update_trailing_stop_loss(test_position, 87.50)
    if new_sl:
        print(f"New trailing SL: {new_sl:.3f}")
        test_position.sl_price = new_sl
    
    # Get SL info
    info = slm.get_stop_loss_info(test_position)
    print(f"\nStop-Loss Info:")
    for key, value in info.items():
        if key == 'parameters':
            print(f"  {key}:")
            for param, param_value in value.items():
                print(f"    {param}: {param_value}")
        else:
            print(f"  {key}: {value}")
