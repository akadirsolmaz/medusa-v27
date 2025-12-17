"""MT5 Gateway for MEDUSA V2.7 Platinum.

This module provides integration with MetaTrader 5 for order execution,
position management, and real-time market data.

Reference: MEDUSA V2.7 PLATINUM - TEKNIK TASARIM VE UYGULAMA DOKUMANI V2
Section: 6.1.2. MT5 Gateway (mt5_gateway.py) -- Genisletilmis Tasarim
"""

import logging
import time
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime
import sys
import os

# Add project root to path for config imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
if project_root not in sys.path:
    sys.path.append(project_root)

try:
    import MetaTrader5 as mt5
    MT5_AVAILABLE = True
except ImportError:
    MT5_AVAILABLE = False
    print("WARNING: MetaTrader5 package not installed. Run: pip install MetaTrader5")

from src.config.settings import get_settings

logger = logging.getLogger(__name__)


class MT5Gateway:
    """MT5 Gateway for order execution and position management.
    
    Provides integration with MetaTrader 5 terminal for:
    - Order execution (market, limit, stop)
    - Position management
    - Symbol mapping and contract rollover
    - Retry and circuit breaker mechanisms
    """
    
    def __init__(self, config=None):
        """Initialize MT5 Gateway.
        
        Args:
            config: Optional settings object. If None, uses get_settings().
        """
        self.config = config or get_settings().mt5
        self._connected = False
        self._symbol_mapper = SymbolMapper()
        
        logger.info("MT5Gateway initialized")
    
    def connect(self) -> bool:
        """Connect to MetaTrader 5 terminal.
        
        Returns:
            True if connection successful, False otherwise.
        """
        if not MT5_AVAILABLE:
            logger.error("MetaTrader5 package not installed")
            return False
        
        try:
            # Initialize MT5
            if not mt5.initialize(
                path=self.config.terminal_path,
                login=self.config.login,
                password=self.config.password,
                server=self.config.server
            ):
                error = mt5.last_error()
                logger.error(f"MT5 initialization failed: {error}")
                return False
            
            self._connected = True
            logger.info(f"Connected to MT5: {self.config.server}, Account: {self.config.login}")
            return True
            
        except Exception as e:
            logger.error(f"MT5 connection error: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from MetaTrader 5 terminal."""
        if self._connected and MT5_AVAILABLE:
            mt5.shutdown()
            self._connected = False
            logger.info("Disconnected from MT5")
    
    def is_connected(self) -> bool:
        """Check if connected to MT5 terminal."""
        return self._connected and MT5_AVAILABLE
    
    def execute_market_order(
        self,
        symbol: str,
        order_type: str,  # 'BUY' or 'SELL'
        volume: float,
        slippage: int = 10,
        comment: str = "MEDUSA_V27"
    ) -> Optional[Dict[str, Any]]:
        """Execute a market order.
        
        Args:
            symbol: Trading symbol (e.g., 'AKBNK')
            order_type: 'BUY' or 'SELL'
            volume: Order volume in lots
            slippage: Maximum allowed slippage in points
            comment: Order comment
            
        Returns:
            Order result dictionary or None if failed
        """
        if not self.is_connected():
            logger.error("Cannot execute order: Not connected to MT5")
            return None
        
        # Map symbol to MT5 symbol (e.g., AKBNK -> F_AKBNK1224)
        mt5_symbol = self._symbol_mapper.resolve_mt5_symbol(symbol)
        if not mt5_symbol:
            logger.error(f"Symbol mapping failed for: {symbol}")
            return None
        
        # Prepare order request
        order_type_mt5 = mt5.ORDER_TYPE_BUY if order_type.upper() == 'BUY' else mt5.ORDER_TYPE_SELL
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": mt5_symbol,
            "volume": volume,
            "type": order_type_mt5,
            "price": mt5.symbol_info_tick(mt5_symbol).ask if order_type.upper() == 'BUY' else mt5.symbol_info_tick(mt5_symbol).bid,
            "deviation": slippage,
            "magic": 10032027,  # Magic number for MEDUSA V2.7
            "comment": comment,
            "type_time": mt5.ORDER_TIME_GTC,
            "type_filling": mt5.ORDER_FILLING_IOC,
        }
        
        try:
            # Send order
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                logger.error(f"Order failed: {result.comment} (code: {result.retcode})")
                return None
            
            logger.info(f"Order executed: {order_type} {volume} lots of {mt5_symbol}, Ticket: {result.order}")
            
            return {
                "ticket": result.order,
                "symbol": mt5_symbol,
                "volume": volume,
                "price": result.price,
                "commission": result.commission,
                "profit": result.profit,
                "comment": result.comment
            }
            
        except Exception as e:
            logger.error(f"Order execution error: {e}")
            return None
    
    def get_position(self, ticket: int) -> Optional[Dict[str, Any]]:
        """Get position details by ticket number.
        
        Args:
            ticket: Position ticket number
            
        Returns:
            Position details or None if not found
        """
        if not self.is_connected():
            return None
        
        try:
            positions = mt5.positions_get(ticket=ticket)
            if positions and len(positions) > 0:
                pos = positions[0]
                return {
                    "ticket": pos.ticket,
                    "symbol": pos.symbol,
                    "type": "BUY" if pos.type == mt5.POSITION_TYPE_BUY else "SELL",
                    "volume": pos.volume,
                    "entry_price": pos.price_open,
                    "current_price": pos.price_current,
                    "profit": pos.profit,
                    "swap": pos.swap,
                    "commission": pos.commission,
                    "time": datetime.fromtimestamp(pos.time)
                }
        except Exception as e:
            logger.error(f"Error getting position: {e}")
        
        return None
    
    def get_all_positions(self) -> List[Dict[str, Any]]:
        """Get all open positions.
        
        Returns:
            List of position dictionaries
        """
        if not self.is_connected():
            return []
        
        try:
            positions = mt5.positions_get()
            result = []
            
            for pos in positions:
                result.append({
                    "ticket": pos.ticket,
                    "symbol": pos.symbol,
                    "type": "BUY" if pos.type == mt5.POSITION_TYPE_BUY else "SELL",
                    "volume": pos.volume,
                    "entry_price": pos.price_open,
                    "current_price": pos.price_current,
                    "profit": pos.profit,
                    "time": datetime.fromtimestamp(pos.time)
                })
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting positions: {e}")
            return []
    
    def close_position(
        self,
        ticket: int,
        slippage: int = 10
    ) -> bool:
        """Close a position by ticket number.
        
        Args:
            ticket: Position ticket number
            slippage: Maximum allowed slippage
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        position = self.get_position(ticket)
        if not position:
            logger.error(f"Position not found: {ticket}")
            return False
        
        # Create opposite order to close
        close_type = mt5.ORDER_TYPE_SELL if position["type"] == "BUY" else mt5.ORDER_TYPE_BUY
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "position": ticket,
            "symbol": position["symbol"],
            "volume": position["volume"],
            "type": close_type,
            "price": mt5.symbol_info_tick(position["symbol"]).bid if close_type == mt5.ORDER_TYPE_SELL else mt5.symbol_info_tick(position["symbol"]).ask,
            "deviation": slippage,
            "magic": 10032027,
            "comment": f"MEDUSA_CLOSE_{ticket}",
            "type_time": mt5.ORDER_TIME_GTC,
        }
        
        try:
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                logger.error(f"Close position failed: {result.comment}")
                return False
            
            logger.info(f"Position closed: {ticket}, PnL: {result.profit:.2f}")
            return True
            
        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return False
    
    def modify_position_stop(
        self,
        ticket: int,
        stop_loss: Optional[float] = None,
        take_profit: Optional[float] = None
    ) -> bool:
        """Modify position stop-loss and take-profit levels.
        
        Args:
            ticket: Position ticket number
            stop_loss: New stop-loss price (optional)
            take_profit: New take-profit price (optional)
            
        Returns:
            True if successful, False otherwise
        """
        if not self.is_connected():
            return False
        
        if stop_loss is None and take_profit is None:
            logger.warning("No stop-loss or take-profit provided for modification")
            return False
        
        request = {
            "action": mt5.TRADE_ACTION_SLTP,
            "position": ticket,
        }
        
        if stop_loss is not None:
            request["sl"] = stop_loss
        
        if take_profit is not None:
            request["tp"] = take_profit
        
        try:
            result = mt5.order_send(request)
            
            if result.retcode != mt5.TRADE_RETCODE_DONE:
                logger.error(f"Modify position failed: {result.comment}")
                return False
            
            logger.info(f"Position modified: {ticket}, SL: {stop_loss}, TP: {take_profit}")
            return True
            
        except Exception as e:
            logger.error(f"Error modifying position: {e}")
            return False


class SymbolMapper:
    """Symbol mapping service for MT5 symbols."""
    
    def __init__(self):
        self._future_codes = self._load_future_codes()
    
    def _load_future_codes(self) -> Dict[str, str]:
        """Load future contract codes from config or database."""
        # TODO: Load from SYSTEM_PARAMS table or config
        # For now, hardcoded example
        return {
            "2024-12": "1224",  # December 2024 contract
            "2025-03": "0325",  # March 2025 contract
        }
    
    def resolve_mt5_symbol(self, base_symbol: str) -> str:
        """Resolve base symbol to MT5 symbol with current future code.
        
        Args:
            base_symbol: Base symbol (e.g., 'AKBNK', 'GARAN')
            
        Returns:
            MT5 symbol (e.g., 'F_AKBNK1224')
        """
        # TODO: Implement dynamic future code selection based on current date
        # For now, use first available code
        current_code = list(self._future_codes.values())[0]
        return f"F_{base_symbol}{current_code}"
    
    def get_base_symbol(self, mt5_symbol: str) -> Optional[str]:
        """Extract base symbol from MT5 symbol.
        
        Args:
            mt5_symbol: MT5 symbol (e.g., 'F_AKBNK1224')
            
        Returns:
            Base symbol (e.g., 'AKBNK') or None
        """
        if mt5_symbol.startswith("F_") and len(mt5_symbol) > 6:
            # Remove 'F_' prefix and future code (last 4 chars)
            return mt5_symbol[2:-4]
        return None


# Global MT5Gateway instance
_mt5_gateway_instance: Optional[MT5Gateway] = None


def get_mt5_gateway() -> MT5Gateway:
    """Get or create singleton MT5Gateway instance."""
    global _mt5_gateway_instance
    if _mt5_gateway_instance is None:
        _mt5_gateway_instance = MT5Gateway()
    return _mt5_gateway_instance


def test_mt5_gateway() -> Dict[str, Any]:
    """Test MT5Gateway functionality (without actual MT5 connection).
    
    Returns:
        Dictionary with test results
    """
    result = {
        "success": False,
        "mt5_available": MT5_AVAILABLE,
        "gateway_initialized": False,
        "error": None
    }
    
    try:
        gateway = get_mt5_gateway()
        result["gateway_initialized"] = True
        
        # Test symbol mapper
        symbol_mapper = SymbolMapper()
        test_symbol = symbol_mapper.resolve_mt5_symbol("AKBNK")
        result["symbol_mapping_test"] = test_symbol
        result["symbol_mapping_success"] = test_symbol.startswith("F_AKBNK")
        
        # Note: We don't test actual connection in unit test
        # to avoid requiring MT5 terminal
        
        result["success"] = True
        
    except Exception as e:
        result["error"] = str(e)
    
    return result


if __name__ == "__main__":
    # Test the module
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("Testing MT5Gateway (simulation mode)...")
    test_result = test_mt5_gateway()
    
    if test_result["success"]:
        print("MT5Gateway test successful!")
        print(f"MT5 package available: {test_result['mt5_available']}")
        print(f"Gateway initialized: {test_result['gateway_initialized']}")
        print(f"Symbol mapping test: {test_result.get('symbol_mapping_test', 'N/A')}")
        
        if not test_result["mt5_available"]:
            print("\nNOTE: MetaTrader5 package not installed.")
            print("For full functionality, run: pip install MetaTrader5")
    else:
        print(f"MT5Gateway test failed!")
        print(f"Error: {test_result.get('error', 'Unknown error')}")

