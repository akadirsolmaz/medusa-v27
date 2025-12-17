# risk_manager.py - MEDUSA V2.7 Platinum Risk Management Engine
# Version: 2.0
# Document Reference: MEDUSA V2.7 PLATINUM - TECHNICAL DESIGN AND IMPLEMENTATION DOCUMENT V2, Section 5

import logging
import asyncio
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, time
from dataclasses import dataclass
import numpy as np

# Core imports
from core.entities.signal import Signal
from core.entities.position import Position
from core.entities.trade import Trade

logger = logging.getLogger(__name__)


@dataclass
class RiskCheckResult:
    """Risk check result data structure"""
    approved: bool
    reason: str
    details: Dict[str, Any]
    timestamp: datetime


class RiskManager:
    """
    MEDUSA V2.7 Risk Management Engine - Sermaye koruma ????ncelikli risk y????netimi.
    
    Dok????man Referans: B????l????m 5 - Finansal Protokoller ve Risk Y????netimi
    Sorumluluklar:
    1. Sermaye y????netimi ve pozisyon kontrolleri
    2. Operasyonel zaman ve vade bazl???? k????s????tlar
    3. Piyasa ve sekt????r konsantrasyon k????s????tlar????
    4. Dinamik stop-loss ve kar alma mekanizmalar????
    5. 1 saniyelik real-time risk taramas???? (refleks mekanizmas????)
    """
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        Risk Manager ba????lat????c????
        
        Args:
            config: Risk y????netimi konfig????rasyonu
        """
        self.config = config or self._load_default_config()
        self.logger = logging.getLogger(f"{__name__}.RiskManager")
        
        # Risk limitleri
        self.initial_capital = self.config.get("INITIAL_CAPITAL", 240000.0)
        self.current_capital = self.initial_capital
        self.max_capital_usage = self.config.get("MAX_CAPITAL_USAGE", 0.30)  # %30
        self.max_concurrent_positions = self.config.get("MAX_CONCURRENT_POSITIONS", 6)
        self.risk_per_trade = self.config.get("RISK_PER_TRADE", 0.02)  # %2 per trade
        self.daily_loss_limit = self.config.get("DAILY_LOSS_LIMIT", -0.02)  # -%2 daily
        
        # Zaman k????s????tlar????
        self.daily_force_close_time = time(17, 50)  # 17:50 zorunlu kapan????????
        self.expiration_days_before = self.config.get("EXPIRATION_DAYS_BEFORE", 3)
        
        # Sekt????r limitleri
        self.sector_map = self.config.get("SECTOR_MAP", {})
        self.max_positions_per_sector = self.config.get("MAX_POSITIONS_PER_SECTOR", 1)
        
        # Durum takibi
        self.active_positions: Dict[str, Position] = {}
        self.daily_pnl = 0.0
        self.sector_exposure: Dict[str, int] = {}
        
        # Refleks mekanizmas???? (1 saniye)
        self.reflex_task = None
        self.reflex_running = False
        
        self.logger.info(f"RiskManager initialized with {self.initial_capital} TL capital")
        self.logger.info(f"Max positions: {self.max_concurrent_positions}, Max capital usage: {self.max_capital_usage*100}%")

    def check_capital_sufficiency(self, required_capital: float) -> bool:
        """
        Sermaye yeterlili?ini kontrol eder.
        
        Args:
            required_capital: Gerekli sermaye (TL)
            
        Returns:
            Sermaye yeterli mi?
        """
        available_capital = self.portfolio_manager.portfolio.current_capital
        is_sufficient = available_capital >= required_capital
        
        if not is_sufficient:
            logger.warning(f"Insufficient capital: {available_capital:,.2f} < {required_capital:,.2f}")
        
        return is_sufficient
    
    def check_sector_exposure(self, new_sector: str, current_sectors: List[str]) -> bool:
        """
        Sekt?r maruziyet limitini kontrol eder.
        
        Args:
            new_sector: Yeni pozisyonun sekt?r?
            current_sectors: Mevcut pozisyonlar?n sekt?rleri
            
        Returns:
            Sekt?r limiti a??lm?? m??
        """
        max_sector_exposure = self.config.get('max_sector_exposure', 1)
        
        # Count occurrences of new_sector in current_sectors
        sector_count = current_sectors.count(new_sector)
        
        # Check if adding new position would exceed limit
        would_exceed = (sector_count + 1) > max_sector_exposure
        
        if would_exceed:
            logger.warning(f"Sector limit exceeded: {new_sector} already has {sector_count} positions")
        
        return not would_exceed
    
    def check_position_limits(self, new_position_size: float = 0) -> Tuple[bool, Dict[str, bool]]:
        """
        T?m pozisyon limitlerini kontrol eder.
        
        Args:
            new_position_size: Yeni pozisyon b?y?kl??? (opsiyonel)
            
        Returns:
            (t?m_limitler_ge?erli_mi, limit_kontrol_sonu?lar?)
        """
        results = {}
        
        # Get current positions count
        current_positions = len(self.active_positions)
        
        # 1. Max concurrent positions
        max_positions = self.config.get('max_concurrent_positions', 6)
        results['max_positions'] = (current_positions + 1) <= max_positions
        
        # 2. Max position size
        max_size = self.config.get('max_position_size', 100.0)
        results['max_size'] = new_position_size <= max_size
        
        # 3. Min position size
        min_size = self.config.get('min_position_size', 1.0)
        results['min_size'] = new_position_size >= min_size
        
        # All checks must pass
        all_passed = all(results.values())
        
        if not all_passed:
            failed_checks = [k for k, v in results.items() if not v]
            logger.warning(f"Position limits failed: {failed_checks}")
        
        return all_passed, results    
    def _load_default_config(self) -> Dict[str, Any]:
        """Varsay????lan risk konfig????rasyonu"""
        return {
            "INITIAL_CAPITAL": 240000.0,
            "MAX_CAPITAL_USAGE": 0.30,
            "MAX_CONCURRENT_POSITIONS": 6,
            "RISK_PER_TRADE": 0.02,
            "DAILY_LOSS_LIMIT": -0.02,
            "EXPIRATION_DAYS_BEFORE": 3,
            "MAX_POSITIONS_PER_SECTOR": 1,
            "SECTOR_MAP": {
                "GARAN": "BANK",
                "AKBNK": "BANK", 
                "YKBNK": "BANK",
                "THYAO": "HAVAYOLU",
                "ASELS": "SAVUNMA",
                "TCELL": "TELEKOM",
            }
        }
    
    async def check_signal(self, signal: Signal) -> RiskCheckResult:
        """
        Bir sinyal i????in risk kontrol???? yapar.
        
        Args:
            signal: Kontrol edilecek sinyal
            
        Returns:
            RiskCheckResult: Risk kontrol sonucu
        """
        self.logger.info(f"Risk check for signal: {signal}")
        
        checks = [
            ("position_limits", self._check_position_limits(signal)),
            ("capital_usage", self._check_capital_usage(signal)),
            ("sector_exposure", self._check_sector_exposure(signal)),
            ("daily_loss_limit", self._check_daily_loss_limit()),
            ("operational_time", self._check_operational_time()),
            ("expiration_dates", self._check_expiration_dates(signal)),
        ]
        
        results = []
        for check_name, check_func in checks:
            result = await check_func
            results.append((check_name, result))
            
            if not result["approved"]:
                self.logger.warning(f"Risk check failed: {check_name} - {result['reason']}")
                return RiskCheckResult(
                    approved=False,
                    reason=f"{check_name}: {result['reason']}",
                    details={"failed_check": check_name, **result},
                    timestamp=datetime.now()
                )
        
        # T????m kontroller ge????ti
        return RiskCheckResult(
            approved=True,
            reason="All risk checks passed",
            details={name: result for name, result in results},
            timestamp=datetime.now()
        )
    
    async def _check_position_limits(self, signal: Signal) -> Dict[str, Any]:
        """Pozisyon limitleri kontrol????"""
        current_positions = len(self.active_positions)
        
        if current_positions >= self.max_concurrent_positions:
            return {
                "approved": False,
                "reason": f"Max positions reached: {current_positions}/{self.max_concurrent_positions}",
                "current": current_positions,
                "max": self.max_concurrent_positions
            }
        
        return {
            "approved": True,
            "reason": f"Position limit OK: {current_positions}/{self.max_concurrent_positions}",
            "current": current_positions,
            "max": self.max_concurrent_positions
        }
    
    async def _check_capital_usage(self, signal: Signal) -> Dict[str, Any]:
        """Sermaye kullan????m???? kontrol????"""
        # Sim????le edilmi???? pozisyon riski hesaplama
        # TODO: Ger????ek pozisyon b????y????kl???????????? hesaplamas???? ile de????i????tir
        estimated_position_risk = self.current_capital * self.risk_per_trade
        total_risk_at_risk = self._calculate_total_risk_at_risk()
        
        max_risk_allowed = self.current_capital * self.max_capital_usage
        
        if total_risk_at_risk + estimated_position_risk > max_risk_allowed:
            return {
                "approved": False,
                "reason": f"Capital usage limit: {total_risk_at_risk:.0f}+{estimated_position_risk:.0f} > {max_risk_allowed:.0f}",
                "current_risk": total_risk_at_risk,
                "new_risk": estimated_position_risk,
                "max_allowed": max_risk_allowed
            }
        
        return {
            "approved": True,
            "reason": f"Capital usage OK: {total_risk_at_risk:.0f}+{estimated_position_risk:.0f} <= {max_risk_allowed:.0f}",
            "current_risk": total_risk_at_risk,
            "new_risk": estimated_position_risk,
            "max_allowed": max_risk_allowed
        }
    
    async def _check_sector_exposure(self, signal: Signal) -> Dict[str, Any]:
        """Sekt????r maruziyeti kontrol????"""
        symbol = getattr(signal, "symbol", "")
        
        # Sembol????n sekt????r????n???? bul
        sector = self.sector_map.get(symbol)
        if not sector:
            self.logger.warning(f"Sector not found for symbol: {symbol}")
            return {"approved": True, "reason": f"Sector not mapped for {symbol}"}
        
        # Sekt????rdeki mevcut pozisyon say????s????n???? hesapla
        positions_in_sector = 0
        for pos_symbol, position in self.active_positions.items():
            if self.sector_map.get(pos_symbol) == sector:
                positions_in_sector += 1
        
        if positions_in_sector >= self.max_positions_per_sector:
            return {
                "approved": False,
                "reason": f"Sector limit reached: {sector} has {positions_in_sector} positions",
                "sector": sector,
                "current": positions_in_sector,
                "max": self.max_positions_per_sector
            }
        
        return {
            "approved": True,
            "reason": f"Sector exposure OK: {sector} has {positions_in_sector}/{self.max_positions_per_sector}",
            "sector": sector,
            "current": positions_in_sector,
            "max": self.max_positions_per_sector
        }
    
    async def _check_daily_loss_limit(self) -> Dict[str, Any]:
        """G????nl????k zarar limiti kontrol????"""
        daily_loss_pct = self.daily_pnl / self.current_capital if self.current_capital > 0 else 0
        
        if daily_loss_pct <= self.daily_loss_limit:
            return {
                "approved": False,
                "reason": f"Daily loss limit breached: {daily_loss_pct:.2%} <= {self.daily_loss_limit:.2%}",
                "daily_pnl": self.daily_pnl,
                "daily_pnl_pct": daily_loss_pct,
                "limit": self.daily_loss_limit
            }
        
        return {
            "approved": True,
            "reason": f"Daily loss OK: {daily_loss_pct:.2%} > {self.daily_loss_limit:.2%}",
            "daily_pnl": self.daily_pnl,
            "daily_pnl_pct": daily_loss_pct,
            "limit": self.daily_loss_limit
        }
    
    async def _check_operational_time(self) -> Dict[str, Any]:
        """Operasyonel zaman kontrol???? (17:50 kural????)"""
        current_time = datetime.now().time()
        
        # 17:50-18:00 aras???? yeni pozisyon a????????lmaz
        if self.daily_force_close_time <= current_time <= time(18, 0):
            return {
                "approved": False,
                "reason": f"Operational time restriction: {current_time} >= {self.daily_force_close_time}",
                "current_time": current_time,
                "restriction_start": self.daily_force_close_time
            }
        
        return {
            "approved": True,
            "reason": f"Operational time OK: {current_time} < {self.daily_force_close_time}",
            "current_time": current_time,
            "restriction_start": self.daily_force_close_time
        }
    
    async def _check_expiration_dates(self, signal: Signal) -> Dict[str, Any]:
        """Vade sonu kontrol????"""
        # TODO: Ger????ek vade tarihleri ile entegre et
        # ????imdilik her zaman ge????erli
        return {
            "approved": True,
            "reason": "Expiration check passed (not implemented)",
            "details": "Expiration check will be implemented with real contract data"
        }

    def check_capital_sufficiency(self, required_capital: float) -> bool:
        """
        Sermaye yeterlili?ini kontrol eder.
        
        Args:
            required_capital: Gerekli sermaye (TL)
            
        Returns:
            Sermaye yeterli mi?
        """
        available_capital = self.portfolio_manager.portfolio.current_capital
        is_sufficient = available_capital >= required_capital
        
        if not is_sufficient:
            logger.warning(f"Insufficient capital: {available_capital:,.2f} < {required_capital:,.2f}")
        
        return is_sufficient
    
    def check_sector_exposure(self, new_sector: str, current_sectors: List[str]) -> bool:
        """
        Sekt?r maruziyet limitini kontrol eder.
        
        Args:
            new_sector: Yeni pozisyonun sekt?r?
            current_sectors: Mevcut pozisyonlar?n sekt?rleri
            
        Returns:
            Sekt?r limiti a??lm?? m??
        """
        max_sector_exposure = self.config.get('max_sector_exposure', 1)
        
        # Count occurrences of new_sector in current_sectors
        sector_count = current_sectors.count(new_sector)
        
        # Check if adding new position would exceed limit
        would_exceed = (sector_count + 1) > max_sector_exposure
        
        if would_exceed:
            logger.warning(f"Sector limit exceeded: {new_sector} already has {sector_count} positions")
        
        return not would_exceed
    
    def check_position_limits(self, new_position_size: float = 0) -> Tuple[bool, Dict[str, bool]]:
        """
        T?m pozisyon limitlerini kontrol eder.
        
        Args:
            new_position_size: Yeni pozisyon b?y?kl??? (opsiyonel)
            
        Returns:
            (t?m_limitler_ge?erli_mi, limit_kontrol_sonu?lar?)
        """
        results = {}
        
        # Get current positions count
        current_positions = len(self.active_positions)
        
        # 1. Max concurrent positions
        max_positions = self.config.get('max_concurrent_positions', 6)
        results['max_positions'] = (current_positions + 1) <= max_positions
        
        # 2. Max position size
        max_size = self.config.get('max_position_size', 100.0)
        results['max_size'] = new_position_size <= max_size
        
        # 3. Min position size
        min_size = self.config.get('min_position_size', 1.0)
        results['min_size'] = new_position_size >= min_size
        
        # All checks must pass
        all_passed = all(results.values())
        
        if not all_passed:
            failed_checks = [k for k, v in results.items() if not v]
            logger.warning(f"Position limits failed: {failed_checks}")
        
        return all_passed, results    
    def _calculate_total_risk_at_risk(self) -> float:
        """Toplam riske maruz sermayeyi hesaplar"""
        # TODO: Ger????ek pozisyon risk hesaplamas???? ile de????i????tir
        total_risk = 0.0
        for position in self.active_positions.values():
            # Basit risk hesaplama: pozisyon b????y????kl???????????? * risk y????zdesi
            position_risk = getattr(position, "risk_amount", 0.0)
            total_risk += position_risk
        
        return total_risk
    
    async def update_position(self, position: Position, action: str = "open"):
        """
        Pozisyon durumunu g????nceller.
        
        Args:
            position: G????ncellenecek pozisyon
            action: "open", "close", "update"
        """
        symbol = getattr(position, "symbol", "")
        
        if action == "open":
            self.active_positions[symbol] = position
            self._update_sector_exposure(symbol, "add")
            self.logger.info(f"Position opened: {symbol}")
            
        elif action == "close":
            if symbol in self.active_positions:
                closed_position = self.active_positions.pop(symbol)
                self._update_sector_exposure(symbol, "remove")
                
                # PnL g????ncelle
                pnl = getattr(closed_position, "pnl", 0.0)
                self.daily_pnl += pnl
                self.current_capital += pnl
                
                self.logger.info(f"Position closed: {symbol}, PnL: {pnl:.2f}")
        
        elif action == "update":
            if symbol in self.active_positions:
                self.active_positions[symbol] = position
                self.logger.debug(f"Position updated: {symbol}")

    def check_capital_sufficiency(self, required_capital: float) -> bool:
        """
        Sermaye yeterlili?ini kontrol eder.
        
        Args:
            required_capital: Gerekli sermaye (TL)
            
        Returns:
            Sermaye yeterli mi?
        """
        available_capital = self.portfolio_manager.portfolio.current_capital
        is_sufficient = available_capital >= required_capital
        
        if not is_sufficient:
            logger.warning(f"Insufficient capital: {available_capital:,.2f} < {required_capital:,.2f}")
        
        return is_sufficient
    
    def check_sector_exposure(self, new_sector: str, current_sectors: List[str]) -> bool:
        """
        Sekt?r maruziyet limitini kontrol eder.
        
        Args:
            new_sector: Yeni pozisyonun sekt?r?
            current_sectors: Mevcut pozisyonlar?n sekt?rleri
            
        Returns:
            Sekt?r limiti a??lm?? m??
        """
        max_sector_exposure = self.config.get('max_sector_exposure', 1)
        
        # Count occurrences of new_sector in current_sectors
        sector_count = current_sectors.count(new_sector)
        
        # Check if adding new position would exceed limit
        would_exceed = (sector_count + 1) > max_sector_exposure
        
        if would_exceed:
            logger.warning(f"Sector limit exceeded: {new_sector} already has {sector_count} positions")
        
        return not would_exceed
    
    def check_position_limits(self, new_position_size: float = 0) -> Tuple[bool, Dict[str, bool]]:
        """
        T?m pozisyon limitlerini kontrol eder.
        
        Args:
            new_position_size: Yeni pozisyon b?y?kl??? (opsiyonel)
            
        Returns:
            (t?m_limitler_ge?erli_mi, limit_kontrol_sonu?lar?)
        """
        results = {}
        
        # Get current positions count
        current_positions = len(self.active_positions)
        
        # 1. Max concurrent positions
        max_positions = self.config.get('max_concurrent_positions', 6)
        results['max_positions'] = (current_positions + 1) <= max_positions
        
        # 2. Max position size
        max_size = self.config.get('max_position_size', 100.0)
        results['max_size'] = new_position_size <= max_size
        
        # 3. Min position size
        min_size = self.config.get('min_position_size', 1.0)
        results['min_size'] = new_position_size >= min_size
        
        # All checks must pass
        all_passed = all(results.values())
        
        if not all_passed:
            failed_checks = [k for k, v in results.items() if not v]
            logger.warning(f"Position limits failed: {failed_checks}")
        
        return all_passed, results    
    def _update_sector_exposure(self, symbol: str, operation: str):
        """Sekt????r maruziyetini g????nceller"""
        sector = self.sector_map.get(symbol)
        if not sector:
            return
        
        if operation == "add":
            self.sector_exposure[sector] = self.sector_exposure.get(sector, 0) + 1
        elif operation == "remove":
            self.sector_exposure[sector] = max(0, self.sector_exposure.get(sector, 1) - 1)
    
    async def start_reflex_mechanism(self):
        """1 saniyelik refleks mekanizmas????n???? ba????lat????r"""
        if self.reflex_running:
            self.logger.warning("Reflex mechanism already running")
            return
        
        self.reflex_running = True
        self.logger.info("Starting 1-second reflex mechanism")
        
        self.reflex_task = asyncio.create_task(self._reflex_loop())
    
    async def stop_reflex_mechanism(self):
        """Refleks mekanizmas????n???? durdurur"""
        if not self.reflex_running:
            return
        
        self.reflex_running = False
        if self.reflex_task:
            self.reflex_task.cancel()
            try:
                await self.reflex_task
            except asyncio.CancelledError:
                pass
        
        self.logger.info("Reflex mechanism stopped")
    
    async def _reflex_loop(self):
        """1 saniyelik risk tarama d????ng????s????"""
        self.logger.info("Reflex loop started")
        
        while self.reflex_running:
            try:
                await self._perform_reflex_check()
                await asyncio.sleep(1)  # 1 saniye
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in reflex loop: {e}")
                await asyncio.sleep(1)
    
    async def _perform_reflex_check(self):
        """Refleks kontrollerini yapar"""
        checks = [
            self._check_stop_losses(),
            self._check_daily_loss_breach(),
            self._check_position_health(),
        ]
        
        for check_name, check_func in checks:
            result = await check_func
            if not result["approved"]:
                self.logger.warning(f"Reflex check failed: {check_name} - {result['reason']}")
                # TODO: Acil durum aksiyonu (panic close)
    
    async def _check_stop_losses(self) -> Dict[str, Any]:
        """Stop-loss kontrol????"""
        # TODO: Ger????ek fiyat verisi ile entegre et
        return {"approved": True, "reason": "Stop-loss check passed (not implemented)"}
    
    async def _check_daily_loss_breach(self) -> Dict[str, Any]:
        """G????nl????k zarar limiti a????????m???? kontrol????"""
        return await self._check_daily_loss_limit()
    
    async def _check_position_health(self) -> Dict[str, Any]:
        """Pozisyon sa????l????k kontrol????"""
        # TODO: Pozisyon PnL, margin call riski vs.
        return {"approved": True, "reason": "Position health OK (not implemented)"}

    def check_capital_sufficiency(self, required_capital: float) -> bool:
        """
        Sermaye yeterlili?ini kontrol eder.
        
        Args:
            required_capital: Gerekli sermaye (TL)
            
        Returns:
            Sermaye yeterli mi?
        """
        available_capital = self.portfolio_manager.portfolio.current_capital
        is_sufficient = available_capital >= required_capital
        
        if not is_sufficient:
            logger.warning(f"Insufficient capital: {available_capital:,.2f} < {required_capital:,.2f}")
        
        return is_sufficient
    
    def check_sector_exposure(self, new_sector: str, current_sectors: List[str]) -> bool:
        """
        Sekt?r maruziyet limitini kontrol eder.
        
        Args:
            new_sector: Yeni pozisyonun sekt?r?
            current_sectors: Mevcut pozisyonlar?n sekt?rleri
            
        Returns:
            Sekt?r limiti a??lm?? m??
        """
        max_sector_exposure = self.config.get('max_sector_exposure', 1)
        
        # Count occurrences of new_sector in current_sectors
        sector_count = current_sectors.count(new_sector)
        
        # Check if adding new position would exceed limit
        would_exceed = (sector_count + 1) > max_sector_exposure
        
        if would_exceed:
            logger.warning(f"Sector limit exceeded: {new_sector} already has {sector_count} positions")
        
        return not would_exceed
    
    def check_position_limits(self, new_position_size: float = 0) -> Tuple[bool, Dict[str, bool]]:
        """
        T?m pozisyon limitlerini kontrol eder.
        
        Args:
            new_position_size: Yeni pozisyon b?y?kl??? (opsiyonel)
            
        Returns:
            (t?m_limitler_ge?erli_mi, limit_kontrol_sonu?lar?)
        """
        results = {}
        
        # Get current positions count
        current_positions = len(self.active_positions)
        
        # 1. Max concurrent positions
        max_positions = self.config.get('max_concurrent_positions', 6)
        results['max_positions'] = (current_positions + 1) <= max_positions
        
        # 2. Max position size
        max_size = self.config.get('max_position_size', 100.0)
        results['max_size'] = new_position_size <= max_size
        
        # 3. Min position size
        min_size = self.config.get('min_position_size', 1.0)
        results['min_size'] = new_position_size >= min_size
        
        # All checks must pass
        all_passed = all(results.values())
        
        if not all_passed:
            failed_checks = [k for k, v in results.items() if not v]
            logger.warning(f"Position limits failed: {failed_checks}")
        
        return all_passed, results    
    def get_status(self) -> Dict[str, Any]:
        """Risk Manager durumunu d????nd????r????r"""
        return {
            "status": "operational",
            "current_capital": self.current_capital,
            "daily_pnl": self.daily_pnl,
            "active_positions": len(self.active_positions),
            "sector_exposure": self.sector_exposure,
            "reflex_running": self.reflex_running,
            "risk_limits": {
                "max_positions": self.max_concurrent_positions,
                "max_capital_usage": self.max_capital_usage,
                "risk_per_trade": self.risk_per_trade,
                "daily_loss_limit": self.daily_loss_limit
            }
        }
    
    async def force_close_all_positions(self, reason: str = "risk_breach"):
        """T????m pozisyonlar???? zorla kapat????r"""
        self.logger.warning(f"Force closing all positions: {reason}")
        
        # Active positions listesini kopyala (iteration s????ras????nda de????i????ecek)
        positions_to_close = list(self.active_positions.keys())
        
        for symbol in positions_to_close:
            # TODO: TradingEngine ile entegre et
            self.logger.info(f"Force closing position: {symbol}")
            # Pozisyonu kald????r
            if symbol in self.active_positions:
                position = self.active_positions.pop(symbol)
                self._update_sector_exposure(symbol, "remove")
        
        self.logger.info(f"All positions closed: {len(positions_to_close)} positions")


# Factory function
def create_risk_manager(config: Dict[str, Any] = None) -> RiskManager:
    """
    RiskManager olu????turmak i????in factory function
    
    Args:
        config: Risk manager konfig????rasyonu
        
    Returns:
        RiskManager instance
    """
    return RiskManager(config)


if __name__ == "__main__":
    # Test kodu
    import sys
    sys.path.insert(0, "src")
    
    print("=== RiskManager Test ===")
    
    # Create instance
    risk_manager = RiskManager()
    print(f"Created: {risk_manager.get_status()}")
    
    # Test signal
    @dataclass
    class TestSignal:
        symbol: str = "GARAN"
        signal_type: str = "LONG"
    
    test_signal = TestSignal()
    
    # Async test
    async def test():
        result = await risk_manager.check_signal(test_signal)
        print(f"Risk check result: {result}")
        
        # Check status
        status = risk_manager.get_status()
        print(f"Status: {status}")
    
    import asyncio
    asyncio.run(test())
