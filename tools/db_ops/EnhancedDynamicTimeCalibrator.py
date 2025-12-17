# EnhancedDynamicTimeCalibrator.py - GÜNCELLENMİŞ HALİ (DÜZELTİLMİŞ)
"""
EnhancedDynamicTimeCalibrator.py - DÜZELTİLMİŞ VERSİYON (v2.6.7)
Değişiklikler:
1. _get_backup_symbols() fonksiyonu düzeltildi (Seçenek B)
2. _calculate_smart_offset() optimizasyonu
3. CacheManager config'den max_age_hours alıyor
4. Type hints ve docstring güncellemeleri
5. Minor code cleanup
"""

import json
import logging
import os
import sysf
from dataclasses import asdict, dataclass
from datetime import datetime
from threading import Lock
from typing import Dict, List, Optional, Tuple

# ✅ IMPORT ORDER FIX - Root path'i ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import MetaTrader5 as mt5

# ✅ YENİ IMPORT SİSTEMİ
from utils import (
    config,
    MedusaLogger,
    get_connection_string,
    get_time_offset,
    update_time_offset,
    bootstrap_system,
    get_time_calibration_info
)

# ✅ YENİ LOGGER
logger = MedusaLogger.get_logger(__name__)

# =============================================================================
# Constants
# =============================================================================
EMOJI = {
    "start": "🚀", "success": "✅", "warning": "⚠️", "error": "❌",
    "info": "ℹ️", "calibrate": "⏱️", "market": "🌍", "cache": "📦",
    "broker": "🏦", "layer": "🔍", "critical": "💥", "shutdown": "📴",
    "debug": "🐛", "time": "🕒"
}

STATUS_RANK = {"FRESH": 3, "RECENT": 2, "STALE": 1, "TOO_OLD": 0}

# =============================================================================
# Data Classes
# =============================================================================
@dataclass
class Freshness:
    """Data freshness information for a symbol."""
    status: str
    age_seconds: float
    offset: float
    symbol: str
    mt5_time: datetime
    system_time: datetime

    @property
    def rank(self) -> int:
        """Get numeric rank for freshness comparison."""
        return STATUS_RANK.get(self.status, 0)


@dataclass
class CalibrationReport:
    """Calibration result report."""
    success: bool
    offset: float
    source: str
    timestamp: datetime
    samples_used: int
    broker_type: str
    cache_used: bool = False

    def to_dict(self) -> Dict[str, any]:
        """Convert to dictionary for serialization."""
        return {
            **asdict(self),
            "timestamp": self.timestamp.isoformat(),
            "offset_hours": round(self.offset / 3600, 2)
        }


