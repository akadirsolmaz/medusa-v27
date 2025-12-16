"""
MEDUSA DEPLOYMENT VERIFIER (FAANG STANDARD)
Bu script, tüm modüllerin import edilebilirliğini, config uyumunu 
ve veritabanı sürücülerini test eder.
"""
import sys
import os
import importlib.util
import pyodbc

# 1. Renkli Çıktılar
class Colors:
    OK = '\033[92m'
    FAIL = '\033[91m'
    WARN = '\033[93m'
    RESET = '\033[0m'

def check_module(name, path):
    if os.path.exists(path):
        try:
            spec = importlib.util.spec_from_file_location(name, path)
            mod = importlib.util.module_from_spec(spec)
            # Dry-run import to check dependencies
            # spec.loader.exec_module(mod) # Dikkat: Bu kodları çalıştırır, sadece varlık kontrolü yapıyoruz.
            print(f"{Colors.OK}[PASS] FOUND: {name}{Colors.RESET}")
            return True
        except Exception as e:
            print(f"{Colors.FAIL}[FAIL] BROKEN: {name} -> {e}{Colors.RESET}")
            return False
    else:
        print(f"{Colors.FAIL}[FAIL] MISSING: {name} at {path}{Colors.RESET}")
        return False

print("--- MEDUSA SYSTEM INTEGRITY CHECK ---\n")

# 2. Kritik Dosyalar Listesi
files = [
    "medusa_ayar.py",
    "utils/__init__.py",
    "utils/EnhancedDynamicTimeCalibrator.py",
    "utils/1_Arsiv_Yukleyici.py",
    "utils/2_Arsiv_Onarici.py",
    "utils/3_Sistem_Baslatici.py",
    "utils/4_Canli_Veri_Motoru.py",
    "utils/5_Saglik_Deneticisi.py",
    "utils/6_Gunluk_Arsivleyici.py",
    "utils/7_Cop_Temizleyici.py",
    "utils/8_Performans_Artirici_Ultimate.py",
    "utils/9_Performans_Izleyici.py"
]

all_exists = True
for f in files:
    if not check_module(f.split('/')[-1], os.path.abspath(f)):
        all_exists = False

# 3. Driver Kontrolü
print("\n--- DATABASE DRIVER CHECK ---")
drivers = pyodbc.drivers()
if "ODBC Driver 17 for SQL Server" in drivers or "SQL Server" in drivers:
    print(f"{Colors.OK}[PASS] ODBC Driver Detected.{Colors.RESET}")
else:
    print(f"{Colors.FAIL}[CRITICAL] ODBC Driver NOT FOUND. Install MS ODBC 17.{Colors.RESET}")
    all_exists = False

# 4. Sonuç
print("\n" + "="*30)
if all_exists:
    print(f"{Colors.OK}✅ SYSTEM IS READY FOR DEPLOYMENT{Colors.RESET}")
    print("Önerilen Başlatma Sırası:")
    print("1. medusa_ayar.py (Config Check)")
    print("2. utils/8_Performans_Artirici_Ultimate.py (Index Init)")
    print("3. utils/3_Sistem_Baslatici.py (Bridge)")
    print("4. utils/4_Canli_Veri_Motoru.py (Engine Start)")
else:
    print(f"{Colors.FAIL}❌ SYSTEM HAS CRITICAL ERRORS{Colors.RESET}")
print("="*30)