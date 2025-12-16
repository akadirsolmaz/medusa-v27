# =============================================================================
# MEDUSA V2.7 - ENTEGRASYON TEST SCRIPT'I
# -----------------------------------------------------------------------------
# AmaÃ§: TÃ¼m modÃ¼llerin birbiriyle doÄŸru iletiÅŸim kurup kurmadÄ±ÄŸÄ±nÄ± test etmek
# =============================================================================

import sys
import os
from pathlib import Path

# Proje yolunu ekle
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_module_imports():
    """TÃ¼m kritik modÃ¼llerin import edilip edilemediÄŸini test et"""
    print("ğŸ§ª MODÃœL IMPORT TESTLERÄ°")
    print("=" * 50)
    
    test_cases = [
        ("config.settings", "Ana konfigÃ¼rasyon"),
        ("core.entities.position", "Position entity"),
        ("strategies.pairs_trading.cointegration", "Cointegration test"),
        ("application.services.signal_engine", "Sinyal motoru"),
        ("infrastructure.market_data.hot_db_provider", "Hot DB provider"),
        ("infrastructure.execution.mt5_broker", "MT5 broker"),
        ("risk_management.risk_manager", "Risk yÃ¶neticisi"),
    ]
    
    results = []
    for module_path, description in test_cases:
        try:
            __import__(module_path)
            print(f"âœ… {module_path}: {description}")
            results.append(True)
        except ImportError as e:
            print(f"âŒ {module_path}: {description} - HATA: {e}")
            results.append(False)
    
    return all(results)

def test_configuration_integration():
    """KonfigÃ¼rasyon modÃ¼llerinin entegrasyonunu test et"""
    print("\nğŸ§ª KONFÄ°GÃœRASYON ENTEGRASYON TESTÄ°")
    print("=" * 50)
    
    try:
        from medusa.config.settings import settings
        
        print("âœ… Settings yÃ¼klendi")
        print(f"   App: {settings.APP_NAME}")
        print(f"   AI Mode: {settings.ai.mode}")
        print(f"   Max Positions: {settings.trading.max_positions}")
        
        # AI config test
        if settings.ai.enabled:
            print("âœ… AI Config aktif")
            # Alpha calculation test
            alpha = settings.ai.calculate_alpha_weight(0.75, 0.08)
            print(f"   Alpha calculation test: {alpha}")
        
        # Database config test
        print(f"âœ… Database Schema: {settings.database.schema_version}")
        
        return True
    except Exception as e:
        print(f"âŒ KonfigÃ¼rasyon hatasÄ±: {e}")
        return False

def test_core_entities():
    """Core entity modÃ¼llerini test et"""
    print("\nğŸ§ª CORE ENTITIES TESTÄ°")
    print("=" * 50)
    
    try:
        from medusa.core.entities.position import Position
        from medusa.core.entities.signal import Signal
        from medusa.core.entities.trade import Trade
        
        print("âœ… Position entity: Mevcut")
        print("âœ… Signal entity: Mevcut")
        print("âœ… Trade entity: Mevcut")
        
        # Ã–rnek entity oluÅŸturma testi
        test_position = Position(
            symbol="AKBNK",
            volume=100,
            entry_price=150.50
        )
        print(f"âœ… Position Ã¶rneÄŸi oluÅŸturuldu: {test_position.symbol}")
        
        return True
    except Exception as e:
        print(f"âŒ Core entities hatasÄ±: {e}")
        return False

def test_strategy_modules():
    """Strateji modÃ¼llerini test et"""
    print("\nğŸ§ª STRATEJÄ° MODÃœLLERÄ° TESTÄ°")
    print("=" * 50)
    
    modules_to_test = [
        ("cointegration", "EÅŸbÃ¼tÃ¼nleÅŸme testi"),
        ("kalman_filter", "Kalman filtresi"),
        ("signals", "Sinyal Ã¼retimi"),
    ]
    
    all_ok = True
    for module_name, description in modules_to_test:
        try:
            module = __import__(f"src.strategies.pairs_trading.{module_name}", fromlist=[''])
            print(f"âœ… {module_name}: {description}")
        except Exception as e:
            print(f"âŒ {module_name}: {description} - HATA: {e}")
            all_ok = False
    
    return all_ok

def test_legacy_integration():
    """Legacy sistem entegrasyonunu test et"""
    print("\nğŸ§ª LEGACY SÄ°STEM ENTEGRASYONU")
    print("=" * 50)
    
    try:
        # Legacy config dosyasÄ± var mÄ±?
        legacy_config_path = project_root / "src" / "config" / "legacy" / "medusa_ayar.py"
        if legacy_config_path.exists():
            print(f"âœ… Legacy config bulundu: {legacy_config_path}")
            
            # Legacy config iÃ§eriÄŸini oku
            with open(legacy_config_path, 'r', encoding='utf-8') as f:
                first_lines = f.readlines()[:5]
            
            print("   Ä°lk 5 satÄ±r Ã¶rneÄŸi:")
            for line in first_lines:
                print(f"   {line.strip()}")
            
            return True
        else:
            print("âš ï¸ Legacy config bulunamadÄ±")
            return False
    except Exception as e:
        print(f"âŒ Legacy entegrasyon hatasÄ±: {e}")
        return False

def main():
    """Ana test fonksiyonu"""
    print("ğŸš€ MEDUSA V2.7 - ENTEGRASYON TESTLERÄ° BAÅLIYOR")
    print("=" * 60)
    
    test_results = []
    
    # Testleri Ã§alÄ±ÅŸtÄ±r
    test_results.append(test_module_imports())
    test_results.append(test_configuration_integration())
    test_results.append(test_core_entities())
    test_results.append(test_strategy_modules())
    test_results.append(test_legacy_integration())
    
    # SonuÃ§ raporu
    print("\n" + "=" * 60)
    print("ğŸ“Š TEST SONUÃ‡LARI")
    print("=" * 60)
    
    passed = sum(test_results)
    total = len(test_results)
    score = (passed / total) * 100
    
    print(f"âœ… GeÃ§en testler: {passed}/{total}")
    print(f"ğŸ“ˆ BaÅŸarÄ± oranÄ±: {score:.1f}%")
    
    if score == 100:
        print("\nğŸ‰ TÃœM ENTEGRASYON TESTLERÄ° BAÅARILI!")
        print("   Sistem modÃ¼lleri doÄŸru ÅŸekilde iletiÅŸim kuruyor.")
    elif score >= 80:
        print("\nâš ï¸ Ã‡OÄU TEST BAÅARILI - KÃ¼Ã§Ã¼k sorunlar var")
        print("   Sistem Ã§alÄ±ÅŸÄ±r durumda ama ince ayar gerekebilir.")
    else:
        print("\nâŒ CRITICAL ISSUES - Ã–nemli entegrasyon sorunlarÄ±")
        print("   Sistem modÃ¼lleri dÃ¼zgÃ¼n iletiÅŸim kuramÄ±yor.")
    
    return score == 100

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

