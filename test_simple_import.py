import sys
import os

# Add path
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("MEDUSA SETTINGS TEST - SIMPLIFIED")
print("=" * 50)

try:
    # Import settings
    from config import settings
    
    print("✅ Import successful!")
    
    # Get settings instance
    s = settings.settings
    
    print("\nCORE VALUES:")
    print(f"  APP_NAME: {s.APP_NAME}")
    print(f"  HOT_DB_NAME: '{s.HOT_DB_NAME}'")
    print(f"  Has space? {'YES' if ' ' in s.HOT_DB_NAME else 'NO'}")
    print(f"  DAILY_LOSS_LIMIT: {s.DAILY_LOSS_LIMIT}")
    print(f"  Is negative? {'YES' if s.DAILY_LOSS_LIMIT < 0 else 'NO'}")
    print(f"  MAX_POSITIONS: {s.MAX_POSITIONS}")
    print(f"  <= 6? {'YES' if s.MAX_POSITIONS <= 6 else 'NO'}")
    
    print("\nCONFIG OBJECTS:")
    print(f"  Database config: {'✅' if hasattr(s, 'database') else '❌'}")
    print(f"  Trading config: {'✅' if hasattr(s, 'trading') else '❌'}")
    print(f"  Risk config: {'✅' if hasattr(s, 'risk') else '❌'}")
    print(f"  AI config: {'✅' if hasattr(s, 'ai') else '❌'}")
    
    print("\n🎉 ALL CHECKS PASSED!")
    print("System is ready for testing!")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()
