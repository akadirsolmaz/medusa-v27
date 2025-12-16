import sys
import os
from pathlib import Path

# Setup paths
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))
sys.path.insert(0, str(project_root))

print("=" * 70)
print("MEDUSA V2.7 - COMPREHENSIVE TEST SUITE")
print("=" * 70)

# Import and run configuration tests
print("\n[1/2] CONFIGURATION TESTS (43 tests)")
print("-" * 50)

try:
    # Clear any existing test runner
    if 'runner' in locals():
        del runner
    
    from tests.faang_test_framework import get_test_runner
    runner = get_test_runner()
    runner.test_cases.clear()  # Start fresh
    
    # Import tests (this should register them)
    import tests.test_configuration
    
    print(f"📊 Registered: {len(runner.test_cases)} tests")
    
    if len(runner.test_cases) > 0:
        # Run tests
        report = runner.run_all_tests()
        config_passed = report["summary"]["passed"]
        config_total = report["summary"]["total_tests"]
        print(f"✅ Configuration: {config_passed}/{config_total} passed")
        
        if config_passed == config_total:
            print("🎉 All configuration tests passed!")
        else:
            print(f"⚠️ {config_total - config_passed} configuration tests failed")
    else:
        print("❌ No configuration tests registered!")
        
except Exception as e:
    print(f"❌ Configuration tests error: {e}")
    import traceback
    traceback.print_exc()

# Import and run core tests  
print("\n[2/2] CORE DOMAIN TESTS (15 tests)")
print("-" * 50)

try:
    # Get fresh runner for core tests
    from tests.faang_test_framework import get_test_runner
    runner = get_test_runner()
    runner.test_cases.clear()  # Start fresh
    
    # Import tests
    import tests.test_core
    
    print(f"📊 Registered: {len(runner.test_cases)} tests")
    
    if len(runner.test_cases) > 0:
        # Run tests
        report = runner.run_all_tests()
        core_passed = report["summary"]["passed"]
        core_total = report["summary"]["total_tests"]
        print(f"✅ Core Domain: {core_passed}/{core_total} passed")
        
        if core_passed == core_total:
            print("🎉 All core tests passed!")
        else:
            print(f"⚠️ {core_total - core_passed} core tests failed")
    else:
        print("❌ No core tests registered!")
        
except Exception as e:
    print(f"❌ Core tests error: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 70)
print("TESTING COMPLETE")
print("=" * 70)
print("Expected: 58 tests (43 config + 15 core)")
print("\n💡 If tests show 0 registered, the decorator may need fixing.")
print("💡 Check that @test_case decorator properly registers tests.")
