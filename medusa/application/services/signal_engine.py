# =============================================================================
# MEDUSA V2.7 - SIGNAL ENGINE (APPLICATION LAYER)
# -----------------------------------------------------------------------------
# Dosya: src/application/services/signal_engine.py
# Mimari AdÃ„Â±m: 6 (Application Logic)
# Versiyon: 2.0.0 (Integration: Wraps Kalman Strategy)
# AÃƒÂ§Ã„Â±klama: Strateji katmanÃ„Â±nÃ„Â± (signals.py) kullanarak trading sinyalleri ÃƒÂ¼retir.
# =============================================================================

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
import sys
from pathlib import Path

# Path Injection
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[3]
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception as e:
    print(f"Ã¢ÂÅ’ Path Setup Error: {e}")

# MEDUSA Imports
from medusa.config.settings import settings
from medusa.strategies.pairs_trading.signals import signal_generator, SignalResult

logger = logging.getLogger("SignalEngine")

class SignalType(Enum):
    PAIRS_TRADING = "pairs_trading"
    # Gelecekte eklenebilir: BREAKOUT, MEAN_REVERSION vs.

class SignalDirection(Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    EXIT = "EXIT"
    NEUTRAL = "NEUTRAL"

@dataclass
class Signal:
    """Standardized Signal Entity for Trading Engine"""
    symbol: str          # Ã„Â°Ã…Å¸lem yapÃ„Â±lacak ana sembol
    pair_symbol: str     # EÃ…Å¸leÃ…Å¸en sembol (Hedge iÃƒÂ§in)
    signal_type: SignalType
    direction: SignalDirection
    strength: float      # 0.0 - 1.0 (Z-Score Ã…Å¸iddeti)
    confidence: float    # 0.0 - 1.0 (Model gÃƒÂ¼veni)
    timestamp: datetime
    price: float
    hedge_ratio: float   # Beta
    z_score: float
    metadata: Dict[str, Any] = None

    def to_dict(self):
        return asdict(self)

class SignalEngine:
    """
    Orchestrator for Signal Generation.
    Delegates complex math to Strategy Layer (signals.py).
    """
    
    def __init__(self):
        self.settings = settings
        self.strategy = signal_generator # Kalman Engine
        self.generated_count = 0
        
        # Basit bir ÃƒÂ§ift listesi oluÃ…Å¸turucu (ProdÃƒÂ¼ksiyonda daha akÃ„Â±llÃ„Â± olabilir)
        self.pairs = self._generate_pairs_list()
        
        logger.info("ÄŸÅ¸Å¡â‚¬ SignalEngine initialized")
        logger.info(f"   Strategy: Kalman Filter Pairs Trading")
        logger.info(f"   Active Pairs: {len(self.pairs)}")

    def _generate_pairs_list(self) -> List[tuple]:
        """
        Config'deki sembollerden ÃƒÂ§iftler oluÃ…Å¸turur.
        Ã…Âimdilik ardÃ„Â±Ã…Å¸Ã„Â±k ÃƒÂ§iftler: (Sym1, Sym2), (Sym3, Sym4)...
        """
        roots = list(self.settings.allowed_roots)
        pairs = []
        for i in range(0, len(roots) - 1, 2):
            if i + 1 < len(roots):
                pairs.append((roots[i], roots[i+1]))
        return pairs

    def generate_all_signals(self) -> List[Signal]:
        """
        TÃƒÂ¼m ÃƒÂ§iftleri tarar ve geÃƒÂ§erli sinyalleri dÃƒÂ¶ndÃƒÂ¼rÃƒÂ¼r.
        """
        valid_signals = []
        
        for s1, s2 in self.pairs:
            pair_id = f"{s1}-{s2}"
            
            # Strateji KatmanÃ„Â±na Ãƒâ€¡aÃ„Å¸rÃ„Â± (Math happens here)
            # Lookback 50-100 bar idealdir
            result = self.strategy.analyze_pair(pair_id, s1, s2, lookback=100)
            
            if result and result.status == 'OK':
                signal = self._convert_to_trading_signal(result)
                if signal:
                    valid_signals.append(signal)
        
        self.generated_count += len(valid_signals)
        return valid_signals

    def _convert_to_trading_signal(self, result: SignalResult) -> Optional[Signal]:
        """
        Matematiksel sonucu (Z-Score), Ticari Sinyale (AL/SAT) dÃƒÂ¶nÃƒÂ¼Ã…Å¸tÃƒÂ¼rÃƒÂ¼r.
        Thresholds:
            Z > 2.0  -> SHORT Spread (Sell Y, Buy X)
            Z < -2.0 -> LONG Spread  (Buy Y, Sell X)
            |Z| < 0.5 -> EXIT Positions
        """
        z = result.z_score
        direction = SignalDirection.NEUTRAL
        strength = min(abs(z) / 4.0, 1.0) # 4 sigma max strength kabulÃƒÂ¼
        
        # --- LOGIC RULES ---
        if z > 2.0:
            # Spread ÃƒÂ§ok yÃƒÂ¼ksek, dÃƒÂ¼Ã…Å¸mesi beklenir.
            # Spread = Y - beta*X
            # DÃƒÂ¼Ã…Å¸mesi iÃƒÂ§in: Y Sat, X Al
            direction = SignalDirection.SHORT 
        
        elif z < -2.0:
            # Spread ÃƒÂ§ok dÃƒÂ¼Ã…Å¸ÃƒÂ¼k, yÃƒÂ¼kselmesi beklenir.
            # YÃƒÂ¼kselmesi iÃƒÂ§in: Y Al, X Sat
            direction = SignalDirection.LONG
            
        elif abs(z) < 0.5:
            # Spread normale dÃƒÂ¶ndÃƒÂ¼, pozisyon kapat
            direction = SignalDirection.EXIT
        
        else:
            return None # NÃƒÂ¶tr bÃƒÂ¶lge, iÃ…Å¸lem yok

        # Sinyal Yarat (Ana sembol Y yani Leg1 ÃƒÂ¼zerinden)
        return Signal(
            symbol=result.symbol_y,       # Ana iÃ…Å¸lem (Ãƒâ€“rn: F_AKBNK)
            pair_symbol=result.symbol_x,  # Hedge bacaÃ„Å¸Ã„Â± (Ãƒâ€“rn: F_GARAN)
            signal_type=SignalType.PAIRS_TRADING,
            direction=direction,
            strength=strength,
            confidence=0.85, # Kalman filtresi yÃƒÂ¼ksek gÃƒÂ¼venlidir
            timestamp=result.timestamp,
            price=result.price_y,
            hedge_ratio=result.beta,
            z_score=z,
            metadata={
                "mean": result.meta.get("mean"),
                "std": result.meta.get("std"),
                "leg2_price": result.price_x
            }
        )

# Singleton
_signal_engine = None
def get_signal_engine():
    global _signal_engine
    if _signal_engine is None:
        _signal_engine = SignalEngine()
    return _signal_engine

# --- TEST ---
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
    print("\nÄŸÅ¸Â§Âª SIGNAL ENGINE (APP LAYER) TEST")
    
    engine = get_signal_engine()
    print(f"Scanning {len(engine.pairs)} pairs...")
    
    signals = engine.generate_all_signals()
    
    print(f"\nÃ¢Å“â€¦ Generated {len(signals)} Actionable Signals")
    for s in signals:
        print(f"   ÄŸÅ¸â€œÂ¢ {s.direction.value} {s.symbol} (Hedge: {s.pair_symbol}) | Z: {s.z_score:.2f}")
