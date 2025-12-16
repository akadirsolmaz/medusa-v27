# =============================================================================
# MEDUSA V2.7 - PORTFOLIO OPTIMIZER (FAANG EDITION)
# -----------------------------------------------------------------------------
# Dosya: src/application/services/portfolio_optimizer.py
# Mimari AdÄ±m: 6.5 (Risk Service)
# Versiyon: 2.0.0 (Production Grade: Annualized Vol & Type Safety)
# AÃ§Ä±klama: Pydantic validasyonu ve Finansal Matematik ile risk hesabÄ±.
# =============================================================================

import logging
import numpy as np
import pandas as pd
from typing import Optional
from pydantic import BaseModel, Field
import sys
from pathlib import Path

# Path Injection
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[3]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception as e:
    print(f"âŒ Path Setup Error: {e}")

from medusa.infrastructure.market_data.hot_db_provider import get_hot_db_provider

logger = logging.getLogger("PortfolioOptimizer")

# --- CONFIGURATION (Ayarlar) ---
# Ä°lerde global config dosyasÄ±na taÅŸÄ±nabilir
class OptimizerConfig:
    BENCHMARK_SYMBOL = "F_XU030"
    LOOKBACK_BARS = 500             # Analiz edilecek bar sayÄ±sÄ±
    TRADING_DAYS = 252              # Bir yÄ±ldaki iÅŸ gÃ¼nÃ¼
    VIOP_MINUTES_PER_DAY = 525      # 09:30 - 18:15 (8 saat 45 dk)
    
    # YÄ±llÄ±klandÄ±rÄ±lmÄ±ÅŸ Volatilite EÅŸikleri
    # %20 altÄ± -> DÃ¼ÅŸÃ¼k Risk
    # %40 Ã¼stÃ¼ -> YÃ¼ksek Risk
    THRESHOLD_LOW = 0.20
    THRESHOLD_HIGH = 0.40

# --- DATA MODELS (Type Safety) ---
class RiskProfile(BaseModel):
    allocation: float = Field(..., ge=0.0, le=1.0, description="Ä°ÅŸlem baÅŸÄ±na sermaye oranÄ±")
    max_positions: int = Field(..., ge=1, description="Maksimum aÃ§Ä±k pozisyon")
    max_sector: int = Field(..., ge=1, description="SektÃ¶r baÅŸÄ±na limit")
    description: str

class MarketRegimeResult(BaseModel):
    regime: str
    profile: RiskProfile
    volatility_score: float
    is_default: bool = False

class PortfolioOptimizer:
    """
    Piyasa koÅŸullarÄ±na gÃ¶re sermaye daÄŸÄ±lÄ±mÄ±nÄ± optimize eder.
    Metodoloji: Annualized Realized Volatility (M1 Data)
    """
    def __init__(self):
        self.db_provider = get_hot_db_provider()
        self.config = OptimizerConfig()
        
        # Risk Profilleri (Optimize EdilmiÅŸ Oranlar)
        self.profiles = {
            "LOW_VOL": RiskProfile(
                allocation=0.12, max_positions=7, max_sector=2, 
                description="AGGRESSIVE (Low Vol < 20%)"
            ),
            "NORMAL_VOL": RiskProfile(
                allocation=0.10, max_positions=6, max_sector=1, 
                description="BALANCED (Normal Vol)"
            ),
            "HIGH_VOL": RiskProfile(
                allocation=0.08, max_positions=3, max_sector=1, 
                description="DEFENSIVE (High Vol > 40%)"
            )
        }
        
        logger.info("ğŸ§  PortfolioOptimizer v2.0 initialized (FAANG Specs)")

    def get_market_regime(self) -> MarketRegimeResult:
        """
        Piyasa rejimini analiz eder ve Pydantic modeli dÃ¶ner.
        """
        try:
            # 1. Veri Ã‡ekimi
            history = self.db_provider.get_history(
                self.config.BENCHMARK_SYMBOL, "M1", limit=self.config.LOOKBACK_BARS
            )
            
            # Veri Validasyonu
            if history.empty or len(history) < 100:
                logger.warning("âš ï¸ Insufficient Data. Fallback to NORMAL.")
                return self._get_fallback_result()

            # 2. Getiri HesabÄ± ve NaN TemizliÄŸi
            returns = history['Close'].pct_change().dropna()
            
            if len(returns) < 100:
                logger.warning("âš ï¸ Insufficient Returns after cleaning. Fallback.")
                return self._get_fallback_result()

            # 3. YÄ±llÄ±klandÄ±rÄ±lmÄ±ÅŸ Volatilite HesabÄ± (Annualized Volatility)
            # FormÃ¼l: StdDev * Sqrt(252 gÃ¼n * 525 dk)
            annual_factor = np.sqrt(self.config.TRADING_DAYS * self.config.VIOP_MINUTES_PER_DAY)
            current_vol = returns.std() * annual_factor
            
            # 4. Rejim KararÄ±
            if current_vol < self.config.THRESHOLD_LOW:
                regime = "LOW_VOL"
            elif current_vol > self.config.THRESHOLD_HIGH:
                regime = "HIGH_VOL"
            else:
                regime = "NORMAL_VOL"
            
            return MarketRegimeResult(
                regime=regime,
                profile=self.profiles[regime],
                volatility_score=float(current_vol)
            )

        except Exception as e:
            logger.error(f"âŒ Optimization Error: {e}")
            return self._get_fallback_result()

    def _get_fallback_result(self) -> MarketRegimeResult:
        """Hata durumunda gÃ¼venli varsayÄ±lan deÄŸerleri dÃ¶ner"""
        return MarketRegimeResult(
            regime="NORMAL_VOL",
            profile=self.profiles["NORMAL_VOL"],
            volatility_score=0.0,
            is_default=True
        )

# Singleton
_optimizer = None
def get_portfolio_optimizer():
    global _optimizer
    if _optimizer is None:
        _optimizer = PortfolioOptimizer()
    return _optimizer