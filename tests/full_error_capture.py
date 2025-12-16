import sys
sys.path.insert(0, r'C:\Projects\MEDUSA\src')

print("FULL ERROR CAPTURE")
print("=" * 60)

# Import the test module
import importlib.util
spec = importlib.util.spec_from_file_location("test_config", r'C:\Projects\MEDUSA\tests\test_configuration.py')
test_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(test_module)

# Find ALL test functions with "env" in name
test_functions = []
for attr_name in dir(test_module):
    if "env" in attr_name.lower() and callable(getattr(test_module, attr_name)):
        test_functions.append((attr_name, getattr(test_module, attr_name)))

print(f"Found {len(test_functions)} environment test functions:")
for name, func in test_functions:
    print(f"  - {name}")

print()
print("=" * 60)
print("RUNNING EACH TEST WITH FULL TRACEBACK")
print("=" * 60)

for i, (name, func) in enumerate(test_functions, 1):
    print(f"\n{i}. Running {name}...")
    try:
        func()
        print(f"   ✅ {name} PASSED")
    except AssertionError as e:
        print(f"   ❌ {name} ASSERTION ERROR: {e}")
        import traceback
        print("   Traceback:")
        tb_lines = traceback.format_exc().split('\n')
        for line in tb_lines[:10]:  # First 10 lines of traceback
            if line.strip():
                print(f"     {line}")
    except Exception as e:
        print(f"   ⚠️  {name} OTHER ERROR: {e}")
        import traceback
        traceback.print_exc()
