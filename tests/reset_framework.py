import sys
import os

# Clean test framework cache
test_modules = ['faang_test_framework', 'test_configuration', 'test_core']
for mod in test_modules:
    for key in list(sys.modules.keys()):
        if mod in key:
            del sys.modules[key]

print("✅ Test framework cache cleared")
