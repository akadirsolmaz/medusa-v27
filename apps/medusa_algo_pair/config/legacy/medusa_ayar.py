# medusa_ayar.py - GÜNCELLENMİŞ HALİ (TIME_CALIBRATION_CONFIG)
# C:\Projects\MEDUSA\GMN_V27_System\medusa_ayar.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: Merkezi Konfigürasyon (Configuration Hub)
# Version: 2.6.5 (Enhanced Time Calibration Fixed)
# Author: MEDUSA Development Committee
# Date: 2025-12-12
# Description: 
#   Tüm scriptlerin ortak kullandığı ayarlar, limitler, sembol listeleri ve 
#   veritabanı bağlantı parametrelerini içerir.
#   BU DOSYA SİSTEMİN "ANAYASASI"DIR.
# =============================================================================

import logging
import sys
import os
import json
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

# --- SİSTEM KİMLİĞİ ---
SYSTEM_VERSION = "2.6.5"  # ✅ Version güncellendi
SYSTEM_ROOT = os.path.dirname(os.path.abspath(__file__))

# --- VERİTABANI AYARLARI ---
SERVER_NAME = "localhost"
DRIVER = "{ODBC Driver 17 for SQL Server}"

# Cold DB (Arşiv - Tek Tablo: MarketData)
COLD_DB_NAME = "VIOP_COLD_DB"
COLD_TABLE = "MarketData"

# Hot DB (Canlı - Çoklu Tablo: F_SEMBOL_M1)
HOT_DB_NAME = "VIOP_HOT_DB"

# --- PROTOKOLLER VE LİMİTLER ---
# Hot DB'de tutulacak maksimum bar sayısı (Rolling Window)
ROW_LIMITS = {
    'M1': 25000,  # ~1.5 Ay (AI Eğitimi ve Hassas Takip)
    'M5': 11000   # ~5 Ay (Strateji Karar Mekanizması)
}

# Gap Toleransları (Saniye)
GAP_THRESHOLDS = {
    'M1': 65,    # 1dk barı için 65sn üzeri boşluktur (5sn tolerans)
    'M5': 310    # 5dk barı için 310sn üzeri boşluktur (10sn tolerans)
}

# --- İZİN VERİLEN KÖKLER (WHITELIST - SADECE BIST PAY & ENDEKS) ---
ALLOWED_ROOTS = {
    # -- ENDEKSLER (Ana Referanslar) --
    "XU030",
    
    # -- BANKALAR --
    "AKBNK", "GARAN", "HALKB", "ISCTR", "SKBNK", "TSKB", "VAKBN", "YKBNK", "ALBAR",
    
    # -- SANAYİ, HİZMET & HOLDİNG --
    "AEFES", "AKSEN", "ALARK", "ARCLK", "ASELS", "ASTOR", "BIMAS", "BRSAN", "CIMSA", 
    "DOAS", "DOHOL", "EKGYO", "ENJSA", "ENKAI", "EREGL", "FROTO", "GUBRF", "HEKTS", 
    "KCHOL", "KONTR", "KRDMD", "MGROS", "ODAS", "OYAKC", "PETKM", "PGSUS", "SAHOL", 
    "SASA", "SISE", "SOKM", "TAVHL", "TCELL", "THYAO", "TKFEN", "TOASO", "TTKOM", 
    "TUPRS", "VESTL", "TURSG", "QUAGR", "ISGYO", "CANTE", "SMRTG", "EUREN",
    "KOZAL", "KOZAA", "TRALT", "TRMET", "TRENJ", "ULKER"
    
    # ÇIKARILANLAR (FX ve EMTİA):
    # "USDTRY", "EURTRY", "XAUUSD", "EURUSD", "GBPUSD", "XAGUSD" -> ARTIK YOK.
}
# =============================================================================
# ZAMAN KALİBRASYONU - MERKEZİ YÖNETİM (V2.6.5 - COMPLETE FIX)
# =============================================================================

# Broker zaman offset'i (saniye cinsinden)
# EnhancedDynamicTimeCalibrator tarafından otomatik güncellenir
TIME_OFFSET_SECONDS: int = 10800  # Varsayılan: Info Yatırım'ın klasik +3 saat hatası

