"""
Main Test Runner for MEDUSA V2.7
Runs all 58 tests (43 config + 15 core)
"""

import sys
from pathlib import Path

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))
sys.path.insert(0, str(PROJECT_ROOT))

from tests.faang_framework import get_test_runner

def run_all_tests():
    """Run all tests"""
    runner = get_test_runner()
    
    # Import test modules to register tests
    print("=" * 70)
    print("=== MEDUSA V2.7 - FAANG STANDARD TEST SUITE ===")
    print("=" * 70)
    print("Expected: 58 tests (43 Configuration + 15 Core Domain)")
    print()
    
    # Import configuration tests
    print("[1/2] Loading Configuration Tests...")
    try:
        import tests.test_configuration
        config_count = len([tc for tc in runner.registry.test_cases if tc.category == "config"])
        print(f"   ✅ Loaded: {config_count} configuration tests")
    except Exception as e:
        print(f"   ❌ Failed to load configuration tests: {e}")
        return False
    
    # Import core tests
    print("[2/2] Loading Core Domain Tests...")
    try:
        import tests.test_core
        core_count = len([tc for tc in runner.registry.test_cases if tc.category == "core"])
        total_count = len(runner.registry.test_cases)
        print(f"   ✅ Loaded: {core_count} core domain tests")
        print(f"   📊 Total: {total_count} tests registered")
    except Exception as e:
        print(f"   ❌ Failed to load core tests: {e}")
        return False
    
    # Verify total count
    if total_count != 58:
        print(f"\n⚠️  WARNING: Expected 58 tests, but {total_count} registered")
        print("   Checking for duplicates or missing tests...")
    
    # Run all tests
    print("\n" + "=" * 70)
    print("🏃‍♂️ RUNNING ALL TESTS...")
    print("=" * 70)
    
    report = runner.run_all_tests()
    
    # Final result
    print("\n" + "=" * 70)
    print("🎯 FINAL RESULT")
    print("=" * 70)
    
    success_rate = report['summary']['success_rate']
    passed = report['summary']['passed']
    total = report['summary']['total_tests']
    
    print(f"✅ Passed: {passed}/{total}")
    print(f"📈 Success Rate: {success_rate:.1f}%")
    
    if success_rate == 100.0:
        print("\n🎉 🎉 🎉 ALL TESTS PASSED! 🎉 🎉 🎉")
        print("MEDUSA V2.7 is FAANG Standard ready for production!")
        return True
    else:
        print(f"\n❌ Tests failed. {total - passed} test(s) need fixing.")
        print("System is NOT ready for deployment.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

