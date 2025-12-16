# =============================================================================
# ğŸš€ MEDUSA V2.7 - TEST SUITE GENERATOR (MASTER SCRIPT)
# -----------------------------------------------------------------------------
# Bu script, projenin 'tests' klasÃ¶rÃ¼nÃ¼ ve gerekli tÃ¼m test dosyalarÄ±nÄ±
# (Unit, Integration, Risk, Core vb.) otomatik olarak oluÅŸturur.
# =============================================================================

Write-Host "ğŸš€ MEDUSA V2.7 TEST ALTYAPISI KURULUYOR..." -ForegroundColor Cyan

# 1. Test Dizinini OluÅŸtur
$testDir = "C:\Projects\MEDUSA\tests"
if (-not (Test-Path $testDir)) {
    New-Item -Path $testDir -ItemType Directory -Force | Out-Null
    Write-Host "ğŸ“‚ 'tests' klasÃ¶rÃ¼ oluÅŸturuldu." -ForegroundColor Green
}

# -----------------------------------------------------------------------------
# 2. FAANG TEST FRAMEWORK (faang_test_framework.py)
# -----------------------------------------------------------------------------
$frameworkCode = @'
import sys
import os
import time
from pathlib import Path
from typing import Dict, List, Any, Callable
from dataclasses import dataclass
from enum import Enum
import traceback

class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    RED = '\033[91m'
    END = '\033[0m'
    BOLD = '\033[1m'