# Kalibrasyon durumu
TIME_CALIBRATION_STATUS: str = "NOT_INITIALIZED"  # NOT_INITIALIZED, SUCCESS, FAILED, FROM_CACHE
TIME_CALIBRATION_TIMESTAMP: Optional[datetime] = None
TIME_CALIBRATION_SOURCE: str = "UNKNOWN"  # PRIORITY_FRESH, CACHE, HARD_DEFAULT, etc.

# Kalibrasyon için öncelikli semboller - FIXED: Test edilmiş semboller
TIME_CALIBRATION_SYMBOLS = ["XU30_YAKINVADE", "EURUSD", "XAUUSD"]

# Kalibrasyon konfigürasyonu - COMPLETE WITH ALL KEYS
TIME_CALIBRATION_CONFIG = {
    'fresh_threshold': 3600,        # 1 saat (daha gerçekçi)
    'recent_threshold': 7200,       # 2 saat
    'stale_threshold': 14400,       # 4 saat
    'too_old_threshold': 86400,     # 24 saat
    'max_backup_symbols': 10,
    'cache_file': 'time_calibration_cache.json',
    'max_cache_age_hours': 24,      # ✅ EKLENDİ: CacheManager için
    'cache_max_age_hours': 24,      # ✅ EKLENDİ: Alternatif key
    'info_investment_range': (10600, 11000),
    'default_offset': 10800
}

def update_time_offset(new_offset: int, source: str = "UNKNOWN") -> None:
    """
    Çalışma zamanında offset güncelleme fonksiyonu.
    EnhancedDynamicTimeCalibrator bu fonksiyonu çağırır.
    
    Args:
        new_offset: Yeni offset değeri (saniye)
        source: Güncelleme kaynağı (Calibrator, Cache, etc.)
    """
    global TIME_OFFSET_SECONDS, TIME_CALIBRATION_STATUS, TIME_CALIBRATION_TIMESTAMP, TIME_CALIBRATION_SOURCE
    
    old_offset = TIME_OFFSET_SECONDS
    TIME_OFFSET_SECONDS = new_offset
    TIME_CALIBRATION_STATUS = f"UPDATED_FROM_{source}"
    TIME_CALIBRATION_TIMESTAMP = datetime.now()
    TIME_CALIBRATION_SOURCE = source
    
    # ✅ İYİLEŞTİRİLDİ: Spesifik logger ve source tracking
    log_msg = f"Global TIME_OFFSET güncellendi: {old_offset} → {new_offset}s [Kaynak: {source}]"
    
    # Konsola bas (opsiyonel)
    print(f"[medusa_ayar] {log_msg}")
    
    # Logger'a yaz
    logging.getLogger("TimeCalibrator").info(log_msg)


def get_time_offset() -> int:
    """
    Güvenli offset erişimi için getter fonksiyonu.
    
    Returns:
        int: Mevcut zaman offset'i (saniye)
    """
    return TIME_OFFSET_SECONDS


def get_time_calibration_info() -> Dict[str, Any]:
    """
    Zaman kalibrasyonu durumunu döndürür.
    
    Returns:
        Dict: Kalibrasyon bilgileri
    """
    return {
        'offset_seconds': TIME_OFFSET_SECONDS,
        'offset_hours': TIME_OFFSET_SECONDS / 3600,
        'status': TIME_CALIBRATION_STATUS,
        'source': TIME_CALIBRATION_SOURCE,
        'timestamp': TIME_CALIBRATION_TIMESTAMP.isoformat() if TIME_CALIBRATION_TIMESTAMP else None,
        'symbols': TIME_CALIBRATION_SYMBOLS,
        'config': TIME_CALIBRATION_CONFIG
    }


def is_info_yatirim_likely(offset: Optional[int] = None) -> bool:
    """
    10800 ± 1800 saniye arasındaysa büyük ihtimal Info Yatırım.
    
    Args:
        offset: Kontrol edilecek offset (None ise mevcut offset kullanılır)
        
    Returns:
        bool: Info Yatırım broker'ı gibi mi?
    """
    check_offset = offset if offset is not None else TIME_OFFSET_SECONDS
    return 9000 <= check_offset <= 12600  # 2.5 - 3.5 saat aralığı


# =============================================================================
# ZAMAN DÖNÜŞÜM FONKSİYONLARI (TÜM SCRIPT'LER BUNLARI KULLANACAK)
# =============================================================================

