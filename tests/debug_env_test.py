import sys
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("DEBUG: Config Env Override Test")
print("=" * 50)

import os

# Save original values
original_env = os.environ.get('MEDUSA_ENV', '')
original_log_level = os.environ.get('MEDUSA_LOG_LEVEL', '')

print(f"Original MEDUSA_ENV: '{original_env}'")
print(f"Original MEDUSA_LOG_LEVEL: '{original_log_level}'")

try:
    # Set test environment variables
    os.environ['MEDUSA_ENV'] = 'testing'
    os.environ['MEDUSA_LOG_LEVEL'] = 'DEBUG'
    os.environ['TRADING_ENABLED'] = 'false'
    
    print(f"Set MEDUSA_ENV to: '{os.environ['MEDUSA_ENV']}'")
    print(f"Set MEDUSA_LOG_LEVEL to: '{os.environ['MEDUSA_LOG_LEVEL']}'")
    print(f"Set TRADING_ENABLED to: '{os.environ['TRADING_ENABLED']}'")
    
    # Reset singleton
    from config.settings import MedusaSettings
    print(f"Before reset - _instance: {MedusaSettings._instance}")
    print(f"Before reset - _initialized: {MedusaSettings._initialized}")
    
    MedusaSettings._instance = None
    MedusaSettings._initialized = False
    
    print(f"After reset - _instance: {MedusaSettings._instance}")
    print(f"After reset - _initialized: {MedusaSettings._initialized}")
    
    # Get fresh instance
    from config.settings import get_settings
    test_settings = get_settings()
    
    print()
    print("TEST SETTINGS VALUES:")
    print(f"  ENV: '{test_settings.ENV}'")
    print(f"  LOG_LEVEL: '{test_settings.LOG_LEVEL}'")
    print(f"  TRADING_ENABLED: {test_settings.TRADING_ENABLED}")
    
    # Check expectations
    print()
    print("EXPECTED vs ACTUAL:")
    print(f"  ENV: expected 'testing', actual '{test_settings.ENV}'")
    print(f"  LOG_LEVEL: expected 'DEBUG', actual '{test_settings.LOG_LEVEL}'")
    print(f"  TRADING_ENABLED: expected False, actual {test_settings.TRADING_ENABLED}")
    
    if test_settings.ENV != 'testing':
        print("❌ ENV mismatch - checking why...")
        print(f"   os.getenv('MEDUSA_ENV'): '{os.getenv('MEDUSA_ENV')}'")
        print(f"   test_settings.ENV source: from constructor")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
    
finally:
    # Cleanup
    if original_env:
        os.environ['MEDUSA_ENV'] = original_env
    else:
        os.environ.pop('MEDUSA_ENV', None)
        
    if original_log_level:
        os.environ['MEDUSA_LOG_LEVEL'] = original_log_level
    else:
        os.environ.pop('MEDUSA_LOG_LEVEL', None)
        
    os.environ.pop('TRADING_ENABLED', None)
    
    # Reset
    from config.settings import MedusaSettings
    MedusaSettings._instance = None
    MedusaSettings._initialized = False
