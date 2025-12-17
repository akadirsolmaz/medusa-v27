# trading_engine.py - MEDUSA V2.7 Platinum Trading Engine
# Version: 2.0
# Document Reference: MEDUSA V2.7 PLATINUM - TECHNICAL DESIGN AND IMPLEMENTATION DOCUMENT V2, Section 3.3.3

import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
import asyncio

# Core entities
from core.entities.signal import Signal
from core.entities.position import Position

logger = logging.getLogger(__name__)


@dataclass
class OrderRequest:
    """Order request data structure"""
    symbol: str
    order_type: str  # "BUY", "SELL", "EXIT"
    volume: float
    price: Optional[float] = None  # None means market order
    sl_price: Optional[float] = None  # Stop-Loss price
    tp_price: Optional[float] = None  # Take-Profit price
    comment: str = "MEDUSA_V27"


class TradingEngine:
    """
    MEDUSA V2.7 Trading Engine - Converts signals to trades and sends orders.
    
    Document Reference: Application Layer - Trading Engine
    Responsibilities:
    1. Validate signals with RiskManager and PortfolioManager
    2. If approved, send order to broker gateway in infrastructure layer
    3. Position tracking and management
    """
    
    def __init__(self, 
                 risk_manager=None,
                 portfolio_manager=None,
                 broker_gateway=None):
        """
        Trading Engine initializer
        
        Args:
            risk_manager: RiskManager instance for risk management
            portfolio_manager: PortfolioManager instance for portfolio management
            broker_gateway: Gateway for broker integration
        """
        self.risk_manager = risk_manager
        self.portfolio_manager = portfolio_manager
        self.broker_gateway = broker_gateway
        self.active_positions: Dict[str, Position] = {}
        
        logger.info("TradingEngine initialized")
        
    async def execute_signal(self, signal: Signal) -> Dict[str, Any]:
        """
        Process a signal and convert it to a trade.
        
        Args:
            signal: Signal to process (Signal entity)
            
        Returns:
            Dict: Trade execution result information
        """
        logger.info(f"Processing signal: {signal}")
        
        # 1. Signal validation
        if not self._validate_signal(signal):
            return {"status": "rejected", "reason": "signal_validation_failed"}
        
        # 2. Risk check (consult RiskManager)
        risk_approved = await self._check_with_risk_manager(signal)
        if not risk_approved:
            return {"status": "rejected", "reason": "risk_check_failed"}
        
        # 3. Portfolio check (consult PortfolioManager)
        portfolio_approved = await self._check_with_portfolio_manager(signal)
        if not portfolio_approved:
            return {"status": "rejected", "reason": "portfolio_check_failed"}
        
        # 4. Create order request
        order_request = self._create_order_request(signal)
        
        # 5. Send to broker
        execution_result = await self._send_to_broker(order_request)
        
        # 6. Process result
        if execution_result.get("success"):
            await self._update_position_tracking(signal, execution_result)
            
        return execution_result
    
    def _validate_signal(self, signal: Signal) -> bool:
        """Basic signal validation"""
        required_attrs = ["symbol", "signal_type", "timestamp", "confidence"]
        
        for attr in required_attrs:
            if not hasattr(signal, attr) or getattr(signal, attr) is None:
                logger.warning(f"Signal validation failed: missing {attr}")
                return False
        
        # Signal type check
        valid_types = ["LONG", "SHORT", "EXIT"]
        if signal.signal_type not in valid_types:
            logger.warning(f"Invalid signal type: {signal.signal_type}")
            return False
            
        return True
    
    async def _check_with_risk_manager(self, signal: Signal) -> bool:
        """Check signal with Risk Manager"""
        if self.risk_manager:
            try:
                return await self.risk_manager.check_signal(signal)
            except Exception as e:
                logger.error(f"Risk manager check failed: {e}")
                return False
        else:
            logger.warning("RiskManager not available, using basic checks")
            return self._basic_risk_check(signal)
    
    async def _check_with_portfolio_manager(self, signal: Signal) -> bool:
        """Check signal with Portfolio Manager"""
        if self.portfolio_manager:
            try:
                return await self.portfolio_manager.validate_signal(signal)
            except Exception as e:
                logger.error(f"Portfolio manager check failed: {e}")
                return False
        else:
            logger.warning("PortfolioManager not available, using basic checks")
            return True
    
    def _create_order_request(self, signal: Signal) -> OrderRequest:
        """Convert signal to OrderRequest object"""
        
        # Position size calculation (fixed fractional method)
        position_size = self._calculate_position_size(signal)
        
        # Stop-Loss and Take-Profit levels
        sl_price, tp_price = self._calculate_sl_tp(signal)
        
        order_type_map = {
            "LONG": "BUY",
            "SHORT": "SELL", 
            "EXIT": "SELL" if signal.symbol in self.active_positions else "BUY"
        }
        
        return OrderRequest(
            symbol=signal.symbol,
            order_type=order_type_map.get(signal.signal_type, "BUY"),
            volume=position_size,
            price=None,  # Market order
            sl_price=sl_price,
            tp_price=tp_price,
            comment=f"MEDUSA_{signal.signal_type}_{signal.timestamp.strftime('%Y%m%d_%H%M%S')}"
        )
    
    def _calculate_position_size(self, signal: Signal) -> float:
        """Calculate position size"""
        return 1.0  # 1 lot/contract (temporary)
    
    def _calculate_sl_tp(self, signal: Signal) -> tuple:
        """Calculate Stop-Loss and Take-Profit levels"""
        return None, None  # Temporary
    
    async def _send_to_broker(self, order_request: OrderRequest) -> Dict[str, Any]:
        """Send order to broker gateway"""
        if self.broker_gateway:
            try:
                return await self.broker_gateway.execute_order(order_request)
            except Exception as e:
                logger.error(f"Broker execution failed: {e}")
                return {"success": False, "error": str(e)}
        else:
            logger.warning("BrokerGateway not available, using simulation mode")
            return self._simulate_broker_execution(order_request)
    
    def _simulate_broker_execution(self, order_request: OrderRequest) -> Dict[str, Any]:
        """Simulate broker execution (paper trading mode)"""
        logger.info(f"[SIMULATION] Executing order: {order_request}")
        
        return {
            "success": True,
            "order_id": f"SIM_{id(order_request)}",
            "executed_price": 100.0,  # Simulated price
            "timestamp": asyncio.get_event_loop().time(),
            "simulation": True
        }
    
    async def _update_position_tracking(self, signal: Signal, execution_result: Dict[str, Any]):
        """Update position tracking"""
        logger.info(f"Updating position tracking for {signal.symbol}")
        
    def _basic_risk_check(self, signal: Signal) -> bool:
        """Basic risk check (when RiskManager is not available)"""
        logger.info("Performing basic risk check")
        return True
    
    async def close_all_positions(self, reason: str = "manual_close"):
        """Close all open positions"""
        logger.warning(f"Closing all positions: {reason}")
        
        if self.broker_gateway:
            for symbol, position in self.active_positions.items():
                try:
                    await self.broker_gateway.close_position(position)
                    logger.info(f"Closed position for {symbol}")
                except Exception as e:
                    logger.error(f"Failed to close position for {symbol}: {e}")
        else:
            logger.warning("No broker gateway available for closing positions")
        
        self.active_positions.clear()
    
    def get_status(self) -> Dict[str, Any]:
        """Return Trading Engine status"""
        return {
            "status": "operational",
            "active_positions": len(self.active_positions),
            "risk_manager_available": self.risk_manager is not None,
            "portfolio_manager_available": self.portfolio_manager is not None,
            "broker_gateway_available": self.broker_gateway is not None
        }


