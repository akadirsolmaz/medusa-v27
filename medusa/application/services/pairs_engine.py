# =============================================================================
# MEDUSA V2.7 - PAIRS ENGINE
# -----------------------------------------------------------------------------
# Dosya: src/application/services/pairs_engine.py
# Doküman Referans: 3.3.3 (Pairs İş Akışı Yöneticisi)
# Versiyon: 1.0.0
# =============================================================================

import asyncio
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime

from ...core.entities.signal import Signal, SignalType
from ...strategies.pairs_trading.signals import PairSignalGenerator
from ..services.signal_engine import SignalEngine
from ..services.trading_engine import TradingEngine
from ..services.portfolio_manager import get_portfolio_manager


@dataclass
class PairConfig:
    symbol_a: str
    symbol_b: str
    lookback_period: int = 90  # Gün
    z_entry_threshold: float = 2.0
    z_exit_threshold: float = 0.5
    enabled: bool = True


class PairsEngine:
    """Pairs Trading iş akışı yöneticisi (Doküman 3.3.3)"""
    
    def __init__(self):
        self.signal_generator = PairSignalGenerator()
        self.signal_engine = SignalEngine()
        self.trading_engine = TradingEngine()
        self.portfolio_manager = get_portfolio_manager()
        
        # Configurable pairs
        self.pairs: List[PairConfig] = [
            PairConfig(symbol_a="AKBNK", symbol_b="GARAN"),
            PairConfig(symbol_a="THYAO", symbol_b="TKBNK"),
            PairConfig(symbol_a="ASELS", symbol_b="TAVHL"),
        ]
        
        self.active_pairs: Dict[str, Dict] = {}  # symbol_pair -> {state, signal, etc.}
    
    async def run_cycle(self) -> List[Signal]:
        """
        Bir trading cycle çalıştır
        
        Returns:
            List[Signal]: Üretilen sinyaller
        """
        signals = []
        
        for pair in self.pairs:
            if not pair.enabled:
                continue
            
            # 1. Sinyal üret
            signal = await self._generate_pair_signal(pair)
            if signal:
                signals.append(signal)
                
                # 2. Risk kontrolü
                if self._passes_risk_checks(signal, pair):
                    # 3. Trading engine'e iletilir (gerçek implementasyonda)
                    self.active_pairs[f"{pair.symbol_a}_{pair.symbol_b}"] = {
                        "signal": signal,
                        "timestamp": datetime.now(),
                        "pair_config": pair
                    }
        
        return signals
    
    async def _generate_pair_signal(self, pair: PairConfig) -> Optional[Signal]:
        """Çift için sinyal üret"""
        try:
            # Gerçek implementasyonda: Veri çek, analiz yap, sinyal üret
            # Burada basitleştirilmiş versiyon
            
            # Sinyal generator'ü kullan
            spread_data = await self._get_spread_data(pair.symbol_a, pair.symbol_b, pair.lookback_period)
            
            if not spread_data or len(spread_data) < 20:
                return None
            
            z_score = self.signal_generator.calculate_zscore(spread_data)
            
            if abs(z_score) > pair.z_entry_threshold:
                signal_type = SignalType.LONG if z_score < -pair.z_entry_threshold else SignalType.SHORT
                
                return Signal(
                    symbol=f"{pair.symbol_a}_{pair.symbol_b}",
                    type=signal_type,
                    score=abs(z_score),
                    timestamp=datetime.now(),
                    metadata={
                        "pair": f"{pair.symbol_a}/{pair.symbol_b}",
                        "z_score": z_score,
                        "entry_threshold": pair.z_entry_threshold,
                        "lookback": pair.lookback_period
                    }
                )
            
            # Exit sinyali kontrolü
            active_key = f"{pair.symbol_a}_{pair.symbol_b}"
            if active_key in self.active_pairs and abs(z_score) < pair.z_exit_threshold:
                active_signal = self.active_pairs[active_key]["signal"]
                
                return Signal(
                    symbol=f"{pair.symbol_a}_{pair.symbol_b}",
                    type=SignalType.EXIT,
                    score=abs(z_score),
                    timestamp=datetime.now(),
                    metadata={
                        "pair": f"{pair.symbol_a}/{pair.symbol_b}",
                        "z_score": z_score,
                        "exit_threshold": pair.z_exit_threshold,
                        "original_signal": active_signal.type.value
                    }
                )
                
        except Exception as e:
            print(f"⚠️ Pairs signal error for {pair.symbol_a}/{pair.symbol_b}: {e}")
        
        return None
    
    async def _get_spread_data(self, symbol_a: str, symbol_b: str, lookback: int) -> List[float]:
        """Spread verisi getir (basitleştirilmiş)"""
        # Gerçek implementasyonda: hot_db_provider'dan veri çek
        # Burada mock data döndürüyoruz
        import random
        return [random.uniform(-2.5, 2.5) for _ in range(lookback)]
    
    def _passes_risk_checks(self, signal: Signal, pair: PairConfig) -> bool:
        """Risk kontrollerinden geçiyor mu?"""
        # Portfolio manager ile kontrol
        portfolio_summary = self.portfolio_manager.get_portfolio_summary()
        
        # Maksimum pozisyon kontrolü
        if portfolio_summary["available_slots"] <= 0:
            return False
        
        # Sembol bazlı kontrol (basitleştirilmiş)
        symbol = signal.symbol.split("_")[0] if "_" in signal.symbol else signal.symbol
        
        # Dummy position size
        position_size = 1000  # Gerçekte position_sizing ile hesaplanacak
        
        return self.portfolio_manager.can_open_position(
            symbol=symbol,
            position_size=position_size,
            current_capital=100000  # Gerçekte portföy capital'inden alınacak
        )
    
    def get_active_pairs_status(self) -> Dict:
        """Aktif çiftlerin durumunu getir"""
        status = {}
        for pair_key, pair_data in self.active_pairs.items():
            status[pair_key] = {
                "signal": pair_data["signal"].type.value,
                "score": pair_data["signal"].score,
                "timestamp": pair_data["timestamp"].isoformat(),
                "symbols": pair_data["pair_config"].symbol_a + "/" + pair_data["pair_config"].symbol_b
            }
        return status


# Singleton
_pairs_engine = None

def get_pairs_engine() -> PairsEngine:
    global _pairs_engine
    if _pairs_engine is None:
        _pairs_engine = PairsEngine()
    return _pairs_engine
