# =============================================================================
# MEDUSA V2.7 - ORDER EXECUTOR
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/execution/order_executor.py
# Doküman Referans: 6.1.2 (Gelişmiş Emir Yönetimi)
# Versiyon: 1.0.0
# =============================================================================

import asyncio
from typing import Dict, Optional, Tuple
from datetime import datetime
from enum import Enum
import MetaTrader5 as mt5

from ....config.settings import settings
from ....core.entities.signal import Signal, SignalType
from ....core.entities.position import Position


class OrderType(str, Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP = "stop"


class OrderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    FILLED = "filled"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class OrderRequest:
    """Emir isteği"""
    
    def __init__(
        self,
        symbol: str,
        order_type: OrderType,
        volume: float,
        side: str,  # "BUY" or "SELL"
        price: Optional[float] = None,
        sl_price: Optional[float] = None,
        tp_price: Optional[float] = None,
        comment: str = ""
    ):
        self.symbol = symbol
        self.order_type = order_type
        self.volume = volume
        self.side = side
        self.price = price
        self.sl_price = sl_price
        self.tp_price = tp_price
        self.comment = comment
        self.timestamp = datetime.now()
        self.status = OrderStatus.PENDING
        self.order_id: Optional[int] = None
        self.error_message: Optional[str] = None


class OrderExecutor:
    """Emir yürütme ve durum takip servisi"""
    
    def __init__(self):
        self.active_orders: Dict[int, OrderRequest] = {}
        self.order_history: Dict[int, Dict] = {}
        
    async def execute_order(self, order_request: OrderRequest) -> Tuple[bool, str, Optional[int]]:
        """
        Emri yürüt
        
        Returns:
            Tuple[bool, str, Optional[int]]: (success, message, order_id)
        """
        try:
            # MT5'e bağlan
            if not mt5.initialize():
                return False, "MT5 not connected", None
            
            # Sembolü seç
            symbol_info = mt5.symbol_select(order_request.symbol, True)
            if not symbol_info:
                return False, f"Symbol {order_request.symbol} not found", None
            
            # Emir hazırla
            order_dict = self._prepare_order_dict(order_request)
            
            # Emri gönder
            result = mt5.order_send(order_dict)
            
            if result is None:
                return False, "Order send returned None", None
            
            # Sonucu işle
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                error_msg = self._get_error_message(result.retcode)
                order_request.status = OrderStatus.REJECTED
                order_request.error_message = error_msg
                return False, f"Order rejected: {error_msg}", None
            
            # Başarılı
            order_request.status = OrderStatus.FILLED
            order_request.order_id = result.order
            self.active_orders[result.order] = order_request
            
            # Log
            self._log_order_execution(order_request, result)
            
            return True, "Order executed successfully", result.order
            
        except Exception as e:
            error_msg = f"Order execution error: {str(e)}"
            order_request.status = OrderStatus.REJECTED
            order_request.error_message = error_msg
            return False, error_msg, None
            
        finally:
            mt5.shutdown()
    
    async def execute_signal(self, signal: Signal, volume: float) -> Tuple[bool, str, Optional[int]]:
        """Sinyali emre dönüştür ve yürüt"""
        
        # Sinyal tipini MT5 side'a çevir
        if signal.type == SignalType.LONG:
            side = "BUY"
        elif signal.type == SignalType.SHORT:
            side = "SELL"
        elif signal.type == SignalType.EXIT:
            # Exit için mevcut pozisyonu kapat
            return await self.close_position(signal.symbol, volume)
        else:
            return False, f"Unknown signal type: {signal.type}", None
        
        # Emir isteği oluştur
        order_request = OrderRequest(
            symbol=signal.symbol,
            order_type=OrderType.MARKET,
            volume=volume,
            side=side,
            comment=f"MEDUSA Signal: {signal.type.value} | Score: {signal.score:.2f}"
        )
        
        # Yürüt
        return await self.execute_order(order_request)
    
    async def close_position(self, symbol: str, volume: float) -> Tuple[bool, str, Optional[int]]:
        """Pozisyonu kapat"""
        try:
            if not mt5.initialize():
                return False, "MT5 not connected", None
            
            # Pozisyonu bul
            positions = mt5.positions_get(symbol=symbol)
            if not positions:
                return False, f"No open position for {symbol}", None
            
            position = positions[0]
            
            # Ters işlem
            close_type = mt5.ORDER_TYPE_BUY if position.type == mt5.ORDER_TYPE_SELL else mt5.ORDER_TYPE_SELL
            
            close_request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": min(volume, position.volume),
                "type": close_type,
                "position": position.ticket,
                "price": mt5.symbol_info_tick(symbol).ask if close_type == mt5.ORDER_TYPE_BUY else mt5.symbol_info_tick(symbol).bid,
                "deviation": 10,
                "magic": 234000,
                "comment": "MEDUSA Close Position",
                "type_time": mt5.ORDER_TIME_GTC,
                "type_filling": mt5.ORDER_FILLING_IOC,
            }
            
            result = mt5.order_send(close_request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                error_msg = self._get_error_message(result.retcode)
                return False, f"Close position failed: {error_msg}", None
            
            return True, "Position closed successfully", result.order
            
        except Exception as e:
            return False, f"Close position error: {str(e)}", None
            
        finally:
            mt5.shutdown()
    
    def _prepare_order_dict(self, order: OrderRequest) -> Dict:
        """MT5 order dictionary hazırla"""
        
        # Order type mapping
        if order.side == "BUY":
            order_type = mt5.ORDER_TYPE_BUY
        else:  # SELL
            order_type = mt5.ORDER_TYPE_SELL
        
        order_dict = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": order.symbol,
            "volume": order.volume,
            "type": order_type,
            "price": mt5.symbol_info_tick(order.symbol).ask if order.side == "BUY" else mt5.symbol_info_tick(order.symbol).bid,
            "deviation": 10,
            "magic": 234000,
            "comment": order.comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        # Stop loss ve take profit
        if order.sl_price:
            order_dict["sl"] = order.sl_price
        if order.tp_price:
            order_dict["tp"] = order.tp_price
        
        return order_dict
    
    def _get_error_message(self, retcode: int) -> str:
        """MT5 error code'dan mesaj al"""
        error_messages = {
            10004: "Requote",
            10006: "Request rejected",
            10007: "Request canceled by trader",
            10008: "Order placed",
            10009: "Request completed",
            10010: "Only part of the request was completed",
            10011: "Request processing error",
            10012: "Request canceled by timeout",
            10013: "Invalid request",
            10014: "Invalid volume",
            10015: "Invalid price",
            10016: "Invalid stops",
            10017: "Trade is disabled",
            10018: "Market is closed",
            10019: "Insufficient funds",
            10020: "Prices changed",
            10021: "Price quotes not found",
            10022: "Invalid ticket",
            10023: "Trade timeout",
        }
        return error_messages.get(retcode, f"Unknown error code: {retcode}")
    
    def _log_order_execution(self, order: OrderRequest, result) -> None:
        """Emir yürütme logu"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "order_id": result.order,
            "symbol": order.symbol,
            "side": order.side,
            "volume": order.volume,
            "price": result.price,
            "profit": result.profit if hasattr(result, 'profit') else 0,
            "comment": order.comment,
            "retcode": result.retcode,
            "status": order.status.value
        }
        
        self.order_history[result.order] = log_entry
        print(f"📝 Order executed: {log_entry}")


# Singleton
_order_executor = None

async def get_order_executor() -> OrderExecutor:
    global _order_executor
    if _order_executor is None:
        _order_executor = OrderExecutor()
    return _order_executor
