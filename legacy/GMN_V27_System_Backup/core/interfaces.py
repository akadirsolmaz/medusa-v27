# core/interfaces.py
"""
MEDUSA - Core Interface Definitions.
Defines strict contracts for the upcoming Signal Engine.
"""

from typing import Protocol, List, Tuple, Dict
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

class SignalType(str, Enum):
    """Allowed signal types."""
    LONG_SPREAD = "LONG_SPREAD"   # Long A, Short B
    SHORT_SPREAD = "SHORT_SPREAD" # Short A, Long B
    EXIT_TP = "EXIT_TP"
    EXIT_SL = "EXIT_SL"

@dataclass(frozen=True)
class MarketDataPacket:
    """Immutable data structure for strategy processing."""
    symbol: str
    timestamp: datetime
    close: float
    volume: int
    timeframe: str # 'M1', 'M5', 'M15'

@dataclass(frozen=True)
class TradeSignal:
    """Output contract for Signal Engine."""
    pair_id: str
    leg_a: str
    leg_b: str
    signal: SignalType
    z_score: float
    timestamp: datetime
    metadata: Dict[str, float] # Store RSI, Spread, etc.

class IPairFinder(Protocol):
    """Contract for Pair Discovery."""
    def get_pairs(self) -> List[Tuple[str, str, str]]:
        ...

class ISignalEngine(Protocol):
    """Contract for Strategy Execution."""
    def analyze_pair(self, leg_a_data: List[MarketDataPacket], leg_b_data: List[MarketDataPacket]) -> TradeSignal:
        """
        Processes market data to generate trade signals.
        Must handle Z-Score calculation (M5) and Trend Filtering (M15).
        """
        ...