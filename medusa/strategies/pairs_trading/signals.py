# =============================================================================
# MEDUSA V2.7 HYBRID TRADING SYSTEM - SIGNALS (FAANG GRADE)
# -----------------------------------------------------------------------------
# Dosya: src/strategies/pairs_trading/signals.py
# Mimari AdÄ±m: 5 (Strategy / Logic)
# Versiyon: 2.0.1 (Fix: Added missing 'Any' import)
# AÃ§Ä±klama: Kalman Filtresi tabanlÄ±, tip korumalÄ± sinyal motoru.
# =============================================================================

import sys
from pathlib import Path
from threading import Lock

# --- PATH INJECTION ---
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[3]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception as e:
    print(f"âŒ Path Setup Error: {e}")

import numpy as np
import pandas as pd
# FIX: 'Any' eklendi
from typing import Dict, Optional, Tuple, List, Union, Any
import logging
from datetime import datetime

# Pydantic Imports (Tip GÃ¼venliÄŸi iÃ§in)
try:
    from pydantic import BaseModel, Field, field_validator
except ImportError:
    print("âŒ Pydantic not found. Please install: pip install pydantic")
    sys.exit(1)

# MEDUSA Imports
try:
    from medusa.config.settings import settings
    from medusa.infrastructure.market_data.hot_db_provider import get_hot_db_provider
except ImportError as e:
    print(f"âŒ Import Error: {e}")
    raise

logger = logging.getLogger("PairsSignals")

# ====================== DATA MODELS (PYDANTIC) ======================

class SignalResult(BaseModel):
    """
    Sinyal motorunun Ã§Ä±ktÄ±sÄ±nÄ± standartlaÅŸtÄ±ran model.
    GevÅŸek Dict yerine katÄ± tip kontrolÃ¼ saÄŸlar.
    """
    timestamp: datetime
    pair_id: str
    symbol_y: str  # BaÄŸÄ±mlÄ± (Leg 1)
    symbol_x: str  # BaÄŸÄ±msÄ±z (Leg 2)
    price_y: float
    price_x: float
    beta: float
    z_score: float
    status: str = Field(pattern='^(OK|WAIT|ERROR)$')
    # FIX: Any artÄ±k tanÄ±mlÄ±
    meta: Dict[str, Any] = Field(default_factory=dict) 

    @property
    def is_tradable(self) -> bool:
        return self.status == 'OK'

# ====================== KALMAN FILTER ENGINE ======================

class KalmanFilter1D:
    """
    Tek DeÄŸiÅŸkenli (1D) Kalman Filtresi.
    Numerik kararlÄ±lÄ±k iÃ§in optimize edilmiÅŸtir.
    """
    __slots__ = ['state_mean', 'state_cov', 'delta', 'R']

    def __init__(self, delta=1e-5, R=1e-3):
        self.state_mean = 0.0  # Beta
        self.state_cov = 1.0   # P
        self.delta = delta     # Q (Process Noise)
        self.R = R             # R (Measurement Noise)

    def update(self, y: float, x: float) -> float:
        """
        State gÃ¼ncellemesi yapar.
        y: Log Price Y
        x: Log Price X
        """
        # 1. Prediction Step
        self.state_cov += self.delta

        # 2. Correction Step
        # S = Varyans (Residual Covariance)
        S = (x ** 2) * self.state_cov + self.R
        
        # SÄ±fÄ±ra bÃ¶lme korumasÄ± (Epsilon)
        if S < 1e-9: 
            return self.state_mean
            
        K = (self.state_cov * x) / S

        # Innovation (Error)
        y_hat = x * self.state_mean
        error = y - y_hat

        # State Update
        self.state_mean += K * error
        self.state_cov *= (1 - K * x)

        return self.state_mean

# ====================== SIGNAL GENERATOR (ENGINE) ======================

