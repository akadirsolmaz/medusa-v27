# =============================================================================
# MEDUSA V2.7 - MT5 PROVIDER
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/market_data/mt5_provider.py
# Doküman Referans: 3.3.5 (MT5 Gerçek Zamanlı Veri Akışı)
# Versiyon: 1.0.0
# =============================================================================

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import MetaTrader5 as mt5

from ....config.settings import settings


class MT5DataProvider:
    """MetaTrader 5 gerçek zamanlı veri sağlayıcısı"""
    
    def __init__(self):
        self.connected = False
        self.symbols_info: Dict[str, Any] = {}
        self.last_prices: Dict[str, float] = {}
        
    async def connect(self) -> bool:
        """MT5'e bağlan"""
        try:
            if not mt5.initialize(
                login=settings.MT5_LOGIN,
                password=settings.MT5_PASSWORD.get_secret_value(),
                server=settings.MT5_SERVER,
                timeout=settings.MT5_TIMEOUT
            ):
                print(f"❌ MT5 initialize failed: {mt5.last_error()}")
                return False
            
            self.connected = True
            print("✅ MT5 connected successfully")
            
            # Sembol bilgilerini al
            await self._load_symbols_info()
            
            return True
            
        except Exception as e:
            print(f"❌ MT5 connection error: {e}")
            return False
    
    async def disconnect(self):
        """Bağlantıyı kes"""
        if self.connected:
            mt5.shutdown()
            self.connected = False
            print("🔌 MT5 disconnected")
    
    async def get_realtime_price(self, symbol: str) -> Optional[float]:
        """Gerçek zamanlı fiyat getir"""
        if not self.connected:
            if not await self.connect():
                return None
        
        try:
            # MT5 sembol formatına çevir
            mt5_symbol = self._to_mt5_symbol(symbol)
            
            # Tick verisi al
            tick = mt5.symbol_info_tick(mt5_symbol)
            if tick is None:
                print(f"⚠️ No tick data for {symbol} (MT5: {mt5_symbol})")
                return None
            
            current_price = (tick.bid + tick.ask) / 2  # Orta fiyat
            self.last_prices[symbol] = current_price
            
            return current_price
            
        except Exception as e:
            print(f"❌ Error getting price for {symbol}: {e}")
            return None
    
    async def get_ohlc_data(self, symbol: str, timeframe: str, count: int = 100) -> List[Dict]:
        """OHLC verisi getir"""
        if not self.connected:
            if not await self.connect():
                return []
        
        try:
            mt5_symbol = self._to_mt5_symbol(symbol)
            mt5_timeframe = self._to_mt5_timeframe(timeframe)
            
            rates = mt5.copy_rates_from_pos(mt5_symbol, mt5_timeframe, 0, count)
            if rates is None:
                return []
            
            ohlc_data = []
            for rate in rates:
                ohlc_data.append({
                    "time": datetime.fromtimestamp(rate["time"]),
                    "open": rate["open"],
                    "high": rate["high"],
                    "low": rate["low"],
                    "close": rate["close"],
                    "volume": rate["tick_volume"],
                    "spread": rate["spread"]
                })
            
            return ohlc_data
            
        except Exception as e:
            print(f"❌ Error getting OHLC for {symbol}: {e}")
            return []
    
    async def get_multiple_prices(self, symbols: List[str]) -> Dict[str, float]:
        """Birden fazla sembolün fiyatını getir"""
        prices = {}
        
        tasks = [self.get_realtime_price(symbol) for symbol in symbols]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for symbol, result in zip(symbols, results):
            if isinstance(result, Exception):
                print(f"⚠️ Error for {symbol}: {result}")
                prices[symbol] = None
            else:
                prices[symbol] = result
        
        return prices
    
    def _to_mt5_symbol(self, symbol: str) -> str:
        """BIST sembolünü MT5 formatına çevir"""
        # Örnek: "AKBNK" -> "F_AKBNK1224" (vade kodu ile)
        # Basitleştirilmiş - gerçekte vade yönetimi olacak
        return f"F_{symbol}"
    
    def _to_mt5_timeframe(self, timeframe: str):
        """Zaman dilimini MT5 formatına çevir"""
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1
        }
        return timeframe_map.get(timeframe, mt5.TIMEFRAME_M1)
    
    async def _load_symbols_info(self):
        """Sembol bilgilerini yükle"""
        try:
            symbols = mt5.symbols_get()
            for symbol in symbols:
                self.symbols_info[symbol.name] = {
                    "name": symbol.name,
                    "description": symbol.description,
                    "digits": symbol.digits,
                    "point": symbol.point,
                    "trade_mode": symbol.trade_mode,
                    "margin_rate": symbol.margin_rate
                }
        except Exception as e:
            print(f"⚠️ Error loading symbols info: {e}")


# Singleton
_mt5_provider = None

async def get_mt5_provider() -> MT5DataProvider:
    global _mt5_provider
    if _mt5_provider is None:
        _mt5_provider = MT5DataProvider()
        await _mt5_provider.connect()
    return _mt5_provider