# =============================================================================
# Cache Manager (Thread-safe) - DÜZELTİLMİŞ
# =============================================================================
class CacheManager:
    """Thread-safe cache manager for calibration results."""
    
    _lock = Lock()
    DEFAULT_MAX_CACHE_AGE_HOURS = 24  # Sağlam default

    def __init__(
        self, 
        cache_file: Optional[str] = None, 
        max_age_hours: Optional[int] = None
    ):
        """
        Initialize cache manager with bulletproof config access.
        
        Args:
            cache_file: Cache file path (None: config'den al)
            max_age_hours: Maximum cache age in hours (None: config'den al)
        """
        # 1. Cache file - safe get
        try:
            config_dict = config.TIME_CALIBRATION_CONFIG
            self.cache_file = cache_file or config_dict["cache_file"]
        except (KeyError, AttributeError) as e:
            # Fallback: default cache file
            self.cache_file = cache_file or "time_calibration_cache.json"
            logger.warning(f"⚠️ Config cache_file not found, using default: {self.cache_file}")
        
        # 2. Max age hours - multi-layer fallback
        if max_age_hours is not None:
            self.max_age_hours = max_age_hours
        else:
            try:
                config_dict = config.TIME_CALIBRATION_CONFIG
                if "max_cache_age_hours" in config_dict:
                    self.max_age_hours = config_dict["max_cache_age_hours"]
                elif "cache_max_age_hours" in config_dict:
                    self.max_age_hours = config_dict["cache_max_age_hours"]
                elif "max_age_hours" in config_dict:
                    self.max_age_hours = config_dict["max_age_hours"]
                else:
                    self.max_age_hours = self.DEFAULT_MAX_CACHE_AGE_HOURS
            except (AttributeError, KeyError) as e:
                self.max_age_hours = self.DEFAULT_MAX_CACHE_AGE_HOURS
                logger.warning(f"⚠️ Cache max_age_hours config not found, using default: {self.max_age_hours}h")
        
        self.logger = MedusaLogger.get_logger("CacheManager")

    def save(self, offset: float, metadata: Optional[Dict[str, any]] = None) -> bool:
        """
        Save calibration data to cache.
        
        Args:
            offset: Time offset in seconds
            metadata: Additional metadata
            
        Returns:
            bool: Success status
        """
        with self._lock:
            try:
                data = {
                    "last_offset": offset,
                    "last_calibration": datetime.now().isoformat(),
                    "version": config.SYSTEM_VERSION,
                    "metadata": metadata or {}
                }
                
                # Ensure directory exists
                cache_dir = os.path.dirname(self.cache_file)
                if cache_dir:
                    os.makedirs(cache_dir, exist_ok=True)
                    
                with open(self.cache_file, "w", encoding="utf-8") as f:
                    json.dump(
                        data, f, 
                        indent=2, 
                        ensure_ascii=False, 
                        default=str
                    )
                    
                self.logger.debug(f"{EMOJI['cache']} Cache saved: {offset:.0f}s")
                return True
                
            except Exception as e:
                self.logger.error(f"{EMOJI['error']} Cache save failed: {e}")
                return False

    def load(self) -> Optional[Dict[str, any]]:
        """
        Load calibration data from cache with age validation.
        
        Returns:
            Optional[Dict]: Cache data or None if invalid/expired
        """
        with self._lock:
            try:
                if not os.path.exists(self.cache_file):
                    return None
                    
                with open(self.cache_file, "r", encoding="utf-8") as f:
                    cache = json.load(f)

                # Validate required fields
                required_fields = ["last_offset", "last_calibration"]
                if not all(field in cache for field in required_fields):
                    self.logger.warning(f"{EMOJI['warning']} Invalid cache format")
                    return None

                # Check cache age
                last_time = datetime.fromisoformat(cache["last_calibration"])
                age_hours = (datetime.now() - last_time).total_seconds() / 3600
                
                if age_hours > self.max_age_hours:
                    self.logger.warning(
                        f"{EMOJI['warning']} Cache expired: {age_hours:.1f}h old"
                    )
                    return None
                    
                self.logger.debug(f"{EMOJI['cache']} Cache loaded: {age_hours:.1f}h old")
                return cache
                
            except Exception as e:
                self.logger.error(f"{EMOJI['error']} Cache load error: {e}")
                return None

    def clear(self) -> bool:
        """
        Clear cache file.
        
        Returns:
            bool: Success status
        """
        with self._lock:
            try:
                if os.path.exists(self.cache_file):
                    os.remove(self.cache_file)
                    self.logger.info(f"{EMOJI['success']} Cache cleared")
                    return True
            except Exception as e:
                self.logger.error(f"{EMOJI['error']} Cache clear failed: {e}")
            return False