def mt5_to_local_time(mt5_timestamp: float) -> datetime:
    """
    MT5'ten gelen timestamp'i doğru yerel zamana çevirir.
    
    Args:
        mt5_timestamp: MT5'ten gelen Unix timestamp
        
    Returns:
        datetime: Düzeltilmiş yerel zaman
    """
    # DOĞRU YEREL SAAT HESAPLAMA (offset tıraşlama)
    return datetime.fromtimestamp(mt5_timestamp - TIME_OFFSET_SECONDS)


def local_to_mt5_time(local_dt: datetime) -> float:
    """
    Yerel zamanı MT5 timestamp'ine çevirir.
    
    Args:
        local_dt: Yerel datetime objesi
        
    Returns:
        float: MT5'e gönderilecek timestamp
    """
    return (local_dt.timestamp() + TIME_OFFSET_SECONDS)


def time_since_last_calibration() -> Optional[float]:
    """
    Son kalibrasyondan bu yana geçen süre.
    
    Returns:
        Optional[float]: Dakika cinsinden süre (None ise hiç kalibrasyon yapılmamış)
    """
    if TIME_CALIBRATION_TIMESTAMP:
        return (datetime.now() - TIME_CALIBRATION_TIMESTAMP).total_seconds() / 60
    return None


# =============================================================================
# SİSTEM BAŞLATMA FONKSİYONLARI
# =============================================================================

def initialize_time_calibration() -> bool:
    """
    Sistem başlatılırken zaman offset'ini hesaplar.
    TÜM scriptler bu fonksiyonu çağırmalı.
    
    Returns:
        bool: Kalibrasyon başarılı mı?
    """
    global TIME_CALIBRATION_STATUS, TIME_CALIBRATION_TIMESTAMP, TIME_CALIBRATION_SOURCE
    
    logging.info("=" * 50)
    logging.info("⏱️  SİSTEM ZAMAN KALİBRASYONU BAŞLATILIYOR")
    logging.info("=" * 50)
    
    try:
        # EnhancedDynamicTimeCalibrator'ı import et
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        try:
            from utils.EnhancedDynamicTimeCalibrator import quick_calibrate
        except ImportError as e:
            logging.error(f"❌ EnhancedDynamicTimeCalibrator import hatası: {e}")
            logging.error("   📍 Dosya konumunu kontrol edin: utils/EnhancedDynamicTimeCalibrator.py")
            TIME_CALIBRATION_STATUS = "IMPORT_ERROR"
            return False
        
        # ✅ İYİLEŞTİRİLDİ: quick_calibrate() kullan (bulletproof)
        success, offset = quick_calibrate()
        
        if success:
            TIME_CALIBRATION_STATUS = "SUCCESS"
            TIME_CALIBRATION_TIMESTAMP = datetime.now()
            TIME_CALIBRATION_SOURCE = "SYSTEM_INIT"
            
            logging.info("✅ ZAMAN KALİBRASYONU TAMAMLANDI")
            logging.info(f"   ↳ Offset: {offset}s ({offset/3600:.1f} saat)")
            logging.info(f"   ↳ Status: {TIME_CALIBRATION_STATUS}")
            logging.info("=" * 50)
            
            return True
        else:
            TIME_CALIBRATION_STATUS = "FAILED"
            TIME_CALIBRATION_TIMESTAMP = datetime.now()
            
            logging.warning(f"⚠️ Kalibrasyon başarısız, varsayılan offset kullanılıyor: {offset}s")
            logging.info("=" * 50)
            
            return False
            
    except Exception as e:
        TIME_CALIBRATION_STATUS = f"ERROR: {str(e)}"
        logging.error(f"❌ Zaman kalibrasyonu hatası: {e}")
        logging.warning(f"⚠️ Varsayılan offset kullanılıyor: {TIME_OFFSET_SECONDS}s")
        return False


