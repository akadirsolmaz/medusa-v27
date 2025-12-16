# tests/medusa_status_audit.py
"""
MEDUSA Project Status Audit & Architecture Review.
Executed by: Core Engineering Committee.
Standards: FAANG (Strict Typing, Pydantic, Clean Code).
"""

import sys
import os
import logging
import importlib.util
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Any, Type
from dataclasses import dataclass, field
from types import ModuleType

# Pydantic is required for strict data validation
try:
    from pydantic import BaseModel, Field, ValidationError, ConfigDict
except ImportError:
    print("CRITICAL: pydantic not installed. Run: pip install pydantic")
    sys.exit(1)

# --- Configuration & Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - [%(levelname)s] - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("MEDUSA_AUDIT")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

# --- Data Models (Architecture Specs) ---

class ComponentStatus(str, Enum):
    """Lifecycle status of a system component."""
    READY = "READY"
    MISSING = "MISSING"
    DEPRECATED = "DEPRECATED"
    PENDING_REVIEW = "PENDING_REVIEW"

class SystemComponent(BaseModel):
    """
    Defines a software component within the MEDUSA architecture.
    """
    model_config = ConfigDict(strict=True)

    name: str = Field(..., min_length=3)
    path: Path
    status: ComponentStatus
    critical: bool = True
    version: Optional[str] = None
    dependencies: List[str] = Field(default_factory=list)

class ArchitectureState(BaseModel):
    """
    Represents the current snapshot of the system architecture.
    """
    version: str
    components: Dict[str, SystemComponent]
    ready_for_signal_engine: bool = False

# --- Core Logic ---

class SystemAuditor:
    """
    Performs rigorous static analysis and state verification of the MEDUSA system.
    """

    def __init__(self, root_path: Path) -> None:
        self.root = root_path
        self.state = ArchitectureState(
            version="2.7.0",
            components={}
        )

    def _import_module_from_path(self, name: str, path: Path) -> Optional[ModuleType]:
        """Dynamically imports a module to check attributes securely."""
        try:
            if not path.exists():
                return None
            spec = importlib.util.spec_from_file_location(name, path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                sys.modules[name] = module
                spec.loader.exec_module(module)
                return module
            return None
        except Exception as e:
            logger.error(f"Failed to import {name}: {e}")
            return None

    def audit_configuration(self) -> None:
        """Validates the 'Constitution' (medusa_ayar.py)."""
        path = self.root / "medusa_ayar.py"
        module = self._import_module_from_path("medusa_ayar", path)
        
        status = ComponentStatus.MISSING
        version = None
        
        if module:
            if hasattr(module, "ALLOWED_ROOTS") and hasattr(module, "TIME_OFFSET_SECONDS"):
                status = ComponentStatus.READY
                version = getattr(module, "SYSTEM_VERSION", "Unknown")
            else:
                logger.error("medusa_ayar.py missing critical constants.")
        
        self.state.components["CONFIG"] = SystemComponent(
            name="medusa_ayar",
            path=path,
            status=status,
            version=version
        )

    def audit_time_system(self) -> None:
        """Validates the Time Calibration subsystem."""
        path = self.root / "utils" / "EnhancedDynamicTimeCalibrator.py"
        status = ComponentStatus.READY if path.exists() else ComponentStatus.MISSING
        
        self.state.components["TIME_ENGINE"] = SystemComponent(
            name="EnhancedTimeCalibrator",
            path=path,
            status=status,
            dependencies=["medusa_ayar"]
        )

    def audit_pair_finder(self) -> None:
        """Validates the Pair Finder (Market Scanner)."""
        path = self.root / "core" / "pair_finder.py"
        status = ComponentStatus.READY if path.exists() else ComponentStatus.MISSING
        
        self.state.components["PAIR_FINDER"] = SystemComponent(
            name="HyperPairFinder",
            path=path,
            status=status,
            dependencies=["medusa_ayar", "MT5"]
        )

    def audit_signal_engine_readiness(self) -> None:
        """Checks if prerequisites for Signal Engine are met."""
        config_ready = self.state.components.get("CONFIG", {}).status == ComponentStatus.READY
        time_ready = self.state.components.get("TIME_ENGINE", {}).status == ComponentStatus.READY
        finder_ready = self.state.components.get("PAIR_FINDER", {}).status == ComponentStatus.READY
        
        self.state.ready_for_signal_engine = config_ready and time_ready and finder_ready

    def generate_report(self) -> None:
        """Outputs the audit findings in a structured format."""
        logger.info("=" * 60)
        logger.info(f"MEDUSA ARCHITECTURE AUDIT (v{self.state.version})")
        logger.info("=" * 60)
        
        for key, comp in self.state.components.items():
            icon = "✅" if comp.status == ComponentStatus.READY else "❌"
            v_str = f"(v{comp.version})" if comp.version else ""
            logger.info(f"{icon} {key:<15}: {comp.status.value:<10} {v_str}")
            if comp.status != ComponentStatus.READY:
                logger.warning(f"   📍 Expected at: {comp.path}")

        logger.info("-" * 60)
        
        if self.state.ready_for_signal_engine:
            logger.info("🚀 SYSTEM STATUS: GREEN")
            logger.info("   Next Step: Implement 'core/signal_engine.py'")
            logger.info("   Required Logic: M1 (Exec) + M5 (Z-Score) + M15 (Trend)")
        else:
            logger.error("🛑 SYSTEM STATUS: RED - Fix missing components before proceeding.")
        
        logger.info("=" * 60)

# --- Execution ---

if __name__ == "__main__":
    auditor = SystemAuditor(PROJECT_ROOT)
    auditor.audit_configuration()
    auditor.audit_time_system()
    auditor.audit_pair_finder()
    auditor.audit_signal_engine_readiness()
    auditor.generate_report()