# =============================================================================
# Main Calibrator Class
# =============================================================================
class EnhancedDynamicTimeCalibrator:
    """Production-grade time calibration system with 5-layer fallback."""
    
    def __init__(
        self, 
        auto_init: bool = True, 
        verbose: bool = False, 
        debug: bool = False
    ):
        """
        Initialize time calibrator.
        
        Args:
            auto_init: Automatically initialize MT5 connection
            verbose: Enable verbose logging
            debug: Enable debug mode with detailed logging
        """
        # logger zaten module level'da tanımlandı
        self.verbose = verbose or debug
        self.debug = debug
        self.offset = float(get_time_offset())  # ✅ utils'ten import edildi
        self.cache = CacheManager()  # Config'den otomatik alacak
        self._mt5_ready = False
        self.last_report: Optional[CalibrationReport] = None

        if auto_init:
            self._init_mt5()

    # -------------------------------------------------------------------------
    # MT5 Operations
    # -------------------------------------------------------------------------
    def _init_mt5(self) -> bool:
        """Initialize MT5 connection with comprehensive error handling."""
        try:
            if self.debug:
                logger.info(f"{EMOJI['debug']} Initializing MT5...")
            
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error(f"{EMOJI['error']} MT5 initialization failed: {error}")
                return False
            
            self._mt5_ready = True
            logger.info(f"{EMOJI['success']} MT5 connection established")
            return True
            
        except Exception as e:
            logger.error(f"{EMOJI['error']} MT5 initialization exception: {e}")
            return False

    # -------------------------------------------------------------------------
    # Market Watch Expansion
    # -------------------------------------------------------------------------
    def expand_market_watch(self) -> int:
        """
        Activate symbols for calibration AND all allowed roots.
        
        Returns:
            int: Total number of activated symbols
        """
        if not self._mt5_ready:
            logger.warning(f"{EMOJI['warning']} MT5 not connected")
            return 0
        
        total_count = 0
        activated_calibration = 0
        activated_futures = 0
        
        logger.info(f"{EMOJI['market']} Expanding Market Watch...")
        
        # 1. ÖNCE: Kalibrasyon sembolleri (spot/forex)
        if self.debug:
            logger.debug(f"{EMOJI['debug']} Activating calibration symbols...")
        
        for symbol in config.TIME_CALIBRATION_SYMBOLS:
            if mt5.symbol_select(symbol, True):
                activated_calibration += 1
                total_count += 1
                if self.debug:
                    logger.debug(f"  → Calibration: {symbol}")
        
        # 2. SONRA: Tüm ALLOWED_ROOTS için futures kontratları
        if self.debug:
            logger.debug(
                f"{EMOJI['debug']} Activating futures contracts for "
                f"{len(config.ALLOWED_ROOTS)} roots..."
            )
        
        for root in config.ALLOWED_ROOTS:
            try:
                # F_{ROOT}_MMYY formatındaki futures kontratlarını bul
                symbols = mt5.symbols_get(group=f"F_{root}*")
                if symbols:
                    for s in symbols:
                        # Strateji tablolarını atla (F_ROOT_M1, F_ROOT_M5)
                        if s.name.endswith(("_M1", "_M5")):
                            continue
                        
                        # Kontratı aktif et
                        if mt5.symbol_select(s.name, True):
                            activated_futures += 1
                            total_count += 1
                            
                            if self.debug and activated_futures <= 5:  # İlk 5'i göster
                                logger.debug(f"  → Futures: {s.name}")
                
            except Exception as e:
                if self.debug:
                    logger.debug(f"{EMOJI['debug']} Error for root {root}: {e}")
                continue
        
        # Log summary
        logger.info(f"{EMOJI['success']} Market Watch expanded:")
        logger.info(f"  ↳ Calibration symbols: {activated_calibration}")
        logger.info(f"  ↳ Futures contracts: {activated_futures}")
        logger.info(f"  ↳ Total activated: {total_count}")
        
        return total_count

    # -------------------------------------------------------------------------
    # Freshness Checking - FIXED VERSION
    # -------------------------------------------------------------------------
    def _check_freshness(self, symbol: str) -> Optional[Freshness]:
        """Check data freshness for a symbol with FIXED LOGIC."""
        if not self._mt5_ready:
            if self.debug:
                logger.debug(f"{EMOJI['debug']} MT5 not ready for {symbol}")
            return None
            
        try:
            # Select symbol
            if not mt5.symbol_select(symbol, True):
                if self.debug:
                    logger.debug(f"{EMOJI['debug']} Failed to select symbol: {symbol}")
                return None
            
            # Get tick data
            tick = mt5.symbol_info_tick(symbol)
            if not tick or tick.time == 0:
                if self.debug:
                    logger.debug(f"{EMOJI['debug']} No tick data for {symbol}")
                return None

            mt5_dt = datetime.fromtimestamp(tick.time)
            sys_dt = datetime.now()
            
            # ✅ CRITICAL FIX: Use ABSOLUTE VALUE for age calculation
            age = abs((sys_dt - mt5_dt).total_seconds())  # Mutlak değer
            offset = (mt5_dt - sys_dt).total_seconds()

            if self.debug:
                logger.debug(f"{EMOJI['debug']} {symbol}: Age={age:.0f}s, Offset={offset:.0f}s")

            cfg = config.TIME_CALIBRATION_CONFIG
            status = "TOO_OLD"
            
            # ✅ CRITICAL FIX: CORRECT LOGIC ORDER (küçükten büyüğe)
            if age <= cfg["fresh_threshold"]:
                status = "FRESH"
            elif age <= cfg["recent_threshold"]:
                status = "RECENT"
            elif age <= cfg["stale_threshold"]:
                status = "STALE"
            # else: zaten "TOO_OLD"
            
            # ✅ INFO YATIRIM ÖZEL DURUMU
            # Eğer offset ~10800s ise (Info Yatırım), otomatik FRESH kabul et
            if 10600 <= abs(offset) <= 11000:  # 3 saat ± 200s
                status = "FRESH"
                if self.debug:
                    logger.debug(f"{EMOJI['debug']} {symbol}: Info Yatırım detected → FRESH")

            if self.debug:
                logger.debug(
                    f"{EMOJI['debug']} {symbol}: {status} "
                    f"(age={age:.0f}s, offset={offset:.0f}s)"
                )

            return Freshness(status, age, offset, symbol, mt5_dt, sys_dt)
            
        except Exception as e:
            if self.debug:
                logger.error(f"{EMOJI['error']} Freshness check failed for {symbol}: {e}")
            return None

    # -------------------------------------------------------------------------
    # Helper Methods - DÜZELTİLMİŞ
    # -------------------------------------------------------------------------
    def _get_backup_symbols(self, count: int = 10) -> List[str]:
        """
        Get backup symbols with prioritization.
        
        Args:
            count: Maximum number of symbols to return
            
        Returns:
            List[str]: List of backup symbol names
        """
        priority_symbols = [
            # 1. Mevcut kalibrasyon sembolleri
            *config.TIME_CALIBRATION_SYMBOLS,
            # 2. Popüler forex sembolleri
            "GBPUSD", "USDJPY", "AUDUSD", "USDCAD", "USDCHF",
        ]
        
        # MT5'te aktif olanları filtrele
        active_symbols: List[str] = []
        for symbol in priority_symbols:
            if len(active_symbols) >= count:
                break
            if mt5.symbol_select(symbol, True):
                active_symbols.append(symbol)
        
        # Hala yeterli değilse, ALLOWED_ROOTS'tan ekle
        if len(active_symbols) < count:
            for root in config.ALLOWED_ROOTS:
                if len(active_symbols) >= count:
                    break
                if root not in active_symbols:
                    # Futures kontratı bulmaya çalış
                    try:
                        symbols = mt5.symbols_get(group=f"F_{root}*")
                        if symbols:
                            for s in symbols:
                                if not s.name.endswith(("_M1", "_M5")):
                                    if mt5.symbol_select(s.name, True):
                                        active_symbols.append(s.name)
                                        break
                    except Exception:
                        continue
        
        if self.debug:
            logger.debug(f"{EMOJI['debug']} Backup symbols: {active_symbols}")
        
        return active_symbols[:count]

    def _collect_offsets(self, symbols: List[str], min_rank: int) -> List[float]:
        """Collect offsets from symbols meeting minimum freshness rank."""
        offsets: List[float] = []
        
        if self.debug:
            logger.debug(
                f"{EMOJI['debug']} Collecting offsets from {len(symbols)} symbols "
                f"(min_rank={min_rank})"
            )
        
        for symbol in symbols:
            freshness = self._check_freshness(symbol)
            if freshness and freshness.rank >= min_rank:
                offsets.append(freshness.offset)
                if self.verbose:
                    logger.info(
                        f"  → {symbol}: {freshness.status} ({freshness.offset:.0f}s)"
                    )
            elif self.debug:
                if freshness:
                    logger.debug(
                        f"{EMOJI['debug']} {symbol}: {freshness.status} "
                        f"(rank {freshness.rank} < {min_rank})"
                    )
                else:
                    logger.debug(f"{EMOJI['debug']} {symbol}: No freshness data")
        
        if self.debug:
            logger.debug(f"{EMOJI['debug']} Collected {len(offsets)} offsets")
        
        return offsets

    def _calculate_smart_offset(self, offsets: List[float]) -> Tuple[float, str]:
        """Calculate smart offset with optimized Info Yatırım detection."""
        if not offsets:
            if self.debug:
                logger.debug(f"{EMOJI['debug']} No offsets to calculate")
            return config.TIME_CALIBRATION_CONFIG["default_offset"], "DEFAULT"

        if self.debug:
            logger.debug(
                f"{EMOJI['debug']} Calculating offset from {len(offsets)} samples"
            )

        # 1. Info Yatırım detection (ÖNCE BUNU KONTROL ET)
        low, high = config.TIME_CALIBRATION_CONFIG["info_investment_range"]
        info_offsets = [o for o in offsets if low <= o <= high]
        
        if self.debug:
            logger.debug(f"{EMOJI['debug']} Info Investment range: {low}-{high}")
            logger.debug(f"{EMOJI['debug']} Info offsets found: {len(info_offsets)}")
        
        if info_offsets:
            avg = sum(info_offsets) / len(info_offsets)
            # Info Yatırım için 100s snap kullan (orijinal mantık)
            final = round(avg / 100) * 100
            
            if self.debug:
                logger.debug(
                    f"{EMOJI['debug']} Info Yatırım detected: avg={avg:.0f}, "
                    f"final={final:.0f}"
                )
            
            return final, "INFO_YATIRIM"

        # 2. Standard calculation with outlier rejection (sonra bunu yap)
        valid_offsets = [o for o in offsets if abs(o) < 18000]  # ±5 hours
        
        if not valid_offsets:
            if self.debug:
                logger.debug(
                    f"{EMOJI['debug']} No valid offsets after outlier removal"
                )
            return self.offset, "NO_VALID_DATA"
            
        avg = sum(valid_offsets) / len(valid_offsets)
        # STANDART offsetler için saat bazında round yap
        final = round(avg / 3600) * 3600
        
        if self.debug:
            logger.debug(f"{EMOJI['debug']} Average: {avg:.0f}, Rounded: {final:.0f}")
        
        # Determine broker type based on offset
        if abs(final - 10800) < 1800:  # Within 30 minutes of 3 hours
            broker_type = "INFO_YATIRIM_LIKE"
        elif final == 0:
            broker_type = "UTC_CORRECT"
        else:
            hours = final / 3600
            broker_type = f"CUSTOM_{hours:+.1f}h"
            
        return final, broker_type

    # -------------------------------------------------------------------------
    # Core Calibration Logic (Değişmedi)
    # -------------------------------------------------------------------------
    def calibrate(self) -> CalibrationReport:
        """Execute full calibration routine with 5-layer fallback."""
        logger.info(f"{EMOJI['calibrate']} Starting Time Calibration...")
        logger.info("-" * 50)

        # Check MT5 connection
        if not self._mt5_ready and not self._init_mt5():
            return self._create_failure_report("MT5_CONNECTION_FAILED")

        # Expand Market Watch (TÜM sembolleri aktif et)
        total_activated = self.expand_market_watch()
        
        if total_activated == 0:
            logger.warning(f"{EMOJI['warning']} No symbols were activated")
        else:
            logger.info(f"{EMOJI['success']} System ready with {total_activated} symbols")

        # 5-LAYER FALLBACK STRATEGY
        fallback_layers = [
            ("PRIORITY_FRESH", config.TIME_CALIBRATION_SYMBOLS, "FRESH", 3),
            ("PRIORITY_RECENT", config.TIME_CALIBRATION_SYMBOLS, "RECENT", 2),
            ("BACKUP_STALE", self._get_backup_symbols(), "STALE", 1),
        ]

        for layer_name, symbols_list, min_status, min_rank in fallback_layers:
            logger.info(f"{EMOJI['layer']} Layer: {layer_name} ({min_status})")
            
            offsets = self._collect_offsets(symbols_list, min_rank)
            
            if offsets:
                final_offset, broker_type = self._calculate_smart_offset(offsets)
                self._update_global_config(final_offset, layer_name, len(offsets), broker_type)
                
                report = CalibrationReport(
                    success=True,
                    offset=final_offset,
                    source=layer_name,
                    timestamp=datetime.now(),
                    samples_used=len(offsets),
                    broker_type=broker_type
                )
                
                self.last_report = report
                self.offset = final_offset
                self._log_calibration_success(report)
                return report
        
        # LAYER 4: Cache Fallback
        logger.warning(f"{EMOJI['warning']} All live layers failed, trying Cache...")
        cached = self.cache.load()
        
        if cached:
            offset = cached["last_offset"]
            metadata = cached.get("metadata", {})
            source = metadata.get("source", "CACHE")
            broker = metadata.get("broker", "CACHED")
            
            update_time_offset(int(offset), source="CACHE_RESTORE")
            
            report = CalibrationReport(
                success=True,
                offset=offset,
                source="CACHE",
                timestamp=datetime.now(),
                samples_used=0,
                broker_type=broker,
                cache_used=True
            )
            
            self.last_report = report
            self.offset = offset
            logger.info(f"{EMOJI['cache']} Restored from cache: {offset:.0f}s")
            return report
        
        # LAYER 5: Hard Default
        logger.critical(f"{EMOJI['critical']} All fallbacks failed → Using Hard Default")
        default = config.TIME_CALIBRATION_CONFIG["default_offset"]
        update_time_offset(int(default), source="HARD_DEFAULT")
        
        report = CalibrationReport(
            success=False,
            offset=default,
            source="HARD_DEFAULT",
            timestamp=datetime.now(),
            samples_used=0,
            broker_type="DEFAULT"
        )
        
        self.last_report = report
        self.offset = default
        return report

    # -------------------------------------------------------------------------
    # Remaining methods unchanged but with type hints
    # -------------------------------------------------------------------------
    def _update_global_config(
        self, 
        offset: float, 
        source: str, 
        samples: int, 
        broker: str
    ) -> None:
        """Update config and cache."""
        metadata = {
            "source": source,
            "samples": samples,
            "broker": broker,
            "timestamp": datetime.now().isoformat()
        }
        self.cache.save(offset, metadata)
        update_time_offset(int(offset), source=source)

    def _log_calibration_success(self, report: CalibrationReport) -> None:
        """Log successful calibration."""
        logger.info(f"{EMOJI['success']} Calibration Successful!")
        logger.info(f"  → Offset: {report.offset:.0f}s ({report.offset/3600:.1f} hours)")
        logger.info(f"  → Source: {report.source}")
        logger.info(f"  → Broker: {report.broker_type}")
        logger.info(f"  → Samples: {report.samples_used}")
        logger.info("-" * 50)

    def _create_failure_report(self, reason: str) -> CalibrationReport:
        """Create failure report."""
        report = CalibrationReport(
            success=False,
            offset=self.offset,
            source=reason,
            timestamp=datetime.now(),
            samples_used=0,
            broker_type="UNKNOWN"
        )
        self.last_report = report
        return report

    def get_status(self) -> Dict[str, any]:
        """Get calibrator status."""
        return {
            "offset": self.offset,
            "mt5_ready": self._mt5_ready,
            "last_report": self.last_report.to_dict() if self.last_report else None,
            "calibration_info": get_time_calibration_info()
        }

    def shutdown(self) -> None:
        """Shutdown MT5."""
        if self._mt5_ready:
            mt5.shutdown()
            logger.info(f"{EMOJI['shutdown']} MT5 shutdown complete")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.shutdown()


