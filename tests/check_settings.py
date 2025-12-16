import sys
import os

# Add path
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("=== MEDUSA SETTINGS TEST ===")
print("=" * 40)

try:
    # Import settings
    from medusa.config.settings import settings
    
    print("✅ Settings imported successfully")
    print()
    
    print("CORE SETTINGS:")
    print(f"  APP_NAME: {settings.APP_NAME}")
    print(f"  VERSION: {settings.VERSION}")
    print(f"  ENV: {settings.ENV}")
    print(f"  MAX_POSITIONS: {settings.MAX_POSITIONS}")
    print(f"  DAILY_LOSS_LIMIT: {settings.DAILY_LOSS_LIMIT}")
    print()
    
    print("DATABASE SETTINGS:")
    print(f"  HOT_DB_NAME: '{settings.HOT_DB_NAME}'")
    print(f"  Has space? {'YES' if ' ' in settings.HOT_DB_NAME else 'NO'}")
    print(f"  Expected: 'VIOP_HOT_DB'")
    print(f"  Match? {'YES' if settings.HOT_DB_NAME == 'VIOP_HOT_DB' else 'NO'}")
    print()
    
    print("VALIDATION TESTS:")
    
    tests = []
    
    # Test 1: DAILY_LOSS_LIMIT negative
    test1 = settings.DAILY_LOSS_LIMIT < 0
    tests.append(("DAILY_LOSS_LIMIT negative", test1))
    print(f"  Test 1: DAILY_LOSS_LIMIT = {settings.DAILY_LOSS_LIMIT}")
    print(f"          Is negative? {'✅ PASS' if test1 else '❌ FAIL'}")
    
    # Test 2: MAX_POSITIONS <= 6
    test2 = settings.MAX_POSITIONS <= 6
    tests.append(("MAX_POSITIONS <= 6", test2))
    print(f"  Test 2: MAX_POSITIONS = {settings.MAX_POSITIONS}")
    print(f"          <= 6? {'✅ PASS' if test2 else '❌ FAIL'}")
    
    # Test 3: DB name has space
    test3 = ' ' in settings.HOT_DB_NAME
    tests.append(("DB name has space", test3))
    print(f"  Test 3: HOT_DB_NAME = '{settings.HOT_DB_NAME}'")
    print(f"          Has space? {'✅ PASS' if test3 else '❌ FAIL'}")
    
    # Test 4: DB name matches Document
    test4 = settings.HOT_DB_NAME == 'VIOP_HOT_DB'
    tests.append(("DB name matches Document", test4))
    print(f"  Test 4: Expected 'VIOP_HOT_DB'")
    print(f"          Match? {'✅ PASS' if test4 else '❌ FAIL'}")
    
    print()
    print("=" * 40)
    
    passed = sum(1 for _, result in tests if result)
    total = len(tests)
    
    print(f"RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED!")
        print("System is ready for deployment.")
    else:
        print("⚠️  SOME TESTS FAILED")
        for test_name, result in tests:
            if not result:
                print(f"  ❌ {test_name}")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Check if settings.py exists at src/config/settings.py")
    
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    import traceback
    traceback.print_exc()
