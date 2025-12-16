# =============================================================================
# MEDUSA V2.7 HYBRID TRADING SYSTEM
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/execution/mt5_gateway.py
# Mimari AdÄ±m: 4 (Infrastructure / Execution)
# Versiyon: 1.0.0
# AÃ§Ä±klama: Sistemin "Elleri"dir. Strateji katmanÄ±ndan gelen emirleri
#           MetaTrader 5 terminaline iletir. Veri okumaz (bunu AdÄ±m 3 yapar),
#           sadece iÅŸlem (Execution) yapar.
# =============================================================================

import MetaTrader5 as mt5
import logging
from typing import Optional, Dict, Union
from datetime import datetime

# Config ve Entity BaÄŸlantÄ±larÄ±
from medusa.config.settings import settings
from medusa.core.entities.position import PositionSide

logger = logging.getLogger("MT5Gateway")

class MT5Gateway:
    """
    MT5 Emir Ä°letim KapÄ±sÄ±.
    Singleton yapÄ±sÄ±ndadÄ±r.
    """
    _initialized: bool = False

    def __init__(self):
        self._connect()

    def _connect(self) -> bool:
        """MT5 Terminaline baÄŸlanÄ±r."""
        if self._initialized:
            return True

        try:
            # Login bilgileri varsa kullan, yoksa mevcut aÃ§Ä±k terminale baÄŸlan
            if settings.MT5_LOGIN and settings.MT5_PASSWORD:
                authorized = mt5.initialize(
                    login=settings.MT5_LOGIN,
                    password=settings.MT5_PASSWORD,
                    server=settings.MT5_SERVER
                )
            else:
                authorized = mt5.initialize()

            if not authorized:
                err = mt5.last_error()
                logger.critical(f"âŒ MT5 BaÄŸlantÄ± HatasÄ±: {err}")
                return False

            self._initialized = True
            
            # Hesap bilgisini logla
            account_info = mt5.account_info()
            if account_info:
                logger.info(f"âœ… MT5 BaÄŸlandÄ±: {account_info.login} ({account_info.server})")
                logger.info(f"   Bakiye: {account_info.balance} {account_info.currency}")
            
            return True

        except Exception as e:
            logger.critical(f"âŒ MT5 Exception: {e}")
            return False

    def check_connection(self) -> bool:
        """BaÄŸlantÄ± durumunu kontrol eder ve gerekirse yeniden baÄŸlanÄ±r."""
        if not mt5.terminal_info():
            logger.warning("âš ï¸ MT5 baÄŸlantÄ±sÄ± koptu, yeniden baÄŸlanÄ±lÄ±yor...")
            self._initialized = False
            return self._connect()
        return True

    def execute_market_order(self, 
                             symbol: str, 
                             volume: float, 
                             side: PositionSide, 
                             magic: int = 0, 
                             comment: str = "") -> Optional[int]:
        """
        Piyasa Emri (Market Order) gÃ¶nderir.
        
        Args:
            symbol: Sembol (Ã–rn: F_AKBNK1224 - Dikkat: MT5 tam sembol ister!)
            volume: Lot miktarÄ±
            side: LONG veya SHORT
            magic: Magic Number (Strateji ID)
            
        Returns:
            int: BaÅŸarÄ±lÄ± ise Ticket (Emir) NumarasÄ±, deÄŸilse None
        """
        if not self.check_connection():
            return None

        # Ä°ÅŸlem YÃ¶nÃ¼nÃ¼ Belirle
        action_type = mt5.ORDER_TYPE_BUY if side == PositionSide.LONG else mt5.ORDER_TYPE_SELL
        
        # AnlÄ±k FiyatÄ± Al (Sadece emir gÃ¶ndermek iÃ§in anlÄ±k fiyata ihtiyaÃ§ var)
        tick = mt5.symbol_info_tick(symbol)
        if not tick:
            logger.error(f"âŒ Fiyat alÄ±namadÄ±: {symbol}")
            return None
            
        price = tick.ask if side == PositionSide.LONG else tick.bid

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": float(volume),
            "type": action_type,
            "price": price,
            "deviation": 10,  # Slippage toleransÄ± (points)
            "magic": magic,
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        # Emri GÃ¶nder
        result = mt5.order_send(request)
        
        return self._process_order_result(result, symbol, side)

    def close_position(self, ticket: int, symbol: str) -> bool:
        """
        AÃ§Ä±k bir pozisyonu Ticket numarasÄ± ile kapatÄ±r.
        """
        if not self.check_connection():
            return False

        # Pozisyonu bul
        positions = mt5.positions_get(ticket=ticket)
        if not positions:
            logger.warning(f"âš ï¸ KapatÄ±lacak pozisyon bulunamadÄ±: {ticket}")
            return False
            
        position = positions[0]
        
        # Kapatma YÃ¶nÃ¼ (AlÄ±ÅŸsa Sat, SatÄ±ÅŸsa Al)
        close_type = mt5.ORDER_TYPE_SELL if position.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        
        tick = mt5.symbol_info_tick(symbol)
        if not tick: return False
        
        price = tick.bid if close_type == mt5.ORDER_TYPE_SELL else tick.ask

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": position.volume,
            "type": close_type,
            "position": ticket, # Hangi pozisyonu kapatÄ±yoruz?
            "price": price,
            "deviation": 10,
            "magic": position.magic,
            "comment": "Medusa Close",
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }

        result = mt5.order_send(request)
        if result.retcode != mt5.TRADE_RETCODE_DONE:
            logger.error(f"âŒ KapanÄ±ÅŸ HatasÄ± ({ticket}): {result.comment}")
            return False
            
        logger.info(f"ğŸ”’ Pozisyon KapatÄ±ldÄ±: {ticket} | {symbol}")
        return True

    def _process_order_result(self, result, symbol, side) -> Optional[int]:
        """MT5 CevabÄ±nÄ± iÅŸler ve loglar."""
        if result is None:
            logger.error("âŒ Emir cevabÄ± NULL dÃ¶ndÃ¼.")
            return None
            
        if result.retcode == mt5.TRADE_RETCODE_DONE:
            logger.info(f"ğŸš€ Ä°ÅLEM BAÅARILI: {symbol} | {side.value} | Vol: {result.volume} | Ticket: {result.order}")
            return result.order
        else:
            logger.error(f"âŒ Ä°ÅLEM REDDEDÄ°LDÄ°: {symbol} | Hata Kodu: {result.retcode} ({result.comment})")
            return None

    def shutdown(self):
        """BaÄŸlantÄ±yÄ± gÃ¼venli kapatÄ±r."""
        mt5.shutdown()
        self._initialized = False
        logger.info("MT5 Gateway kapatÄ±ldÄ±.")

# Singleton Instance
mt5_gateway = MT5Gateway()