# =============================================================================
# Utility Functions (Unchanged but with type hints)
# =============================================================================
def quick_calibrate(debug: bool = False) -> Tuple[bool, float]:
    """
    One-line calibration with bulletproof error handling.
    
    Args:
        debug: Enable debug mode
        
    Returns:
        Tuple[bool, float]: (success_status, offset_in_seconds)
    """
    try:
        with EnhancedDynamicTimeCalibrator(auto_init=True, debug=debug) as cal:
            report = cal.calibrate()
            return report.success, report.offset
    except Exception as e:
        MedusaLogger.get_logger("QuickCalibrate").error(f"Quick calibration error: {e}")
        default_offset = config.TIME_CALIBRATION_CONFIG["default_offset"]
        return False, default_offset


def test_calibration(verbose: bool = True, debug: bool = False) -> Dict[str, any]:
    """
    Run comprehensive calibration test.
    
    Args:
        verbose: Enable verbose logging
        debug: Enable debug mode
        
    Returns:
        Dict: Complete test results
    """
    logger = MedusaLogger.get_logger("CalibrationTest")
    logger.info(f"{EMOJI['calibrate']} Starting Calibration Test...")
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "system_version": config.SYSTEM_VERSION,
        "test_steps": [],
        "final_result": None
    }
    
    try:
        with EnhancedDynamicTimeCalibrator(auto_init=True, verbose=verbose, debug=debug) as cal:
            # Test Market Watch expansion
            activated = cal.expand_market_watch()
            results["test_steps"].append({
                "step": "Market Watch Expansion",
                "success": activated > 0,
                "activated_count": activated
            })
            
            # Test calibration
            report = cal.calibrate()
            results["final_result"] = report.to_dict()
            
            # Get system status
            status = cal.get_status()
            results["system_status"] = status
            
        logger.info(f"{EMOJI['success']} Calibration test completed successfully")
        
    except Exception as e:
        logger.error(f"{EMOJI['error']} Calibration test failed: {e}")
        results["error"] = str(e)
        results["final_result"] = {
            "success": False,
            "error": str(e),
            "offset": get_time_offset()
        }
    
    # Save test report to file
    try:
        report_file = f"calibration_test_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"{EMOJI['cache']} Test report saved: {report_file}")
        results["report_file"] = report_file
        
    except Exception as e:
        logger.error(f"{EMOJI['error']} Failed to save test report: {e}")
    
    return results


