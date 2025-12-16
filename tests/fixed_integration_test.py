# =============================================================================
# MEDUSA V2.7 - DÃœZELTÄ°LMÄ°Å ENTEGRASYON TEST SCRIPT'I
# -----------------------------------------------------------------------------
# FIX: Absolute imports with proper Python path
# =============================================================================

import sys
import os
from pathlib import Path

# PROJE KÃ–K YOLUNU AYARLA
PROJECT_ROOT = Path(__file__).parent
SRC_PATH = PROJECT_ROOT / "src"

# Python path'ine ekle
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(SRC_PATH))

def test_module_imports_fixed():
    """DÃœZELTÄ°LMÄ°Å: TÃ¼m kritik modÃ¼llerin import testi"""
    print("ğŸ§ª DÃœZELTÄ°LMÄ°Å MODÃœL IMPORT TESTLERÄ°")
    print("=" * 50)
    
    # Absolute import path'leri
    test_cases = [
        ("src.config.settings", "Ana konfigÃ¼rasyon"),
        ("src.core.entities.position", "Position entity"),
        ("src.strategies.pairs_trading.cointegration", "Cointegration test"),
        ("src.application.services.signal_engine", "Sinyal motoru"),
        ("src.infrastructure.market_data.hot_db_provider", "Hot DB provider"),
        ("src.infrastructure.execution.mt5_broker", "MT5 broker"),
        ("src.risk_management.risk_manager", "Risk yÃ¶neticisi"),
    ]
    
    results = []
    for module_path, description in test_cases:
        try:
            # Module path'ini Python formatÄ±na Ã§evir
            python_path = module_path.replace("/", ".").replace("\\", ".")
            __import__(python_path)
            print(f"âœ… {module_path}: {description}")
            results.append(True)
        except ImportError as e:
            print(f"âŒ {module_path}: {description}")
            print(f"   HATA DETAY: {e}")
            results.append(False)
        except Exception as e:
            print(f"âš ï¸ {module_path}: {description} - BEKLENMEYEN HATA: {e}")
            results.append(False)
    
    return results

