# =============================================================================
# MEDUSA V2.7 - TRADING ENGINE (APPLICATION LAYER)
# -----------------------------------------------------------------------------
# Dosya: src/application/services/trading_engine.py
# Mimari AdÄ±m: 7 (Execution Logic)
# Versiyon: 1.7.0 (Consumer of FAANG Optimizer)
# AÃ§Ä±klama: Pydantic model tabanlÄ± risk parametrelerini iÅŸler.
# =============================================================================

import logging
from typing import Dict, List, Optional
from datetime import datetime
import uuid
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

# MEDUSA Imports
from medusa.application.services.signal_engine import get_signal_engine, Signal, SignalDirection
from medusa.application.services.portfolio_optimizer import get_portfolio_optimizer

logger = logging.getLogger("TradingEngine")

# --- VIOP KONTRAT AYARLARI ---
VIOP_MULTIPLIERS = {
    "F_XU030": 10, "F_XLBNK": 10, "F_XUY10": 10, "F_USDTRY": 1000, "DEFAULT": 100
}

SECTOR_MAP = {
    "AKBNK": "BANKA", "GARAN": "BANKA", "YKBNK": "BANKA", "ISCTR": "BANKA", "VAKBN": "BANKA", "HALKB": "BANKA", "TSKB": "BANKA", "SKBNK": "BANKA", "ALBAR": "BANKA",
    "THYAO": "ULASTIRMA", "PGSUS": "ULASTIRMA", "TAVHL": "ULASTIRMA",
    "TUPRS": "KIMYA", "PETKM": "KIMYA", "SASA": "KIMYA", "HEKTS": "KIMYA",
    "EREGL": "METAL", "KRDMD": "METAL", "ISDMR": "METAL", "KOZAL": "METAL", "KOZAA": "METAL",
    "KCHOL": "HOLDING", "SAHOL": "HOLDING", "DOHOL": "HOLDING", "TEKTU": "HOLDING", "AGHOL": "HOLDING", "ALARK": "HOLDING",
    "EKGYO": "GYO", "ISGYO": "GYO",
    "BIMAS": "PERAKENDE", "MGROS": "PERAKENDE", "SOKM": "PERAKENDE",
    "ENJSA": "ENERJI", "AKSEN": "ENERJI", "ODAS": "ENERJI", "ZOREN": "ENERJI", "ASTOR": "ENERJI", "SMRTG": "ENERJI",
    "FROTO": "OTOMOTIV", "TOASO": "OTOMOTIV", "TTRAK": "OTOMOTIV", "DOAS": "OTOMOTIV",
    "TCELL": "TELEKOM", "TTKOM": "TELEKOM",
    "ARCLK": "DAYANIKLI", "VESTL": "DAYANIKLI",
    "XU030": "ENDEKS", "XLBNK": "ENDEKS", "XUY10": "ENDEKS"
}

TARGET_LEVERAGE = 5.0      

class PositionStatus:
    OPEN = "OPEN"
    CLOSED = "CLOSED"

class Position:
    def __init__(self, signal: Signal, entry_price_leg1: float, entry_price_leg2: float, 
                 qty1: int, qty2: int, leverage: float):
        
        self.id = str(uuid.uuid4())[:8]
        self.symbol_leg1 = signal.symbol
        self.symbol_leg2 = signal.pair_symbol
        self.direction = signal.direction
        self.hedge_ratio = abs(signal.hedge_ratio)
        
        self.sec1 = self._detect_sector(self.symbol_leg1)
        self.sec2 = self._detect_sector(self.symbol_leg2)
        
        if self.sec1 == self.sec2 and self.sec1 != "DIGER":
            self.pair_sector = self.sec1
            self.is_intra_sector = True
        else:
            self.pair_sector = "MIXED"
            self.is_intra_sector = False
        
        self.entry_price1 = entry_price_leg1
        self.entry_price2 = entry_price_leg2
        self.entry_time = datetime.now()
        self.status = PositionStatus.OPEN
        self.pnl = 0.0
        
        self.qty1 = qty1
        self.qty2 = qty2
        
        self.mult1 = self._get_multiplier(self.symbol_leg1)
        self.mult2 = self._get_multiplier(self.symbol_leg2)
        
        self.notional1 = self.entry_price1 * self.qty1 * self.mult1
        self.notional2 = self.entry_price2 * self.qty2 * self.mult2
        self.total_notional = self.notional1 + self.notional2
        
        self.margin_used = self.total_notional / leverage
        
        if self.direction == SignalDirection.LONG:
            self.dir1_str, self.dir2_str = "LONG", "SHORT"
        else:
            self.dir1_str, self.dir2_str = "SHORT", "LONG"
            
        sector_info = f"SektÃ¶r: {self.pair_sector}" if self.is_intra_sector else "SektÃ¶r: KARMA/HEDGE"
        
        logger.info(
            f"â• POS OPEN [{self.id}]: "
            f"{self.dir1_str} {self.symbol_leg1} ({self.qty1} K.) âš¡ "
            f"{self.dir2_str} {self.symbol_leg2} ({self.qty2} K.) "
            f"[Margin: {self.margin_used:,.0f}â‚º | {sector_info}]"
        )

    def _get_multiplier(self, symbol: str) -> int:
        for key, val in VIOP_MULTIPLIERS.items():
            if key in symbol: return val
        return VIOP_MULTIPLIERS["DEFAULT"]
    
    def _detect_sector(self, symbol: str) -> str:
        core = symbol.replace("F_", "").split("0")[0]
        return SECTOR_MAP.get(core, "DIGER")

    def close(self, exit_price1: float, exit_price2: float):
        self.status = PositionStatus.CLOSED
        pnl1 = (exit_price1 - self.entry_price1) * self.qty1 * self.mult1
        pnl2 = (exit_price2 - self.entry_price2) * self.qty2 * self.mult2
        realized_pnl1 = pnl1 if self.dir1_str == "LONG" else -pnl1
        realized_pnl2 = pnl2 if self.dir2_str == "LONG" else -pnl2
        self.pnl = realized_pnl1 + realized_pnl2
        logger.info(f"â– POS CLOSED [{self.id}]: Net PnL: {self.pnl:+.2f} TL")