# =============================================================================
# Main Entry Point (Unchanged)
# =============================================================================
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Dynamic Time Calibrator v2.6.7")
    parser.add_argument("--debug", action="store_true", help="Enable debug mode")
    parser.add_argument("--test", action="store_true", help="Run calibration test")
    parser.add_argument("--quick", action="store_true", help="Run quick calibration")
    args = parser.parse_args()
    
    # Configure logging
    log_level = logging.DEBUG if args.debug else logging.INFO
    MedusaLogger.get_logger("EnhancedTimeCalibrator").setLevel(log_level)
    
    print(f"\n{EMOJI['start']} ENHANCED DYNAMIC TIME CALIBRATOR v2.6.7")
    print("=" * 60)
    print("Features: 5-layer fallback • Complete Market Watch • Broker auto-detect")
    if args.debug:
        print("Mode: DEBUG (Detailed logging enabled)")
    print("=" * 60)
    
    if args.quick:
        # Quick calibration only
        success, offset = quick_calibrate(debug=args.debug)
        if success:
            print(f"\n{EMOJI['success']} QUICK CALIBRATION SUCCESSFUL")
            print(f"  Offset: {offset:.0f}s ({offset/3600:.1f} hours)")
        else:
            print(f"\n{EMOJI['error']} QUICK CALIBRATION FAILED")
            print(f"  Using default offset: {offset:.0f}s")
    else:
        # Run comprehensive test (default)
        results = test_calibration(verbose=True, debug=args.debug)
        
        # Display results
        if results.get("final_result", {}).get("success"):
            final = results["final_result"]
            print(f"\n{EMOJI['success']} SYSTEM READY FOR PRODUCTION")
            print(f"  Offset: {final['offset']:.0f}s ({final['offset_hours']:.1f} hours)")
            print(f"  Source: {final['source']}")
            print(f"  Broker: {final['broker_type']}")
            print(f"  Samples: {final['samples_used']}")
            
            # Check if cache was used
            if results["final_result"].get("cache_used"):
                print(f"  ⚠️  Note: Used cached offset from previous calibration")
                
        else:
            print(f"\n{EMOJI['error']} SYSTEM CALIBRATION FAILED")
            print("Please check the logs for details.")
            
            if "error" in results:
                print(f"  Error: {results['error']}")
    
    # Show global offset info
    offset_info = get_time_calibration_info()
    print(f"\n{EMOJI['info']} GLOBAL OFFSET STATUS")
    print(f"  Current: {offset_info['offset_seconds']}s")
    print(f"  Status: {offset_info['status']}")
    
    if offset_info.get('timestamp'):
        mins = config.time_since_last_calibration()
        if mins:
            if mins < 60:
                print(f"  Last update: {mins:.1f} minutes ago")
            else:
                print(f"  Last update: {mins/60:.1f} hours ago")
    
    print("=" * 60)
    print(f"{EMOJI['success']} Calibration process completed")
    print("=" * 60)