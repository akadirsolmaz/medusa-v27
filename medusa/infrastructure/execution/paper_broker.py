# =============================================================================
# MEDUSA V2.7 - PAPER BROKER
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/execution/paper_broker.py
# Doküman Referans: 6.1.2 (Kağıt Ticaret/Simülasyon Modülü)
# Versiyon: 1.0.0
# =============================================================================

import asyncio
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
import random

from ....config.settings import settings
from ....core.entities.signal import Signal, SignalType
from ....core.entities.position import Position
from ....core.entities.portfolio import Portfolio


@dataclass
class PaperTrade:
    symbol: str
    side: str  # "BUY" or "SELL"
    volume: float
    entry_price: float
    entry_time: datetime
    exit_price: Optional[float] = None
    exit_time: Optional[datetime] = None
    pnl: float = 0.0
    status: str = "open"  # "open", "closed"


class PaperBroker:
    """Kağıt ticaret (simülasyon) modülü"""
    
    def __init__(self, initial_capital: float = 100000):
        self.initial_capital = initial_capital
        self.current_capital = initial_capital
        self.portfolio = Portfolio()
        self.open_trades: Dict[str, PaperTrade] = {}  # symbol -> trade
        self.trade_history: List[PaperTrade] = []
        
        # Market data simulation
        self.price_feed: Dict[str, float] = {}
        self.initialize_price_feed()
    
    def initialize_price_feed(self):
        """Başlangıç fiyat feed'ini oluştur"""
        symbols = ["AKBNK", "GARAN", "THYAO", "ASELS", "TKBNK", "TAVHL"]
        for symbol in symbols:
            self.price_feed[symbol] = random.uniform(10, 100)  # Rastgele başlangıç fiyatı
    
    async def execute_signal(self, signal: Signal, volume: float) -> Tuple[bool, str]:
        """Sinyali kağıt ticarette yürüt"""
        
        # Güncel fiyatı al
        current_price = await self.get_current_price(signal.symbol)
        if current_price is None:
            return False, f"No price data for {signal.symbol}"
        
        # Sinyal tipine göre işlem
        if signal.type == SignalType.LONG:
            return await self.enter_long(signal.symbol, volume, current_price, signal)
        elif signal.type == SignalType.SHORT:
            return await self.enter_short(signal.symbol, volume, current_price, signal)
        elif signal.type == SignalType.EXIT:
            return await self.exit_position(signal.symbol, current_price)
        else:
            return False, f"Unknown signal type: {signal.type}"
    
    async def enter_long(self, symbol: str, volume: float, price: float, signal: Signal = None) -> Tuple[bool, str]:
        """Long pozisyon aç"""
        
        # Sermaye kontrolü
        trade_value = volume * price
        if trade_value > self.current_capital * 0.3:  # Max %30 sermaye kullanımı
            return False, f"Insufficient capital: {trade_value} > {self.current_capital * 0.3}"
        
        # Açık pozisyon kontrolü
        if symbol in self.open_trades:
            return False, f"Already have open position for {symbol}"
        
        # Trade oluştur
        trade = PaperTrade(
            symbol=symbol,
            side="BUY",
            volume=volume,
            entry_price=price,
            entry_time=datetime.now()
        )
        
        self.open_trades[symbol] = trade
        self.current_capital -= trade_value  # Sermayeden düş
        
        # Position entity oluştur
        position = Position(
            symbol=symbol,
            side="LONG",
            entry_price=price,
            position_size=volume,
            entry_time=datetime.now(),
            metadata={"paper_trade": True, "signal_score": signal.score if signal else None}
        )
        
        self.portfolio.positions.append(position)
        
        print(f"📝 PAPER LONG: {symbol} {volume} @ {price:.2f}")
        return True, f"Long position opened: {symbol} {volume} @ {price:.2f}"
    
    async def enter_short(self, symbol: str, volume: float, price: float, signal: Signal = None) -> Tuple[bool, str]:
        """Short pozisyon aç"""
        
        # Kağıt ticarette short için sermaye kullanımı farklı
        margin_required = volume * price * 0.1  # %10 margin (basitleştirilmiş)
        if margin_required > self.current_capital * 0.3:
            return False, f"Insufficient margin: {margin_required} > {self.current_capital * 0.3}"
        
        if symbol in self.open_trades:
            return False, f"Already have open position for {symbol}"
        
        trade = PaperTrade(
            symbol=symbol,
            side="SELL",
            volume=volume,
            entry_price=price,
            entry_time=datetime.now()
        )
        
        self.open_trades[symbol] = trade
        
        # Position entity
        position = Position(
            symbol=symbol,
            side="SHORT",
            entry_price=price,
            position_size=volume,
            entry_time=datetime.now(),
            metadata={"paper_trade": True, "signal_score": signal.score if signal else None}
        )
        
        self.portfolio.positions.append(position)
        
        print(f"📝 PAPER SHORT: {symbol} {volume} @ {price:.2f}")
        return True, f"Short position opened: {symbol} {volume} @ {price:.2f}"
    
    async def exit_position(self, symbol: str, exit_price: float) -> Tuple[bool, str]:
        """Pozisyonu kapat"""
        
        if symbol not in self.open_trades:
            return False, f"No open position for {symbol}"
        
        trade = self.open_trades[symbol]
        trade.exit_price = exit_price
        trade.exit_time = datetime.now()
        
        # PnL hesapla
        if trade.side == "BUY":
            trade.pnl = (exit_price - trade.entry_price) * trade.volume
        else:  # SELL
            trade.pnl = (trade.entry_price - exit_price) * trade.volume
        
        trade.status = "closed"
        
        # Portföyü güncelle
        self.current_capital += trade.pnl  # PnL'yi sermayeye ekle
        
        # Position'ı portföyden çıkar
        self.portfolio.positions = [p for p in self.portfolio.positions if p.symbol != symbol]
        
        # Geçmişe ekle
        self.trade_history.append(trade)
        del self.open_trades[symbol]
        
        print(f"📝 PAPER EXIT: {symbol} @ {exit_price:.2f} | PnL: {trade.pnl:+.2f}")
        return True, f"Position closed: {symbol} @ {exit_price:.2f} | PnL: {trade.pnl:+.2f}"
    
    async def get_current_price(self, symbol: str) -> Optional[float]:
        """Güncel fiyatı getir (simüle edilmiş)"""
        
        if symbol not in self.price_feed:
            # Rastgele fiyat oluştur
            self.price_feed[symbol] = random.uniform(10, 100)
        
        # Fiyatı rastgele biraz değiştir (simülasyon)
        current_price = self.price_feed[symbol]
        change_percent = random.uniform(-0.02, 0.02)  # ±%2
        new_price = current_price * (1 + change_percent)
        
        self.price_feed[symbol] = new_price
        
        # Açık pozisyonların PnL'sini güncelle
        await self.update_open_positions_pnl()
        
        return new_price
    
    async def update_open_positions_pnl(self):
        """Açık pozisyonların PnL'sini güncelle"""
        for symbol, trade in self.open_trades.items():
            if trade.status == "open" and symbol in self.price_feed:
                current_price = self.price_feed[symbol]
                
                if trade.side == "BUY":
                    unrealized_pnl = (current_price - trade.entry_price) * trade.volume
                else:  # SELL
                    unrealized_pnl = (trade.entry_price - current_price) * trade.volume
                
                trade.pnl = unrealized_pnl
    
    def get_portfolio_summary(self) -> Dict:
        """Portföy özetini getir"""
        total_unrealized_pnl = sum(trade.pnl for trade in self.open_trades.values())
        
        return {
            "initial_capital": self.initial_capital,
            "current_capital": self.current_capital,
            "total_pnl": self.current_capital - self.initial_capital,
            "unrealized_pnl": total_unrealized_pnl,
            "open_positions": len(self.open_trades),
            "total_trades": len(self.trade_history),
            "winning_trades": len([t for t in self.trade_history if t.pnl > 0]),
            "losing_trades": len([t for t in self.trade_history if t.pnl < 0])
        }
    
    def reset(self):
        """Simülasyonu sıfırla"""
        self.current_capital = self.initial_capital
        self.open_trades.clear()
        self.trade_history.clear()
        self.portfolio.positions.clear()
        self.initialize_price_feed()
        print("🔄 Paper trading reset")


# Singleton
_paper_broker = None

def get_paper_broker(initial_capital: float = 100000) -> PaperBroker:
    global _paper_broker
    if _paper_broker is None:
        _paper_broker = PaperBroker(initial_capital)
    return _paper_broker