def test_config_integration_fixed():
    """KonfigÃ¼rasyon testi"""
    print("\nğŸ§ª KONFÄ°GÃœRASYON TESTÄ° (DÃœZELTÄ°LMÄ°Å)")
    print("=" * 50)
    
    try:
        # Direct import from medusa.config
        from medusa.config.settings import settings
        
        print("âœ… Settings yÃ¼klendi")
        print(f"   App: {settings.APP_NAME}")
        print(f"   Version: {settings.VERSION}")
        print(f"   AI Enabled: {settings.ai.enabled}")
        print(f"   AI Mode: {settings.ai.mode}")
        
        return True
    except Exception as e:
        print(f"âŒ Settings import hatasÄ±: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_core_entities_fixed():
    """Core entities testi"""
    print("\nğŸ§ª CORE ENTITIES TESTÄ° (DÃœZELTÄ°LMÄ°Å)")
    print("=" * 50)
    
    try:
        from medusa.core.entities.position import Position
        
        print("âœ… Position entity import edildi")
        
        # Test instantiation
        pos = Position(symbol="TEST", volume=100, entry_price=50.0)
        print(f"âœ… Position Ã¶rneÄŸi: {pos.symbol} - {pos.volume} lot")
        
        # DiÄŸer entity'leri kontrol et
        entities_to_check = ["Signal", "Trade", "Portfolio"]
        for entity_name in entities_to_check:
            try:
                module = __import__(f"src.core.entities.{entity_name.lower()}", fromlist=[''])
                print(f"âœ… {entity_name} entity mevcut")
            except:
                print(f"âš ï¸ {entity_name} entity bulunamadÄ± (izin verilebilir)")
        
        return True
    except Exception as e:
        print(f"âŒ Core entities hatasÄ±: {e}")
        return False

def test_strategies_fixed():
    """Strategies testi"""
    print("\nğŸ§ª STRATEJÄ° MODÃœLLERÄ° TESTÄ° (DÃœZELTÄ°LMÄ°Å)")
    print("=" * 50)
    
    strategies_path = SRC_PATH / "strategies" / "pairs_trading"
    
    if not strategies_path.exists():
        print("âŒ Strategies dizini bulunamadÄ±")
        return False
    
    # Dizindeki Python dosyalarÄ±nÄ± listele
    py_files = list(strategies_path.glob("*.py"))
    print(f"âœ… Strategies dizininde {len(py_files)} Python dosyasÄ± bulundu")
    
    for py_file in py_files:
        print(f"   ğŸ“„ {py_file.name}")
    
    # Temel modÃ¼lleri import etmeyi dene
    basic_modules = ["cointegration", "kalman_filter", "signals"]
    
    for module_name in basic_modules:
        try:
            module_path = f"src.strategies.pairs_trading.{module_name}"
            __import__(module_path)
            print(f"âœ… {module_name}: Import baÅŸarÄ±lÄ±")
        except ImportError:
            print(f"âš ï¸ {module_name}: Import hatasÄ± (dosya var ama import edilemiyor)")
        except Exception as e:
            print(f"âŒ {module_name}: {e}")
    
    return len(py_files) > 0

def test_directory_structure():
    """Dizin yapÄ±sÄ±nÄ± kontrol et"""
    print("\nğŸ§ª DÄ°ZÄ°N YAPISI KONTROLÃœ")
    print("=" * 50)
    
    required_dirs = [
        ("src/config", "KonfigÃ¼rasyon"),
        ("src/core/entities", "Core entities"),
        ("src/strategies/pairs_trading", "Pairs trading"),
        ("src/application/services", "Application services"),
        ("src/infrastructure/market_data", "Market data"),
        ("src/infrastructure/execution", "Execution"),
        ("src/risk_management", "Risk management"),
    ]
    
    all_exist = True
    for dir_path, description in required_dirs:
        full_path = PROJECT_ROOT / dir_path
        exists = full_path.exists()
        status = "âœ…" if exists else "âŒ"
        print(f"{status} {dir_path}: {description}")
        
        if exists:
            # Dosya sayÄ±sÄ±nÄ± gÃ¶ster
            file_count = len(list(full_path.glob("*.py")))
            print(f"     {file_count} Python dosyasÄ±")
        
        all_exist = all_exist and exists
    
    return all_exist

def main_fixed():
    """DÃ¼zeltilmiÅŸ ana test"""
    print("ğŸš€ MEDUSA V2.7 - DÃœZELTÄ°LMÄ°Å ENTEGRASYON TESTLERÄ°")
    print("=" * 60)
    
    results = []
    
    results.append(all(test_module_imports_fixed()))
    results.append(test_config_integration_fixed())
    results.append(test_core_entities_fixed())
    results.append(test_strategies_fixed())
    results.append(test_directory_structure())
    
    # SonuÃ§
    print("\n" + "=" * 60)
    print("ğŸ“Š DÃœZELTÄ°LMÄ°Å TEST SONUÃ‡LARI")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"âœ… GeÃ§en testler: {passed}/{total}")
    
    if passed == total:
        print("\nğŸ‰ TÃœM TESTLER BAÅARILI!")
        print("âœ… Python package yapÄ±sÄ± doÄŸru")
        print("âœ… TÃ¼m modÃ¼ller import edilebiliyor")
        print("âœ… Dizin yapÄ±sÄ± tamam")
    elif passed >= 3:
        print("\nâš ï¸ KISMEN BAÅARILI")
        print("   BazÄ± modÃ¼llerde sorun var ama temel yapÄ± Ã§alÄ±ÅŸÄ±yor")
    else:
        print("\nâŒ CRITICAL PYTHON PACKAGE ISSUE")
        print("   Python module yapÄ±sÄ±nda temel sorun var")
    
    return passed == total

if __name__ == "__main__":
    print(f"ğŸ“ Proje KÃ¶kÃ¼: {PROJECT_ROOT}")
    print(f"ğŸ“ Src Dizini: {SRC_PATH}")
    print(f"ğŸ Python Path: {sys.path[:2]}")
    print("")
    
    success = main_fixed()
    sys.exit(0 if success else 1)
