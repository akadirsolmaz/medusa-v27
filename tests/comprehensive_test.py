# comprehensive_test.py
import sys
import os
from pathlib import Path

print("MEDUSA COMPREHENSIVE POST-REORGANIZATION TEST")
print("="*70)

root = Path(r"C:\Projects\MEDUSA")

# Test 1: Yeni yapının varlığı
print("\n1. CHECKING NEW STRUCTURE:")
print("-"*40)

new_dirs = [
    ("src", "Main source directory"),
    ("src/infrastructure/database/legacy", "Legacy database"),
    ("src/config/legacy", "Legacy config"),
    ("src/scripts/database", "Database scripts"),
    ("legacy/GMN_V27_System_Backup", "Legacy backup"),
    ("data", "Data directory"),
    ("tests", "Tests directory"),
    ("docs", "Documentation"),
]

all_dirs_ok = True
for dir_path, desc in new_dirs:
    full_path = root / dir_path
    if full_path.exists():
        file_count = len(list(full_path.rglob("*"))) if full_path.is_dir() else 1
        print(f"✅ {desc:30} -> {dir_path} ({file_count} items)")
    else:
        print(f"❌ {desc:30} -> {dir_path} (MISSING!)")
        all_dirs_ok = False

# Test 2: Kritik dosyalar
print("\n2. CHECKING CRITICAL FILES:")
print("-"*40)

critical_files = [
    ("src/config/legacy/medusa_ayar.py", "Legacy config file"),
    ("src/scripts/database/db_schema_analyzer.py", "DB analyzer"),
    ("requirements.txt", "Dependencies"),
    (".env.example", "Environment template"),
]

all_files_ok = True
for file_path, desc in critical_files:
    full_path = root / file_path
    if full_path.exists():
        size_kb = full_path.stat().st_size / 1024
        print(f"✅ {desc:30} -> {file_path} ({size_kb:.1f} KB)")
    else:
        print(f"❌ {desc:30} -> {file_path} (MISSING!)")
        all_files_ok = False

# Test 3: Import testleri
print("\n3. TESTING IMPORTS:")
print("-"*40)

import_test_cases = [
    ("src.config.legacy.medusa_ayar", "Legacy config import"),
    ("src.scripts.database.db_schema_analyzer", "DB analyzer import"),
]

all_imports_ok = True
for module, desc in import_test_cases:
    try:
        __import__(module)
        print(f"✅ {desc:30} -> SUCCESS")
    except ImportError as e:
        print(f"❌ {desc:30} -> FAILED: {e}")
        all_imports_ok = False

# Test 4: Eski yapının olmaması gereken yerler
print("\n4. CHECKING OLD STRUCTURE (should be gone or moved):")
print("-"*40)

old_paths = [
    ("GMN_V27_System/database", "Old database - should be in src"),
    ("GMN_V27_System/config", "Old config - should be in src"),
    ("GMN_V27_System/medusa_ayar.py", "Old main config - should be moved"),
]

for old_path, desc in old_paths:
    full_path = root / old_path
    if full_path.exists():
        # Check if it's a backup or actual old structure
        if "backup" in str(full_path).lower():
            print(f"⚠️  {desc:30} -> {old_path} (BACKUP - OK)")
        else:
            print(f"⚠️  {desc:30} -> {old_path} (STILL EXISTS - consider removing)")
    else:
        print(f"✅ {desc:30} -> {old_path} (removed/moved)")

# Test 5: Path testleri
print("\n5. TESTING PATHS:")
print("-"*40)

# Test fixed paths
test_script = root / "GMN_27" / "utils" / "2_Arsiv_Onarici.py"
if test_script.exists():
    with open(test_script, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if "C:/Projects/MEDUSA/src" in content:
        print("✅ GMN_27 utils script path fixed")
    else:
        print("❌ GMN_27 utils script still has old path")

# Test integration_test.py
integration_test = root / "integration_test.py"
if integration_test.exists():
    with open(integration_test, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if 'src" / "config" / "legacy" / "medusa_ayar.py' in content:
        print("✅ Integration test path fixed")
    else:
        print("❌ Integration test still has old path")

print("\n" + "="*70)
print("TEST SUMMARY:")

if all_dirs_ok and all_files_ok and all_imports_ok:
    print("🎉 EXCELLENT! All tests passed!")
    print("The reorganization was completely successful!")
    
    print("\n✅ NEW STRUCTURE:")
    print("  src/                    - Clean Architecture implementation")
    print("  src/infrastructure/     - Technical details")
    print("  src/config/legacy/      - Legacy configuration")
    print("  src/scripts/database/   - Database utilities")
    print("  legacy/                 - Backup of old structure")
    print("  data/, tests/, docs/    - Supporting directories")
    
    print("\n🚀 NEXT STEPS:")
    print("  1. Remove old GMN_V27_System directory (after verification)")
    print("  2. Update .gitignore for new structure")
    print("  3. Commit changes to Git")
    print("  4. Update any documentation")
    
else:
    print("⚠️  Some tests failed. Review the issues above.")

print("="*70)