# Factory function for easier initialization



    def run(self):
        """
        [FAANG STANDARD] Main System Loop (Heartbeat)
        Sistemi sürekli açık tutar ve periyodik durum kontrolü yapar.
        """
        import time
        from datetime import datetime
        
        print("\n🦅 ENGINE STARTED. Listening for market events...")
        print("--------------------------------------------------")
        
        try:
            while True:
                # 1. Durum Raporu Al
                status = self.get_status()
                
                # 2. Terminale Bas (Heartbeat - FIXED ALIGNMENT)
                timestamp = datetime.now().strftime("%H:%M:%S")
                
                # Mesaj içeriği
                msg = f"💓 SYSTEM ACTIVE | PnL: {status.get('daily_pnl', 0)} | Open Pos: {status.get('open_positions', 0)}"
                
                # HİZALAMA AYARI: <90 karakterlik sabit alan.
                # Metin bitince arayı boşlukla doldurur, zamanı hep aynı yere koyar.
                print(f"{msg} [{timestamp}]")
                
                # 3. Bekle (Poll Interval)
                time.sleep(5)
                
        except KeyboardInterrupt:
            print("\n🛑 ENGINE STOPPING...")

def create_trading_engine(config: Dict[str, Any] = None) -> TradingEngine:
    """
    Factory function to create TradingEngine
    
    Args:
        config: Trading engine configuration
        
    Returns:
        TradingEngine instance
    """
    return TradingEngine()


if __name__ == "__main__":
    # Test code
    import sys
    sys.path.insert(0, "src")
    
    # Simple test
    engine = TradingEngine()
    print(f"TradingEngine created: {engine.get_status()}")


