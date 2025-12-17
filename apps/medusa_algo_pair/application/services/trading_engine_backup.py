# trading_engine.py - MEDUSA V2.7 Platinum Trading Engine
# Versiyon: 2.0
# Doküman Referansı: MEDUSA V2.7 PLATINUM - TEKNİK TASARIM VE UYGULAMA DOKÜMANI V2, Bölüm 3.3.3

import logging
from typing import Optional, Dict, Any
from dataclasses import dataclass
import asyncio

# Core entities
from core.entities.signal import Signal
from application.services.signal_engine import SignalEngine
from core.entities.position import Position

logger = logging.getLogger(__name__)


@dataclass
class OrderRequest:
    """Order request data structure"""
    symbol: str
    order_type: str  # 'BUY', 'SELL', 'EXIT'
    volume: float
    price: Optional[float] = None  # None means market order
    sl_price: Optional[float] = None
    tp_price: Optional[float] = None
    comment: str = "MEDUSA_V27"


class TradingEngine:
    """
    MEDUSA V2.7 Trading Engine - Sinyalleri işleme dönüştürür ve emir gönderir.
    
    Doküman Referans: Application Katmanı - Trading Engine
    Sorumluluklar:
    1. Gelen sinyali RiskManager ve PortfolioManager ile doğrulama
    2. Onaylanırsa, emri infrastructure katmanındaki broker gateway'ine gönderme
    3. Pozisyon takibi ve yönetimi
    """
    
    def __init__(self, 
                 risk_manager=None,
                 portfolio_manager=None,
                 broker_gateway=None):
        """
        Trading Engine başlatıcı
        
        Args:
            risk_manager: Risk yönetimi için RiskManager instance
            portfolio_manager: Portföy yönetimi için PortfolioManager instance
            broker_gateway: Broker entegrasyonu için gateway
        """
        self.risk_manager = risk_manager
        self.portfolio_manager = portfolio_manager
        self.broker_gateway = broker_gateway
        self.active_positions: Dict[str, Position] = {}
        
        logger.info("TradingEngine initialized")
        
    async def execute_signal(self, signal: Signal) -> Dict[str, Any]:
        """
        Bir sinyali alır ve işleme dönüştürür.
        
        Args:
            signal: İşlenecek sinyal (Signal entity)
            
        Returns:
            Dict: İşlem sonucu bilgileri
        """
        logger.info(f"Processing signal: {signal}")
        
        # 1. Sinyal validasyonu
        if not self._validate_signal(signal):
            return {"status": "rejected", "reason": "signal_validation_failed"}
        
        # 2. Risk kontrolü (RiskManager konsültasyonu)
        risk_approved = await self._check_with_risk_manager(signal)
        if not risk_approved:
            return {"status": "rejected", "reason": "risk_check_failed"}
        
        # 3. Portföy kontrolü (PortfolioManager konsültasyonu)
        portfolio_approved = await self._check_with_portfolio_manager(signal)
        if not portfolio_approved:
            return {"status": "rejected", "reason": "portfolio_check_failed"}
        
        # 4. Emir oluşturma
        order_request = self._create_order_request(signal)
        
        # 5. Broker'a gönderme
        execution_result = await self._send_to_broker(order_request)
        
        # 6. Sonuç işleme
        if execution_result.get("success"):
            await self._update_position_tracking(signal, execution_result)
            
        return execution_result
    
    def _validate_signal(self, signal: Signal) -> bool:
        """Sinyalin temel validasyonunu yapar"""
        # TODO: Daha kapsamlı validasyon ekle
        required_attrs = ['symbol', 'signal_type', 'timestamp', 'confidence']
        
        for attr in required_attrs:
            if not hasattr(signal, attr) or getattr(signal, attr) is None:
                logger.warning(f"Signal validation failed: missing {attr}")
                return False
        
        # Sinyal tipi kontrolü
        valid_types = ['LONG', 'SHORT', 'EXIT']
        if signal.signal_type not in valid_types:
            logger.warning(f"Invalid signal type: {signal.signal_type}")
            return False
            
        return True
    
    async def _check_with_risk_manager(self, signal: Signal) -> bool:
        """Risk Manager ile sinyali kontrol eder"""
        if self.risk_manager:
            try:
                # RiskManager'ın check_signal metodunu çağır
                # Bu metod dokümanda Risk Management katmanında tanımlı
                return await self.risk_manager.check_signal(signal)
            except Exception as e:
                logger.error(f"Risk manager check failed: {e}")
                return False
        else:
            # RiskManager yoksa, temel kontrol yap
            logger.warning("RiskManager not available, using basic checks")
            return self._basic_risk_check(signal)
    
    async def _check_with_portfolio_manager(self, signal: Signal) -> bool:
        """Portfolio Manager ile sinyali kontrol eder"""
        if self.portfolio_manager:
            try:
                # PortfolioManager'ın validate_signal metodunu çağır
                return await self.portfolio_manager.validate_signal(signal)
            except Exception as e:
                logger.error(f"Portfolio manager check failed: {e}")
                return False
        else:
            # PortfolioManager yoksa, temel kontrol yap
            logger.warning("PortfolioManager not available, using basic checks")
            return True  # TODO: Temel portföy kontrolü ekle
    
    def _create_order_request(self, signal: Signal) -> OrderRequest:
        """Sinyali OrderRequest nesnesine dönüştürür"""
        
        # Pozisyon büyüklüğü hesaplama (sabit kesirli method)
        # TODO: Dokümanda belirtilen position_sizing.py ile entegre et
        position_size = self._calculate_position_size(signal)
        
        # Stop-Loss ve Take-Profit seviyeleri
        sl_price, tp_price = self._calculate_sl_tp(signal)
        
        order_type_map = {
            'LONG': 'BUY',
            'SHORT': 'SELL', 
            'EXIT': 'SELL' if signal.symbol in self.active_positions else 'BUY'
        }
        
        return OrderRequest(
            symbol=signal.symbol,
            order_type=order_type_map.get(signal.signal_type, 'BUY'),
            volume=position_size,
            price=None,  # Market order
            sl_price=sl_price,
            tp_price=tp_price,
            comment=f"MEDUSA_{signal.signal_type}_{signal.timestamp.strftime('%Y%m%d_%H%M%S')}"
        )
    
    def _calculate_position_size(self, signal: Signal) -> float:
        """Pozisyon büyüklüğünü hesaplar"""
        # TODO: risk_management/position_sizing.py ile entegre et
        # Şimdilik sabit değer
        return 1.0  # 1 lot/kontrat
    
    def _calculate_sl_tp(self, signal: Signal) -> tuple:
        """Stop-Loss ve Take-Profit seviyelerini hesaplar"""
        # TODO: risk_management/stop_loss_manager.py ile entegre et
        return None, None  # Şimdilik yok
    
    async def _send_to_broker(self, order_request: OrderRequest) -> Dict[str, Any]:
        """Broker gateway'e emri gönderir"""
        if self.broker_gateway:
            try:
                # Broker gateway'in execute_order metodunu çağır
                return await self.broker_gateway.execute_order(order_request)
            except Exception as e:
                logger.error(f"Broker execution failed: {e}")
                return {"success": False, "error": str(e)}
        else:
            # Broker gateway yoksa, simülasyon modu
            logger.warning("BrokerGateway not available, using simulation mode")
            return self._simulate_broker_execution(order_request)
    
    def _simulate_broker_execution(self, order_request: OrderRequest) -> Dict[str, Any]:
        """Broker olmadığında simülasyon yapar"""
        # Kağıt ticaret (paper trading) modu
        logger.info(f"[SIMULATION] Executing order: {order_request}")
        
        return {
            "success": True,
            "order_id": f"SIM_{id(order_request)}",
            "executed_price": 100.0,  # Simüle edilmiş fiyat
            "timestamp": asyncio.get_event_loop().time(),
            "simulation": True
        }
    
    async def _update_position_tracking(self, signal: Signal, execution_result: Dict[str, Any]):
        """Pozisyon takibini günceller"""
        # TODO: ACTIVE_POSITIONS tablosuna kaydet
        logger.info(f"Updating position tracking for {signal.symbol}")
        
    def _basic_risk_check(self, signal: Signal) -> bool:
        """Temel risk kontrolü (RiskManager yoksa)"""
        # TODO: Temel risk kurallarını ekle
        logger.info("Performing basic risk check")
        return True
    
    async def close_all_positions(self, reason: str = "manual_close"):
        """Tüm açık pozisyonları kapatır"""
        logger.warning(f"Closing all positions: {reason}")
        
        if self.broker_gateway:
            # Broker üzerinden kapat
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
        """Trading Engine durumunu döndürür"""
        return {
            "status": "operational",
            "active_positions": len(self.active_positions),
            "risk_manager_available": self.risk_manager is not None,
            "portfolio_manager_available": self.portfolio_manager is not None,
            "broker_gateway_available": self.broker_gateway is not None
        }


# Factory function for easier initialization
def create_trading_engine(config: Dict[str, Any] = None) -> TradingEngine:
    """
    TradingEngine oluşturmak için factory function
    
    Args:
        config: Trading engine konfigürasyonu
        
    Returns:
        TradingEngine instance
    """
    # TODO: Config'den risk_manager, portfolio_manager, broker_gateway oluştur
    return TradingEngine()


if __name__ == "__main__":
    # Test kodu
    import sys
    sys.path.insert(0, 'src')
    
    # Basit test
    engine = TradingEngine()
    print(f"TradingEngine created: {engine.get_status()}")
    
    # Test sinyali oluştur
    from datetime import datetime
    
    @dataclass
    class TestSignal:
        symbol: str = "GARAN"
        signal_type: str = "LONG"
        timestamp: datetime = datetime.now()
        confidence: float = 0.85
    
    test_signal = TestSignal()
    
    # Async test fonksiyonu
    async def test_execution():
        result = await engine.execute_signal(test_signal)
        print(f"Execution result: {result}")
    
    # Testi çalıştır
    asyncio.run(test_execution())

