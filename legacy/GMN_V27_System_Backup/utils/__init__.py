# utils/__init__.py - MEDUSA UTILITIES PACKAGE
"""
MEDUSA Algorithmic Trading System - Utilities Package
Version: 2.6.5
FAANG-Level Production Code Standards

This package provides all common utilities for the MEDUSA trading system.
All modules should import from here using absolute imports.
"""

import os
import sys
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime

# --- ROOT PATH SETUP (SINGLE SOURCE OF TRUTH) ---
_MEDUSA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MEDUSA_ROOT not in sys.path:
    sys.path.insert(0, _MEDUSA_ROOT)

# --- PACKAGE METADATA ---
__version__ = "2.6.5"
__author__ = "MEDUSA Development Committee"
__release_date__ = "2025-12-12"
__faang_certified__ = True

# --- CONFIG RE-EXPORTS (SINGLE IMPORT SOURCE) ---
try:
    import medusa_ayar as config
    
    # Core Configuration
    SYSTEM_VERSION = config.SYSTEM_VERSION
    SYSTEM_ROOT = config.SYSTEM_ROOT
    
    # Database Configuration
    SERVER_NAME = config.SERVER_NAME
    DRIVER = config.DRIVER
    COLD_DB_NAME = config.COLD_DB_NAME
    HOT_DB_NAME = config.HOT_DB_NAME
    COLD_TABLE = config.COLD_TABLE
    
    # Trading Configuration
    ROW_LIMITS = config.ROW_LIMITS
    GAP_THRESHOLDS = config.GAP_THRESHOLDS
    ALLOWED_ROOTS = config.ALLOWED_ROOTS
    
    # Time Calibration
    TIME_OFFSET_SECONDS = config.TIME_OFFSET_SECONDS
    TIME_CALIBRATION_STATUS = config.TIME_CALIBRATION_STATUS
    TIME_CALIBRATION_CONFIG = config.TIME_CALIBRATION_CONFIG
    TIME_CALIBRATION_SYMBOLS = config.TIME_CALIBRATION_SYMBOLS
    
    # Core Functions
    get_connection_string = config.get_connection_string
    setup_logger = config.setup_logger
    get_time_offset = config.get_time_offset
    update_time_offset = config.update_time_offset
    mt5_to_local_time = config.mt5_to_local_time
    local_to_mt5_time = config.local_to_mt5_time
    bootstrap_system = config.bootstrap_system
    get_time_calibration_info = config.get_time_calibration_info
    is_info_yatirim_likely = config.is_info_yatirim_likely
    
except ImportError as e:
    logging.error(f"❌ Failed to import medusa_ayar: {e}")
    raise RuntimeError("MEDUSA configuration module not found. Check installation.")

# --- COMMON UTILITIES ---
class MedusaLogger:
    """Enhanced logging with structured context."""
    
    @staticmethod
    def get_logger(name: str, level: int = logging.INFO) -> logging.Logger:
        """
        Get a configured logger with MEDUSA standards.
        
        Args:
            name: Logger name (usually __name__)
            level: Logging level
        
        Returns:
            logging.Logger: Configured logger
        """
        logger = logging.getLogger(name)
        
        if not logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                '%(asctime)s | %(name)s | %(levelname)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(level)
            logger.propagate = False
        
        return logger

# --- VERSION VALIDATION ---
def validate_system_version() -> bool:
    """
    Validate all modules are compatible with current system version.
    
    Returns:
        bool: True if all versions compatible
    """
    expected_version = "2.6.5"
    if SYSTEM_VERSION != expected_version:
        logging.warning(
            f"⚠️ Version mismatch: config={SYSTEM_VERSION}, "
            f"expected={expected_version}"
        )
        return False
    return True

# --- PERFORMANCE METRICS ---
_PERFORMANCE_METRICS: Dict[str, List[float]] = {}