class TradingEngine:
    def __init__(self):
        self.signal_engine = get_signal_engine()
        self.optimizer = get_portfolio_optimizer()
        
        self.positions: Dict[str, Position] = {} 
        self.balance = 100000.0 
        
        # Dinamik DeÄŸiÅŸkenler
        self.current_allocation = 0.10
        self.current_max_pos = 6
        self.current_max_sector = 1 
        self.market_regime = "INIT"
        self.vol_score = 0.0
        
        logger.info("ğŸš€ TradingEngine initialized (FAANG INTEGRATION)")

    def run_cycle(self):
        self._update_risk_parameters()
        
        logger.info(f"--- Cycle Start (Regime: {self.market_regime} | Vol: {self.vol_score:.1f}%) ---")
        
        signals = self.signal_engine.generate_all_signals()
        for signal in signals:
            self.process_signal(signal)
            
        self._report_portfolio()

    def _update_risk_parameters(self):
        """
        Pydantic Modeli (MarketRegimeResult) Ã¼zerinden gÃ¼ncelleme yapar.
        """
        result = self.optimizer.get_market_regime()
        
        # Obje tabanlÄ± eriÅŸim (Dict key yerine .attribute)
        self.market_regime = result.regime
        self.vol_score = result.volatility_score * 100 # YÃ¼zde olarak gÃ¶sterelim
        
        self.current_allocation = result.profile.allocation
        self.current_max_pos = result.profile.max_positions
        self.current_max_sector = result.profile.max_sector

    def process_signal(self, signal: Signal):
        pair_id = f"{signal.symbol}-{signal.pair_symbol}"
        existing_position = self.positions.get(pair_id)
        
        if not existing_position:
            if signal.direction in [SignalDirection.LONG, SignalDirection.SHORT]:
                
                # 1. Genel Limit
                if len(self.positions) >= self.current_max_pos:
                    return

                # 2. SektÃ¶r Limiti
                if not self._check_sector_limit(signal.symbol, signal.pair_symbol):
                    sec = self._detect_sector(signal.symbol)
                    logger.info(f"ğŸš« IGNORED {pair_id}: Sector limit reached for '{sec}'")
                    return

                # 3. Allocation (Smart)
                allocation = self.balance * self.current_allocation
                total_buying_power = allocation * TARGET_LEVERAGE
                
                target_notional1 = total_buying_power / (1 + abs(signal.hedge_ratio))
                
                price1 = signal.price if signal.price > 0 else 10.0
                mult1 = self._get_multiplier(signal.symbol)
                qty1 = max(1, round(target_notional1 / (price1 * mult1)))
                
                actual_notional1 = qty1 * price1 * mult1
                target_notional2 = actual_notional1 * abs(signal.hedge_ratio)
                
                price2 = signal.metadata.get("leg2_price", 10.0)
                mult2 = self._get_multiplier(signal.pair_symbol)
                qty2 = max(1, round(target_notional2 / (price2 * mult2)))
                
                new_pos = Position(
                    signal=signal,
                    entry_price_leg1=price1,
                    entry_price_leg2=price2,
                    qty1=qty1,
                    qty2=qty2,
                    leverage=TARGET_LEVERAGE
                )
                self.positions[pair_id] = new_pos
        
        elif existing_position and signal.direction == SignalDirection.EXIT:
            existing_position.close(
                exit_price1=signal.price,
                exit_price2=signal.metadata.get("leg2_price", 0)
            )
            self.balance += existing_position.pnl
            del self.positions[pair_id]

    def _detect_sector(self, symbol: str) -> str:
        core = symbol.replace("F_", "").split("0")[0]
        return SECTOR_MAP.get(core, "DIGER")

    def _check_sector_limit(self, sym1: str, sym2: str) -> bool:
        sec1 = self._detect_sector(sym1)
        sec2 = self._detect_sector(sym2)
        
        if sec1 != sec2 or sec1 == "DIGER":
            return True 
            
        target_sector = sec1
        count = 0
        for pos in self.positions.values():
            if pos.is_intra_sector and pos.pair_sector == target_sector:
                count += 1
                
        if count >= self.current_max_sector:
            return False
        return True

    def _get_multiplier(self, symbol: str) -> int:
        for key, val in VIOP_MULTIPLIERS.items():
            if key in symbol: return val
        return VIOP_MULTIPLIERS["DEFAULT"]

    def _report_portfolio(self):
        if self.positions:
            used = sum(p.margin_used for p in self.positions.values())
            logger.info(f"ğŸ’° Bal: {self.balance:,.0f}â‚º | Used: {used:,.0f}â‚º | Pos: {len(self.positions)}/{self.current_max_pos}")

_trading_engine = None
def get_trading_engine():
    global _trading_engine
    if _trading_engine is None:
        _trading_engine = TradingEngine()
    return _trading_engine

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')
    trader = get_trading_engine()
    trader.run_cycle()