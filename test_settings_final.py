import os
import sys

# Add the src directory to Python's path
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("MEDUSA SETTINGS TEST")
print("=" * 40)

try:
    # Try to import the config.settings module
    from config import settings
    
    print("✅ Import successful!")
    
    # Access the global settings instance
    if hasattr(settings, 'settings'):
        s = settings.settings
        print(f"✅ Settings instance found: {s}")
        
        print("\nCORE VALUES:")
        print(f"  APP_NAME: {s.APP_NAME}")
        print(f"  HOT_DB_NAME: '{s.HOT_DB_NAME}'")
        print(f"  Has space? {'YES' if ' ' in s.HOT_DB_NAME else 'NO'}")
        print(f"  DAILY_LOSS_LIMIT: {s.DAILY_LOSS_LIMIT}")
        print(f"  Is negative? {'YES' if s.DAILY_LOSS_LIMIT < 0 else 'NO'}")
        
        print("\n🎉 All basic checks passed!")
    else:
        print("⚠️  No 'settings' attribute found in the module.")
        
except ImportError as e:
    print(f"❌ Import failed: {e}")
    print("\nDebug info:")
    config_path = r'C:\Projects\MEDUSA\src\config'
    if os.path.exists(config_path):
        print(f"config directory exists: {config_path}")
        print("Files in config directory:")
        for f in os.listdir(config_path):
            print(f"  - {f}")
    else:
        print(f"❌ config directory not found at: {config_path}")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
    import traceback
    traceback.print_exc()