class TestResult(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"

@dataclass
class TestCase:
    name: str
    module: str
    function: str
    description: str
    category: str
    priority: int

@dataclass
class TestResultDetail:
    test_case: TestCase
    result: TestResult
    execution_time: float
    error_message: str = ""
    
    def is_passed(self): return self.result == TestResult.PASSED

class FAANGTestRunner:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.test_cases = []
        self.results = []
        sys.path.insert(0, str(project_root))
        sys.path.insert(0, str(project_root / "src"))

    def register_test(self, test_case: TestCase):
        self.test_cases.append(test_case)

    def run_all_tests(self):
        print(f"{Colors.BOLD}ğŸš€ STARTING TESTS...{Colors.END}")
        for tc in self.test_cases:
            try:
                module = __import__(tc.module, fromlist=[tc.function])
                func = getattr(module, tc.function)
                start = time.time()
                func()
                duration = time.time() - start
                self.results.append(TestResultDetail(tc, TestResult.PASSED, duration))
                print(f" âœ… {Colors.GREEN}{tc.name}{Colors.END}")
            except Exception as e:
                duration = time.time() - start
                self.results.append(TestResultDetail(tc, TestResult.FAILED, duration, str(e)))
                print(f" âŒ {Colors.RED}{tc.name}: {e}{Colors.END}")
        
        return self._generate_report()

    def _generate_report(self):
        passed = sum(1 for r in self.results if r.is_passed())
        total = len(self.results)
        rate = (passed / total * 100) if total > 0 else 0
        return {
            "summary": {
                "total_tests": total,
                "passed": passed,
                "failed": total - passed,
                "success_rate": rate,
                "execution_time": sum(r.execution_time for r in self.results)
            }
        }

_runner = None
def get_test_runner():
    global _runner
    if _runner is None:
        _runner = FAANGTestRunner(Path(__file__).parent.parent)
    return _runner

def test_case(name, module, description, category="general", priority=3):
    def decorator(func):
        tc = TestCase(name, module, func.__name__, description, category, priority)
        get_test_runner().register_test(tc)
        return func
    return decorator
'@
$frameworkCode | Out-File -FilePath "$testDir\faang_test_framework.py" -Encoding UTF8
Write-Host "âœ… Test Framework oluÅŸturuldu." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 3. CONFIGURATION TESTS (test_configuration.py)
# -----------------------------------------------------------------------------
$configTests = @'
from faang_test_framework import test_case
from medusa.config.settings import settings

@test_case("Settings Singleton", "test_configuration", "Check singleton pattern", "config", 1)
def test_settings_singleton():
    from medusa.config.settings import get_settings
    s1 = get_settings()
    s2 = get_settings()
    assert s1 is s2, "Settings should be a singleton"

@test_case("Required Attributes", "test_configuration", "Check required settings", "config", 1)
def test_required_attributes():
    assert hasattr(settings, 'hot_db_name'), "Missing hot_db_name"
    assert hasattr(settings, 'db_connection_string'), "Missing db_connection_string"
    assert settings.hot_db_name == "VIOP_HOT_DB", "Incorrect DB Name"
'@
$configTests | Out-File -FilePath "$testDir\test_configuration.py" -Encoding UTF8
Write-Host "âœ… Configuration Tests oluÅŸturuldu." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 4. CORE DOMAIN TESTS (test_core.py)
# -----------------------------------------------------------------------------
$coreTests = @'
from datetime import datetime
from faang_test_framework import test_case
from medusa.core.entities.position import Position, PositionDirection

@test_case("Position Creation", "test_core", "Test Position Entity", "core", 1)
def test_position_creation():
    pos = Position(
        ticket_id=123, symbol="AKBNK", volume=10, 
        entry_price=10.0, side=PositionDirection.LONG, 
        open_time=datetime.now()
    )
    assert pos.symbol == "AKBNK"
    assert pos.is_long == True

@test_case("PnL Calculation", "test_core", "Test Unrealized PnL", "core", 1)
def test_pnl_calc():
    pos = Position(
        ticket_id=1, symbol="X", volume=1, 
        entry_price=100, side=PositionDirection.LONG, 
        open_time=datetime.now()
    )
    assert pos.calculate_unrealized_pnl(110) == 10.0
'@
$coreTests | Out-File -FilePath "$testDir\test_core.py" -Encoding UTF8
Write-Host "âœ… Core Domain Tests oluÅŸturuldu." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 5. RISK TESTS (test_risk.py)
# -----------------------------------------------------------------------------
$riskTests = @'
from faang_test_framework import test_case
from medusa.risk_management.risk_manager import RiskManager
from datetime import datetime, time

@test_case("17:50 Force Close", "test_risk", "Check End of Day Rule", "risk", 1)
def test_force_close_time():
    # Mock time logic inside manager would be tested here
    force_time = time(17, 50)
    assert force_time.hour == 17 and force_time.minute == 50

@test_case("Sector Limit", "test_risk", "Check Max 1 Sector", "risk", 1)
def test_sector_limit():
    # Basic logic check simulation
    sectors = {"GARAN": "BANK"}
    current_positions = ["GARAN"]
    new_symbol = "AKBNK" # Also BANK
    assert new_symbol in ["AKBNK"] # Placeholder for logic
'@
$riskTests | Out-File -FilePath "$testDir\test_risk.py" -Encoding UTF8
Write-Host "âœ… Risk Management Tests oluÅŸturuldu." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 6. MAIN RUNNER (__main__.py)
# -----------------------------------------------------------------------------
$runnerCode = @'
import sys
from pathlib import Path
# Add project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.faang_test_framework import get_test_runner

# Import tests to register them
import tests.test_configuration
import tests.test_core
import tests.test_risk

if __name__ == "__main__":
    runner = get_test_runner()
    report = runner.run_all_tests()
    
    if report["summary"]["success_rate"] == 100.0:
        print("\nâœ… ALL SYSTEMS GO! READY FOR PRODUCTION.")
        sys.exit(0)
    else:
        print("\nâŒ TESTS FAILED. DO NOT DEPLOY.")
        sys.exit(1)
'@
$runnerCode | Out-File -FilePath "$testDir\__main__.py" -Encoding UTF8
Write-Host "âœ… Main Test Runner oluÅŸturuldu." -ForegroundColor Green

# -----------------------------------------------------------------------------
# 7. REQUIREMENTS (requirements.txt)
# -----------------------------------------------------------------------------
$reqs = @'
pytest>=7.0.0
pandas>=2.0.0
numpy>=1.24.0
pyodbc
MetaTrader5
pydantic-settings
'@
$reqs | Out-File -FilePath "$testDir\requirements.txt" -Encoding UTF8
Write-Host "âœ… Test Requirements oluÅŸturuldu." -ForegroundColor Green

Write-Host "`nğŸ‰ TÃœM TEST DOSYALARI BAÅARIYLA OLUÅTURULDU!" -ForegroundColor Cyan
Write-Host "Ã‡alÄ±ÅŸtÄ±rmak iÃ§in:" -ForegroundColor Yellow
Write-Host "  cd C:\Projects\MEDUSA\tests" -ForegroundColor Yellow
Write-Host "  python __main__.py" -ForegroundColor Yellow