def bootstrap_system() -> Dict[str, Any]:
    """
    Sistem başlatma rutini. Tüm kritik modüller bu fonksiyonu çağırmalı.
    
    Returns:
        Dict: Başlatma sonuçları
    """
    # İmport'u fonksiyon içinde yapalım (circular import'tan kaçınmak için)
    try:
        import pyodbc
    except ImportError:
        logging.error("❌ pyodbc kütüphanesi kurulu değil: pip install pyodbc")
        return {
            "timestamp": datetime.now().isoformat(),
            "status": "FAILED",
            "error": "pyodbc kütüphanesi kurulu değil"
        }
    
    logger = logging.getLogger("SystemBootstrap")
    logger.info("🚀 MEDUSA SİSTEM BOOTSTRAP BAŞLATILIYOR")
    logger.info("=" * 60)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "time_calibration": None,
        "system_version": SYSTEM_VERSION,
        "status": "IN_PROGRESS",
        "database_connections": [],
        "errors": []
    }
    
    try:
        # 1. Zaman Kalibrasyonu Başlat
        logger.info("⏱️  Zaman Kalibrasyonu Başlatılıyor...")
        cal_success = initialize_time_calibration()
        
        if cal_success:
            results["time_calibration"] = {
                "success": True,
                "offset": TIME_OFFSET_SECONDS,
                "source": TIME_CALIBRATION_SOURCE,
                "status": TIME_CALIBRATION_STATUS
            }
            logger.info(f"✅ Zaman kalibrasyonu tamamlandı: {TIME_OFFSET_SECONDS}s")
        else:
            results["time_calibration"] = {
                "success": False,
                "offset": TIME_OFFSET_SECONDS,
                "source": "DEFAULT_FALLBACK",
                "status": TIME_CALIBRATION_STATUS
            }
            logger.warning(f"⚠️ Zaman kalibrasyonu başarısız, varsayılan offset kullanılıyor: {TIME_OFFSET_SECONDS}s")
        
        # 2. Veritabanı Bağlantı Testi
        logger.info("🗄️  Veritabanı bağlantıları test ediliyor...")
        
        for db_name, db_type in [(HOT_DB_NAME, "HOT"), (COLD_DB_NAME, "COLD")]:
            try:
                conn_str = get_connection_string(db_name)
                with pyodbc.connect(conn_str, timeout=10) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT 1")
                    
                    # Veritabanı bilgilerini al
                    cursor.execute("SELECT DB_NAME(), @@VERSION")
                    db_info = cursor.fetchone()
                    
                    results["database_connections"].append({
                        "database": db_name,
                        "type": db_type,
                        "status": "CONNECTED",
                        "db_name": db_info[0] if db_info else "Unknown",
                        "version": db_info[1][:100] if db_info and db_info[1] else "Unknown"
                    })
                    
                    logger.info(f"   ✅ {db_type} DB: {db_name} - Bağlantı başarılı")
                    
            except pyodbc.Error as e:
                error_msg = str(e)
                results["database_connections"].append({
                    "database": db_name,
                    "type": db_type,
                    "status": "ERROR",
                    "error": error_msg
                })
                results["errors"].append(f"{db_type} DB bağlantı hatası: {error_msg}")
                logger.error(f"   ❌ {db_type} DB: {db_name} - Bağlantı hatası: {error_msg}")
        
        # 3. Sistem Durumu Raporu
        results["status"] = "COMPLETED"
        results["time_calibration_info"] = get_time_calibration_info()
        
        logger.info("=" * 60)
        logger.info("✅ SİSTEM BOOTSTRAP TAMAMLANDI")
        logger.info(f"   ↳ Zaman Offset: {TIME_OFFSET_SECONDS}s")
        logger.info(f"   ↳ Kalibrasyon Kaynağı: {TIME_CALIBRATION_SOURCE}")
        logger.info(f"   ↳ Sistem Versiyonu: {SYSTEM_VERSION}")
        
        if results["database_connections"]:
            connected = sum(1 for db in results["database_connections"] if db["status"] == "CONNECTED")
            logger.info(f"   ↳ Veritabanı Bağlantısı: {connected}/2 başarılı")
        
        logger.info("=" * 60)
        
        return results
        
    except Exception as e:
        error_msg = str(e)
        logger.error(f"❌ Sistem bootstrap hatası: {error_msg}")
        results["status"] = "FAILED"
        results["error"] = error_msg
        results["errors"].append(f"Genel bootstrap hatası: {error_msg}")
        return results


# =============================================================================
# ORTAK FONKSİYONLAR
# =============================================================================

