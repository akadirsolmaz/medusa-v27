"""
Risk Configuration Module - FIXED VERSION
"""

from enum import Enum

class StopLossType(Enum):
    """Stop loss types - Document 5.5.1"""
    STATIC = "static"
    ATR = "atr"
    TRAILING = "trailing"
    TRAILING_ATR = "trailing_atr"

class RiskConfig:
    """Risk configuration - FIXED"""
    
    def __init__(self):
        # Loss limits
        self.daily_loss_limit = -0.02  # -2%
        self.max_drawdown_limit = -0.10  # -10%
        
        # Position sizing
        self.position_sizing_method = "volatility"
        self.risk_per_trade = 0.02  # 2%
        
        # Stop loss
        self.stop_loss_type = StopLossType.TRAILING_ATR
        
        # Force close time (Document 5.3.1) - FIXED: both attributes
        self.force_close_time = "17:50"
        self.daily_force_close_time = "17:50"  # For test compatibility
        
        # Sector exposure (Document 5.4.1)
        self.max_sector_exposure = 1  # Max 1 position per sector
        
        # Other risk parameters
        self.max_volatility_multiplier = 2.0
        self.min_liquidity_requirement = 1000
        self.max_position_duration_hours = 24
        
        # Stop loss parameters
        self.stop_loss_percent = 0.02  # 2%
        self.atr_multiplier = 2.0
        self.trailing_distance = 0.01  # 1%