class PairsSignalGenerator:
    """
    Thread-safe, Production-ready Sinyal Motoru.
    """
    _instance = None
    _lock = Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(PairsSignalGenerator, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance

    def __init__(self):
        if self._initialized: return
        
        self.filters: Dict[str, KalmanFilter1D] = {}
        self.filter_lock = Lock() # Filtre eriÅŸimi iÃ§in ayrÄ± kilit
        self.db_provider = get_hot_db_provider()
        self.logger = logging.getLogger("PairsSignals")
        self._initialized = True

    def _get_filter(self, pair_id: str) -> KalmanFilter1D:
        """Thread-safe filter retrieval"""
        with self.filter_lock:
            if pair_id not in self.filters:
                self.filters[pair_id] = KalmanFilter1D(delta=1e-5, R=1e-3)
            return self.filters[pair_id]

    def analyze_pair(self, 
                     pair_id: str, 
                     leg1_symbol: str, 
                     leg2_symbol: str, 
                     timeframe: str = "M1", 
                     lookback: int = 50) -> Optional[SignalResult]:
        """
        Analiz yapar ve Pydantic Modeli dÃ¶ner.
        """
        try:
            # 1. Sembol Standardizasyonu
            sym1 = leg1_symbol if leg1_symbol.startswith("F_") else f"F_{leg1_symbol}"
            sym2 = leg2_symbol if leg2_symbol.startswith("F_") else f"F_{leg2_symbol}"
            
            # 2. Veri Ã‡ekme (Hot DB)
            pair_data = self.db_provider.get_pair_data(sym1, sym2, timeframe, limit=lookback)
            df = pair_data.get('aligned')
            
            if df is None or df.empty or len(df) < 20:
                self.logger.warning(f"Yetersiz veri: {pair_id} (Rows: {len(df) if df is not None else 0})")
                return None

            # 3. SayÄ±sal Koruma (FAANG StandardÄ±)
            # Logaritma almadan Ã¶nce negatif veya sÄ±fÄ±rlarÄ± 1e-8 ile deÄŸiÅŸtir
            prices_y = np.maximum(df[sym1].values, 1e-8)
            prices_x = np.maximum(df[sym2].values, 1e-8)
            
            log_y = np.log(prices_y)
            log_x = np.log(prices_x)

            # 4. Kalman Filtresi (Iteratif)
            kf = self._get_filter(pair_id)
            current_beta = 1.0
            
            for i in range(len(df)):
                current_beta = kf.update(log_y[i], log_x[i])

            # 5. Z-Score Hesapla (Vectorized)
            # Spread = log(Y) - beta * log(X)
            spread_series = log_y - current_beta * log_x
            
            mean = np.mean(spread_series)
            std = np.std(spread_series)
            
            current_spread = spread_series[-1]
            z_score = 0.0
            
            if std > 1e-9: # SÄ±fÄ±ra bÃ¶lme korumasÄ±
                z_score = (current_spread - mean) / std

            # 6. SonuÃ§ Paketleme (Pydantic)
            return SignalResult(
                timestamp=df.index[-1],
                pair_id=pair_id,
                symbol_y=sym1,
                symbol_x=sym2,
                price_y=float(prices_y[-1]),
                price_x=float(prices_x[-1]),
                beta=float(current_beta),
                z_score=float(z_score),
                status='OK',
                meta={
                    "mean": float(mean),
                    "std": float(std),
                    "spread": float(current_spread),
                    "data_points": len(df)
                }
            )
            
        except Exception as e:
            self.logger.error(f"Critical Analysis Error ({pair_id}): {e}")
            return None

# Singleton Accessor
signal_generator = PairsSignalGenerator()

# --- SMART TEST CODE (Scans for valid data) ---
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s', datefmt='%H:%M:%S')
    print("\n" + "="*60)
    print("ğŸ§ª SIGNAL GENERATOR TEST (SMART SCAN)")
    print("="*60)
    
    try:
        # SaÄŸlÄ±k kontrolÃ¼
        print("1. Checking DB Connection...")
        if not get_hot_db_provider().health_check()[0]:
            print("âŒ DB Not Healthy!")
            sys.exit(1)
            
        roots = list(settings.allowed_roots)
        print(f"2. Scanning {len(roots)} symbols for a valid pair...")
        
        valid_pair_found = False
        
        # Sadece ilk 2'ye bakma, verisi olan ilk Ã§ifti bulana kadar tara
        for i in range(len(roots) - 1):
            s1 = roots[i]
            # YanÄ±ndaki ile dene (basit mantÄ±k)
            s2 = roots[i+1] 
            
            pid = f"{s1}-{s2}"
            # print(f"   Checking: {pid}...", end="\r") # Progress indicator
            
            # HÄ±zlÄ± kontrol iÃ§in limit=50 yeterli
            result = signal_generator.analyze_pair(pid, s1, s2, lookback=50)
            
            if result:
                print(f"\nâœ… VALID DATA FOUND: {pid}")
                print("-" * 40)
                
                # DetaylÄ± analiz
                start = datetime.now()
                # Cache miss (ilk defa Ã§ekiliyor olabilir veya cache temizlenmiÅŸtir)
                full_result = signal_generator.analyze_pair(pid, s1, s2, lookback=100) 
                elapsed = (datetime.now() - start).total_seconds() * 1000
                
                print(f"âœ… Result Object (Pydantic):")
                print(f"   Timestamp: {full_result.timestamp}")
                print(f"   Beta     : {full_result.beta:.4f}")
                print(f"   Z-Score  : {full_result.z_score:.4f}")
                print(f"   Status   : {full_result.status}")
                print(f"   Calc Time: {elapsed:.2f}ms")
                print(f"   Data Pts : {full_result.meta['data_points']}")
                
                if abs(full_result.z_score) > 2.0:
                    print("ğŸš€ STATUS: TRADABLE SIGNAL (Z > 2.0)")
                else:
                    print("ğŸ’¤ STATUS: NEUTRAL")
                
                valid_pair_found = True
                break # Bir tane bulmamÄ±z yeterli
        
        if not valid_pair_found:
            print("\nâŒ No pairs with sufficient matching data found in the scanned list.")
            print("   Please check database population.")
            
        print("\n" + "="*60)
        print("âœ… TEST COMPLETE")
        
    except Exception as e:
        print(f"\nâŒ ERROR: {e}")
        import traceback
        traceback.print_exc()