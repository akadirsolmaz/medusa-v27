import sys
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

try:
    from config.settings import settings
    
    print("✅ Settings loaded successfully!")
    print()
    print("VALIDATION:")
    print(f"  1. APP_NAME: {settings.APP_NAME}")
    print(f"  2. HOT_DB_NAME: '{settings.HOT_DB_NAME}'")
    print(f"  3. DAILY_LOSS_LIMIT: {settings.DAILY_LOSS_LIMIT}")
    print(f"  4. MAX_POSITIONS: {settings.MAX_POSITIONS}")
    print()
    print("CONFIG OBJECTS:")
    print(f"  Database: {type(settings.database).__name__}")
    print(f"  Trading: {type(settings.trading).__name__}")
    print(f"  Risk: {type(settings.risk).__name__}")
    print(f"  AI: {type(settings.ai).__name__}")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
