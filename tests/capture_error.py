import sys
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("Capturing exact error from Config Env Override test...")
print("=" * 60)

try:
    # Run the exact test function to see error
    import test_configuration
    
    # Find the test function
    test_func = None
    for attr_name in dir(test_configuration):
        if "env_override" in attr_name.lower() and callable(getattr(test_configuration, attr_name)):
            test_func = getattr(test_configuration, attr_name)
            print(f"Found test function: {attr_name}")
            break
    
    if test_func:
        print("\nExecuting test function...")
        test_func()
    else:
        print("❌ Could not find test function")
        
except AssertionError as e:
    print(f"\n❌ ASSERTION ERROR: {e}")
    
except Exception as e:
    print(f"\n❌ EXCEPTION: {e}")
    import traceback
    traceback.print_exc()