def track_performance(operation: str, duration_seconds: float) -> None:
    """
    Track operation performance for monitoring.
    
    Args:
        operation: Operation name (e.g., 'gap_repair', 'data_fetch')
        duration_seconds: Operation duration in seconds
    """
    if operation not in _PERFORMANCE_METRICS:
        _PERFORMANCE_METRICS[operation] = []
    
    _PERFORMANCE_METRICS[operation].append(duration_seconds)
    
    # Keep only last 1000 measurements
    if len(_PERFORMANCE_METRICS[operation]) > 1000:
        _PERFORMANCE_METRICS[operation] = _PERFORMANCE_METRICS[operation][-1000:]

def get_performance_report() -> Dict[str, Dict[str, float]]:
    """
    Generate performance statistics report.
    
    Returns:
        Dict: Performance metrics by operation
    """
    report = {}
    
    for operation, durations in _PERFORMANCE_METRICS.items():
        if durations:
            report[operation] = {
                "count": len(durations),
                "avg": sum(durations) / len(durations),
                "min": min(durations),
                "max": max(durations),
                "p95": sorted(durations)[int(len(durations) * 0.95)],
            }
    
    return report

# --- INITIALIZATION ---
def initialize_package() -> Dict[str, Any]:
    """
    Initialize utilities package and validate environment.
    
    Returns:
        Dict: Initialization status
    """
    logger = MedusaLogger.get_logger(__name__)
    
    status = {
        "timestamp": datetime.now().isoformat(),
        "package_version": __version__,
        "system_version": SYSTEM_VERSION,
        "status": "INITIALIZING",
        "checks": {}
    }
    
    # Check 1: Config compatibility
    status["checks"]["config_compatible"] = validate_system_version()
    
    # Check 2: Required directories
    required_dirs = ["debug_logs", "cache"]
    for dir_name in required_dirs:
        try:
            os.makedirs(dir_name, exist_ok=True)
            status["checks"][f"dir_{dir_name}"] = True
        except Exception as e:
            status["checks"][f"dir_{dir_name}"] = False
            logger.error(f"Failed to create directory {dir_name}: {e}")
    
    # Check 3: Import capability
    try:
        import pyodbc
        import pandas as pd
        import MetaTrader5 as mt5
        status["checks"]["imports"] = True
    except ImportError as e:
        status["checks"]["imports"] = False
        logger.error(f"Import failed: {e}")
    
    # Determine overall status
    if all(status["checks"].values()):
        status["status"] = "READY"
        logger.info(f"✅ MEDUSA Utilities v{__version__} initialized successfully")
    else:
        status["status"] = "DEGRADED"
        failed = [k for k, v in status["checks"].items() if not v]
        logger.warning(f"⚠️ MEDUSA Utilities initialized with issues: {failed}")
    
    return status

# Auto-initialize on import
_PACKAGE_STATUS = initialize_package()

# --- EXPORT LIST ---
__all__ = [
    # Configuration
    "SYSTEM_VERSION", "SYSTEM_ROOT",
    "SERVER_NAME", "DRIVER",
    "COLD_DB_NAME", "HOT_DB_NAME", "COLD_TABLE",
    "ROW_LIMITS", "GAP_THRESHOLDS", "ALLOWED_ROOTS",
    "TIME_OFFSET_SECONDS", "TIME_CALIBRATION_STATUS",
    "TIME_CALIBRATION_CONFIG", "TIME_CALIBRATION_SYMBOLS",
    
    # Functions
    "get_connection_string", "setup_logger",
    "get_time_offset", "update_time_offset",
    "mt5_to_local_time", "local_to_mt5_time",
    "bootstrap_system", "get_time_calibration_info",
    "is_info_yatirim_likely",
    
    # Utilities
    "MedusaLogger", "validate_system_version",
    "track_performance", "get_performance_report",
    "initialize_package",
    
    # Package Info
    "__version__", "__author__", "__release_date__",
    "__faang_certified__",
]