def get_connection_string(db_name: str) -> str:
    """
    Standart ODBC bağlantı cümlesi üretir.
    
    Args:
        db_name: Veritabanı adı
        
    Returns:
        str: ODBC connection string
    """
    return f"DRIVER={DRIVER};SERVER={SERVER_NAME};DATABASE={db_name};Trusted_Connection=yes;"


def setup_logger(script_name: str, show_calibration: bool = True) -> logging.Logger:
    """
    Tüm scriptler için standart log formatı.
    
    Args:
        script_name: Script'in adı
        show_calibration: Zaman kalibrasyon bilgilerini göster
        
    Returns:
        logging.Logger: Yapılandırılmış logger
    """
    # Mevcut logger'ları temizle
    for handler in logging.getLogger().handlers[:]:
        logging.getLogger().removeHandler(handler)
    
    # Yeni handler ekle
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(
        '%(asctime)s - [%(levelname)s] - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    
    logging.basicConfig(
        level=logging.INFO,
        handlers=[handler],
        force=True
    )
    
    logger = logging.getLogger(script_name)
    
    logger.info("=" * 60)
    logger.info(f"🚀 {script_name} BAŞLATILDI (Sistem v{SYSTEM_VERSION})")
    logger.info("=" * 60)
    
    # Zaman kalibrasyon bilgilerini göster
    if show_calibration:
        info = get_time_calibration_info()
        
        # Broker tipi tahmini
        broker_type = "Info Yatırım (büyük ihtimal)" if is_info_yatirim_likely() else "Diğer Broker"
        
        logger.info(f"⏱️  Zaman Offset: {info['offset_seconds']}s ({info['offset_hours']:.2f} saat)")
        logger.info(f"📡 Broker Tipi: {broker_type}")
        logger.info(f"🏷️  Status: {info['status']}")
        logger.info(f"🔗 Source: {info['source']}")
        
        if info['timestamp']:
            minutes_ago = time_since_last_calibration()
            if minutes_ago:
                if minutes_ago < 60:
                    logger.info(f"🕒 Son Kalibrasyon: {minutes_ago:.1f} dakika önce")
                else:
                    logger.info(f"🕒 Son Kalibrasyon: {minutes_ago/60:.1f} saat önce")
    
    return logger


# =============================================================================
# TEST FONKSİYONLARI
# =============================================================================

def test_time_system() -> bool:
    """
    Zaman sistemini test eder.
    
    Returns:
        bool: Test başarılı mı?
    """
    try:
        print("\n🧪 ZAMAN SİSTEMİ TESTİ")
        print("-" * 40)
        
        # Test senaryosu: 13:52 gerçek zaman, MT5 16:52 gönderiyor
        test_local = datetime(2025, 1, 15, 13, 52, 0)
        
        print(f"1. Test Yerel Zaman:   {test_local.strftime('%H:%M:%S')}")
        
        # MT5'e gönderilecek zaman (yanlış etiketli)
        mt5_timestamp = local_to_mt5_time(test_local)
        print(f"2. MT5 Timestamp:      {mt5_timestamp:.0f}")
        
        # MT5'ten geri çevirme
        recovered_local = mt5_to_local_time(mt5_timestamp)
        print(f"3. Geri Çevrilen:      {recovered_local.strftime('%H:%M:%S')}")
        
        # Doğrulama
        if test_local == recovered_local:
            print("✅ TEST BAŞARILI! Zaman düzeltmesi doğru çalışıyor.")
            return True
        else:
            diff = (recovered_local - test_local).total_seconds()
            print(f"❌ TEST BAŞARISIZ! Fark: {diff} saniye")
            return False
            
    except Exception as e:
        print(f"❌ Test sırasında hata: {e}")
        return False


def get_system_health() -> Dict[str, Any]:
    """
    Sistem sağlık durumunu kontrol eder.
    
    Returns:
        Dict: Sistem sağlık raporu
    """
    health = {
        "timestamp": datetime.now().isoformat(),
        "system_version": SYSTEM_VERSION,
        "time_calibration": get_time_calibration_info(),
        "database_status": [],
        "overall_status": "UNKNOWN"
    }
    
    try:
        import pyodbc
        
        # Veritabanı bağlantılarını test et
        db_status = []
        
        for db_name, db_type in [(HOT_DB_NAME, "HOT"), (COLD_DB_NAME, "COLD")]:
            try:
                conn_str = get_connection_string(db_name)
                with pyodbc.connect(conn_str, timeout=5) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT COUNT(*) FROM sys.tables")
                    table_count = cursor.fetchone()[0]
                    
                    db_status.append({
                        "database": db_name,
                        "type": db_type,
                        "status": "HEALTHY",
                        "tables": table_count,
                        "connection": "SUCCESS"
                    })
            except Exception as e:
                db_status.append({
                    "database": db_name,
                    "type": db_type,
                    "status": "UNHEALTHY",
                    "error": str(e),
                    "connection": "FAILED"
                })
        
        health["database_status"] = db_status
        
        # Genel durumu belirle
        healthy_dbs = sum(1 for db in db_status if db["status"] == "HEALTHY")
        time_status = health["time_calibration"]["status"]
        
        if healthy_dbs == 2 and "SUCCESS" in time_status:
            health["overall_status"] = "HEALTHY"
        elif healthy_dbs >= 1:
            health["overall_status"] = "DEGRADED"
        else:
            health["overall_status"] = "UNHEALTHY"
            
    except ImportError:
        health["database_status"] = [{"error": "pyodbc not installed"}]
        health["overall_status"] = "DEPENDENCY_MISSING"
        
    return health


# =============================================================================
# SİSTEM BAŞLATMA
# =============================================================================
if __name__ == "__main__":
    logger = setup_logger("medusa_ayar_TEST")
    
    print("\n📊 SİSTEM BİLGİLERİ")
    print("-" * 40)
    
    info = get_time_calibration_info()
    for key, value in info.items():
        if key != 'config':  # Config'i ayrı göster
            print(f"{key:20}: {value}")
    
    print("\n🔧 KALİBRASYON KONFİGÜRASYONU")
    print("-" * 40)
    for key, value in info['config'].items():
        print(f"{key:25}: {value}")
    
    # Sistem sağlık kontrolü
    print("\n🏥 SİSTEM SAĞLIK DURUMU")
    print("-" * 40)
    health = get_system_health()
    print(f"Genel Durum: {health['overall_status']}")
    
    for db in health["database_status"]:
        status_icon = "✅" if db.get("status") == "HEALTHY" else "❌"
        print(f"{status_icon} {db['type']} DB ({db['database']}): {db.get('status', 'UNKNOWN')}")
        if "tables" in db:
            print(f"   ↳ Tablo Sayısı: {db['tables']}")
    
    print("\n" + "=" * 60)
    print(f"✅ MEDUSA AYAR SİSTEMİ HAZIR (v{SYSTEM_VERSION})")
    print("=" * 60)
    
    # İsteğe bağlı: Zaman testi yap
    run_test = input("\n🧪 Zaman testi yapılsın mı? (e/h): ").lower()
    if run_test == 'e':
        test_time_system()
    
    # İsteğe bağlı: Bootstrap testi
    run_bootstrap = input("\n🚀 Bootstrap testi yapılsın mı? (e/h): ").lower()
    if run_bootstrap == 'e':
        print("\n" + "=" * 60)
        print("🚀 BOOTSTRAP TESTİ BAŞLATILIYOR")
        print("=" * 60)
        results = bootstrap_system()
        
        print("\n📊 BOOTSTRAP SONUÇLARI")
        print("-" * 40)
        print(f"Durum: {results['status']}")
        
        if results.get('time_calibration'):
            cal = results['time_calibration']
            print(f"Zaman Kalibrasyonu: {'✅' if cal['success'] else '❌'} ({cal['source']})")
            print(f"Offset: {cal['offset']}s")
        
        if results.get('database_connections'):
            print(f"Veritabanı Bağlantıları:")
            for db in results['database_connections']:
                icon = "✅" if db['status'] == "CONNECTED" else "❌"
                print(f"  {icon} {db['type']} DB: {db['status']}")
        
        if results.get('errors'):
            print(f"\n⚠️  Hatalar ({len(results['errors'])}):")
            for error in results['errors'][:3]:
                print(f"  • {error}")
            if len(results['errors']) > 3:
                print(f"  • ... ve {len(results['errors']) - 3} hata daha")
        
        print("=" * 60)