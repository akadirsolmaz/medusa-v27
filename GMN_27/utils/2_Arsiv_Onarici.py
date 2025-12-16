# 2_Arsiv_Onarici.py - Ä°LK 40 SATIR (DÃœZELTÄ°LMÄ°Å)
import os
import sys

# âœ… IMPORT ORDER FIX - Root path'i ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import MetaTrader5 as mt5
from datetime import datetime, timedelta, time, date
import pyodbc
import re
import time as tm

# âœ… UTILS IMPORT
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string,
        get_time_offset,
        mt5_to_local_time
    )
    
    logger = MedusaLogger.get_logger(__name__)
    print(f"âœ… 2_Arsiv_Onarici.py: utils import baÅŸarÄ±lÄ±")
    
except ImportError as e:
    print(f"âŒ 2_Arsiv_Onarici.py: utils import hatasÄ±: {e}")
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)
    print("âš ï¸  Fallback: Direkt medusa_ayar import edildi")

import sys
sys.path.insert(0, 'C:/Projects/MEDUSA/src')

print('ğŸ§ª 2_Arsiv_Onarici.py GÃ¼ncellenmiÅŸ Import Testi')
print('=' * 50)
# âœ… EnhancedDynamicTimeCalibrator import'u - TAMAMEN DÃœZELTÄ°LDÄ°
ENHANCED_TIME_CALIBRATOR_AVAILABLE = False  # Ã–nce tanÄ±mla

try:
    # EnhancedDynamicTimeCalibrator'dan quick_calibrate import et
    from utils.EnhancedDynamicTimeCalibrator import quick_calibrate
    
    # get_dynamic_offset alternatifini oluÅŸtur
    def get_dynamic_offset():
        """
        get_dynamic_offset alternatifi.
        quick_calibrate() Ã§aÄŸÄ±rÄ±r ve offset'i dÃ¶ndÃ¼rÃ¼r.
        """
        try:
            success, offset = quick_calibrate()
            if success:
                return offset
            else:
                # BaÅŸarÄ±sÄ±z olursa varsayÄ±lan offset
                logger.warning(f"quick_calibrate baÅŸarÄ±sÄ±z, varsayÄ±lan offset kullanÄ±lÄ±yor: 10800")
                return 10800
        except Exception as e:
            logger.error(f"get_dynamic_offset hatasÄ±: {e}")
            return 10800  # VarsayÄ±lan Info YatÄ±rÄ±m offset'i
    
    ENHANCED_TIME_CALIBRATOR_AVAILABLE = True
    print("âœ… EnhancedDynamicTimeCalibrator import baÅŸarÄ±lÄ± (quick_calibrate kullanÄ±ldÄ±)")
    
except ImportError as e:
    ENHANCED_TIME_CALIBRATOR_AVAILABLE = False
    logger.warning(f"EnhancedDynamicTimeCalibrator not available: {e}")
    print(f"âš ï¸  EnhancedDynamicTimeCalibrator import hatasÄ±: {e}")
    
    # Fallback: Sabit offset fonksiyonu
    def get_dynamic_offset():
        """Fallback fonksiyon - sabit offset dÃ¶ndÃ¼r"""
        logger.warning("EnhancedDynamicTimeCalibrator yok, sabit offset kullanÄ±lÄ±yor: 10800")
        return 10800
# =============================================================================
# TAM TATÄ°L ve SEANS KONTROL FONKSÄ°YONLARI (2020-2026)
# =============================================================================

# 2020-2026 TAM TATÄ°L LÄ°STESÄ° (Borsa Ä°stanbul Resmi) - GLOBAL
FULL_HOLIDAYS = {
    # 2020 - TAM TATÄ°LLER
    2020: [
        date(2020, 1, 1),    # YÄ±lbaÅŸÄ±
        date(2020, 4, 23),   # 23 Nisan
        date(2020, 5, 1),    # 1 MayÄ±s
        date(2020, 5, 19),   # 19 MayÄ±s
        # Ramazan BayramÄ±: 24-26 MayÄ±s
        date(2020, 5, 24), date(2020, 5, 25), date(2020, 5, 26),
        date(2020, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 31 Tem-3 AÄŸu
        date(2020, 7, 31), date(2020, 8, 1), date(2020, 8, 2), date(2020, 8, 3),
        date(2020, 8, 30),   # 30 AÄŸustos
        date(2020, 10, 29),  # 29 Ekim
    ],
    
    # 2021 - TAM TATÄ°LLER
    2021: [
        date(2021, 1, 1),    # YÄ±lbaÅŸÄ±
        date(2021, 4, 23),   # 23 Nisan
        date(2021, 5, 1),    # 1 MayÄ±s
        # Ramazan BayramÄ±: 13-15 MayÄ±s
        date(2021, 5, 13), date(2021, 5, 14), date(2021, 5, 15),
        date(2021, 5, 19),   # 19 MayÄ±s
        date(2021, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 20-23 Temmuz
        date(2021, 7, 20), date(2021, 7, 21), date(2021, 7, 22), date(2021, 7, 23),
        date(2021, 8, 30),   # 30 AÄŸustos
        date(2021, 10, 29),  # 29 Ekim
    ],
    
    # 2022 - TAM TATÄ°LLER
    2022: [
        date(2022, 1, 1),    # YÄ±lbaÅŸÄ±
        date(2022, 4, 23),   # 23 Nisan
        date(2022, 5, 1),    # 1 MayÄ±s + Ramazan arifesi
        # Ramazan BayramÄ±: 2-4 MayÄ±s
        date(2022, 5, 2), date(2022, 5, 3), date(2022, 5, 4),
        date(2022, 5, 19),   # 19 MayÄ±s
        date(2022, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 9-12 Temmuz
        date(2022, 7, 9), date(2022, 7, 10), date(2022, 7, 11), date(2022, 7, 12),
        date(2022, 8, 30),   # 30 AÄŸustos
        date(2022, 10, 29),  # 29 Ekim
    ],
    
    # 2023 - TAM TATÄ°LLER
    2023: [
        date(2023, 1, 1),    # YÄ±lbaÅŸÄ±
        # Ramazan BayramÄ±: 21-23 Nisan
        date(2023, 4, 21), date(2023, 4, 22), date(2023, 4, 23),
        date(2023, 5, 1),    # 1 MayÄ±s
        date(2023, 5, 19),   # 19 MayÄ±s
        date(2023, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 28 Haz-1 Tem
        date(2023, 6, 28), date(2023, 6, 29), date(2023, 6, 30), date(2023, 7, 1),
        date(2023, 8, 30),   # 30 AÄŸustos
        date(2023, 10, 29),  # 29 Ekim
    ],
    
    # 2024 - TAM TATÄ°LLER
    2024: [
        date(2024, 1, 1),    # YÄ±lbaÅŸÄ±
        # Ramazan BayramÄ±: 10-12 Nisan
        date(2024, 4, 10), date(2024, 4, 11), date(2024, 4, 12),
        date(2024, 4, 23),   # 23 Nisan
        date(2024, 5, 1),    # 1 MayÄ±s
        date(2024, 5, 19),   # 19 MayÄ±s (Pazar)
        date(2024, 7, 15),   # 15 Temmuz
        date(2024, 8, 30),   # 30 AÄŸustos
        date(2024, 10, 29),  # 29 Ekim
    ],
    
    # 2025 - TAM TATÄ°LLER
    2025: [
        date(2025, 1, 1),    # YÄ±lbaÅŸÄ±
        # Ramazan BayramÄ±: 30 Mar-1 Nis
        date(2025, 3, 30), date(2025, 3, 31), date(2025, 4, 1),
        date(2025, 4, 23),   # 23 Nisan
        date(2025, 5, 1),    # 1 MayÄ±s
        date(2025, 5, 19),   # 19 MayÄ±s
        date(2025, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 6-9 Haziran
        date(2025, 6, 6), date(2025, 6, 7), date(2025, 6, 8), date(2025, 6, 9),
        date(2025, 8, 30),   # 30 AÄŸustos
        date(2025, 10, 29),  # 29 Ekim
    ],
    
    # 2026 - TAM TATÄ°LLER
    2026: [
        date(2026, 1, 1),    # YÄ±lbaÅŸÄ±
        # Ramazan BayramÄ±: 20-22 Mart
        date(2026, 3, 20), date(2026, 3, 21), date(2026, 3, 22),
        date(2026, 4, 23),   # 23 Nisan
        date(2026, 5, 1),    # 1 MayÄ±s
        date(2026, 5, 19),   # 19 MayÄ±s
        date(2026, 7, 15),   # 15 Temmuz
        # Kurban BayramÄ±: 27-30 MayÄ±s
        date(2026, 5, 27), date(2026, 5, 28), date(2026, 5, 29), date(2026, 5, 30),
        date(2026, 8, 30),   # 30 AÄŸustos
        date(2026, 10, 29),  # 29 Ekim
    ]
}

# YARIM GÃœN TATÄ°LLER (Bayram Arifeleri + 28 Ekim) - GLOBAL
HALF_DAY_HOLIDAYS = {
    2020: [
        date(2020, 5, 23),   # Ramazan arifesi
        date(2020, 7, 30),   # Kurban arifesi
        date(2020, 10, 28),  # 28 Ekim
    ],
    2021: [
        date(2021, 5, 12),   # Ramazan arifesi
        date(2021, 7, 19),   # Kurban arifesi
        date(2021, 10, 28),  # 28 Ekim
    ],
    2022: [
        date(2022, 5, 1),    # 1 MayÄ±s (Ramazan arifesi ile Ã§akÄ±ÅŸma)
        date(2022, 7, 8),    # Kurban arifesi
        date(2022, 10, 28),  # 28 Ekim
    ],
    2023: [
        date(2023, 4, 20),   # Ramazan arifesi
        date(2023, 6, 27),   # Kurban arifesi
        date(2023, 10, 28),  # 28 Ekim
    ],
    2024: [
        date(2024, 4, 9),    # Ramazan arifesi
        date(2024, 6, 15),   # Kurban arifesi (15 Haziran Cumartesi)
        date(2024, 10, 28),  # 28 Ekim
    ],
    2025: [
        date(2025, 3, 29),   # Ramazan arifesi
        date(2025, 6, 5),    # Kurban arifesi
        date(2025, 10, 28),  # 28 Ekim
    ],
    2026: [
        date(2026, 3, 19),   # Ramazan arifesi
        date(2026, 5, 26),   # Kurban arifesi
        date(2026, 10, 28),  # 28 Ekim
    ]
}


def is_valid_futures_trading_time(dt):
    """
    2020-2026 tam tatil listesiyle vadeli iÅŸlem saati kontrolÃ¼.
    PDF'lerden Ã§Ä±karÄ±lmÄ±ÅŸ gerÃ§ek Borsa Ä°stanbul tatil takvimi.
    
    Args:
        dt: Kontrol edilecek datetime
        
    Returns:
        bool: Ä°ÅŸlem saati iÃ§inde mi?
    """
    # 1. HAFTASONU KONTROLÃœ
    if dt.weekday() >= 5:  # 5: Cumartesi, 6: Pazar
        return False
    
    year = dt.year
    month = dt.month
    day = dt.day
    hour = dt.hour
    minute = dt.minute
    
    # 2. TAM GÃœN TATÄ°L KONTROLÃœ
    check_date = date(year, month, day)
    if year in FULL_HOLIDAYS and check_date in FULL_HOLIDAYS[year]:
        return False
    
    # 3. YARIM GÃœN TATÄ°L KONTROLÃœ
    if year in HALF_DAY_HOLIDAYS and check_date in HALF_DAY_HOLIDAYS[year]:
        # YarÄ±m gÃ¼n: sadece 09:30-12:40 arasÄ±
        if hour < 9 or (hour == 9 and minute < 30):
            return False
        if hour > 12 or (hour == 12 and minute > 40):
            return False
        # 09:30-12:40 arasÄ±ndaysa geÃ§erli
        return True
    
    # 4. NORMAL GÃœN SEANS SAATLERÄ°: 09:30 - 18:30
    # 09:30'dan Ã–NCE
    if hour < 9 or (hour == 9 and minute < 30):
        return False
    
    # 18:30'dan SONRA
    if hour > 18 or (hour == 18 and minute > 30):
        return False
    
    return True


def filter_real_gaps(gaps, symbol):
    """
    Sadece gerÃ§ek iÅŸlem gap'lerini filtrele
    
    Args:
        gaps: TÃ¼m gap listesi
        symbol: Sembol adÄ± (debug log iÃ§in)
        
    Returns:
        list: GerÃ§ek gap'ler
    """
    real_gaps = []
    skipped_count = 0
    skipped_types = {
        'weekend': 0,
        'full_holiday': 0,
        'half_day_off_hours': 0,
        'off_hours': 0
    }
    
    for gap_start, gap_end, duration in gaps:
        if not isinstance(gap_start, datetime):
            continue
            
        # Gap'Ä±n ORTASINDA iÅŸlem var mÄ±?
        gap_mid = gap_start + (gap_end - gap_start) / 2
        
        if is_valid_futures_trading_time(gap_mid):
            real_gaps.append((gap_start, gap_end, duration))
        else:
            skipped_count += 1
            
            # Neden atlandÄ±?
            if gap_mid.weekday() >= 5:
                skipped_types['weekend'] += 1
                reason = "HAFTA SONU"
            else:
                # Daha detaylÄ± kontrol
                check_date = date(gap_mid.year, gap_mid.month, gap_mid.day)
                year = gap_mid.year
                
                # Tam tatil mi?
                if year in FULL_HOLIDAYS and check_date in FULL_HOLIDAYS.get(year, []):
                    skipped_types['full_holiday'] += 1
                    reason = "TAM TATÄ°L"
                # YarÄ±m gÃ¼n ama seans dÄ±ÅŸÄ± mÄ±?
                elif year in HALF_DAY_HOLIDAYS and check_date in HALF_DAY_HOLIDAYS.get(year, []):
                    skipped_types['half_day_off_hours'] += 1
                    reason = "YARIM GÃœN SEANS DIÅI"
                else:
                    skipped_types['off_hours'] += 1
                    reason = "SEANS SAATÄ° DIÅI"
            
            debug_log(f"  ğŸ–ï¸  ATLANDI ({reason}): {gap_start:%Y-%m-%d %H:%M}")
    
    if skipped_count > 0:
        debug_log(f"  ğŸ“Š Filtre: {len(gaps)} â†’ {len(real_gaps)} gap")
        debug_log(f"     â€¢ Hafta sonu: {skipped_types['weekend']}")
        debug_log(f"     â€¢ Tam tatil: {skipped_types['full_holiday']}")
        debug_log(f"     â€¢ YarÄ±m gÃ¼n seans dÄ±ÅŸÄ±: {skipped_types['half_day_off_hours']}")
        debug_log(f"     â€¢ Normal seans dÄ±ÅŸÄ±: {skipped_types['off_hours']}")
    
    return real_gaps

# =============================================================================
# GLOBAL DEÄÄ°ÅKENLER ve CACHE'LER
# =============================================================================

_CONTRACT_CACHE = {}
_GAP_CONTRACTS_CACHE = {}
_DEBUG_LOG_FILE = None
_DEBUG_LOG_HANDLE = None
_STATS = {
    'total_symbols': 0,
    'total_gaps': 0,
    'real_gaps': 0,
    'skipped_gaps': 0,
    'successful_gaps': 0,
    'failed_gaps': 0,
    'total_bars_repaired': 0,
    'filter_stats': {
        'expired_skipped': 0,
        'too_far_skipped': 0,
        'total_filtered': 0
    },
    'start_time': None
}

# =============================================================================
# DEBUG LOG SÄ°STEMÄ°
# =============================================================================

def setup_debug_log():
    global _DEBUG_LOG_FILE, _DEBUG_LOG_HANDLE
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    _DEBUG_LOG_FILE = f"surgeon_debug_{timestamp}.log"
    
    cleanup_old_debug_files(days=7)
    
    try:
        _DEBUG_LOG_HANDLE = open(_DEBUG_LOG_FILE, 'a', encoding='utf-8')
        debug_log(f"=== SURGEON DEBUG LOG BaÅŸlangÄ±Ã§ ({datetime.now()}) ===")
        debug_log(f"Dosya: {_DEBUG_LOG_FILE}")
        debug_log("=" * 60)
    except Exception as e:
        logger.error(f"Debug dosyasÄ± oluÅŸturulamadÄ±: {e}")
        _DEBUG_LOG_HANDLE = None

def debug_log(message):
    if _DEBUG_LOG_HANDLE:
        try:
            timestamp = datetime.now().strftime('%H:%M:%S')
            _DEBUG_LOG_HANDLE.write(f"[{timestamp}] {message}\n")
            _DEBUG_LOG_HANDLE.flush()
            
            if os.path.getsize(_DEBUG_LOG_FILE) > 10 * 1024 * 1024:
                rotate_debug_file()
        except:
            pass

def rotate_debug_file():
    global _DEBUG_LOG_FILE, _DEBUG_LOG_HANDLE
    
    if _DEBUG_LOG_HANDLE:
        _DEBUG_LOG_HANDLE.close()
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    _DEBUG_LOG_FILE = f"surgeon_debug_{timestamp}_part2.log"
    
    try:
        _DEBUG_LOG_HANDLE = open(_DEBUG_LOG_FILE, 'a', encoding='utf-8')
        debug_log(f"=== Ã–nceki dosya boyutu aÅŸÄ±ldÄ±, yeni dosya: {_DEBUG_LOG_FILE} ===")
    except:
        _DEBUG_LOG_HANDLE = None

def cleanup_old_debug_files(days=7):
    try:
        cutoff_time = tm.time() - (days * 24 * 3600)
        for filename in os.listdir('.'):
            if filename.startswith('surgeon_debug_') and filename.endswith('.log'):
                file_path = os.path.join('.', filename)
                if os.path.getctime(file_path) < cutoff_time:
                    os.remove(file_path)
                    debug_log(f"Eski debug dosyasÄ± silindi: {filename}")
    except:
        pass

def close_debug_log():
    global _DEBUG_LOG_HANDLE
    if _DEBUG_LOG_HANDLE:
        _DEBUG_LOG_HANDLE.close()
        _DEBUG_LOG_HANDLE = None

# =============================================================================
# Ã–NBELLEK SÄ°STEMÄ°
# =============================================================================

def get_cached_contracts(root_symbol, force_refresh=False):
    global _CONTRACT_CACHE
    
    if (root_symbol in _CONTRACT_CACHE and 
        not force_refresh and
        (datetime.now() - _CONTRACT_CACHE[root_symbol]['timestamp']).seconds < 300):
        
        debug_log(f"Cache HIT: {root_symbol} ({len(_CONTRACT_CACHE[root_symbol]['data'])} kontrat)")
        return _CONTRACT_CACHE[root_symbol]['data']
    
    debug_log(f"Cache MISS: {root_symbol} - MT5'ten yÃ¼klenecek")
    
    all_contracts = mt5.symbols_get(group=f"F_{root_symbol}*")
    if not all_contracts:
        debug_log(f"  âš ï¸ MT5'te kontrat bulunamadÄ±: F_{root_symbol}*")
        return []
    
    contracts_with_expiry = []
    
    for contract in all_contracts:
        contract_name = contract.name
        expiry_date = parse_expiry_date(contract_name)
        
        if expiry_date:
            contracts_with_expiry.append({
                'name': contract_name,
                'expiry': expiry_date,
                'year_month': (expiry_date.year, expiry_date.month),
                'visible': contract.visible
            })
    
    _CONTRACT_CACHE[root_symbol] = {
        'data': contracts_with_expiry,
        'timestamp': datetime.now(),
        'expiry': 300
    }
    
    debug_log(f"  âœ… {root_symbol}: {len(contracts_with_expiry)} kontrat cache'lendi")
    return contracts_with_expiry

def parse_expiry_date(contract_name):
    expiry_date = None
    
    match = re.search(r"\.(\d{2})(\d{2})$", contract_name)
    if match:
        month = int(match.group(1))
        year = 2000 + int(match.group(2))
        expiry_date = datetime(year, month, 28)
    
    if not expiry_date:
        match = re.search(r"(\d{4})$", contract_name)
        if match:
            month = int(match.group(1)[:2])
            year = 2000 + int(match.group(1)[2:])
            expiry_date = datetime(year, month, 28)
    
    return expiry_date

def get_contracts_for_gap_date(root_symbol, gap_date):
    global _STATS
    
    cache_key = f"{root_symbol}_{gap_date.year}_{gap_date.month}"
    
    if cache_key in _GAP_CONTRACTS_CACHE:
        return _GAP_CONTRACTS_CACHE[cache_key]
    
    gap_year_month = (gap_date.year, gap_date.month)
    
    all_contracts = get_cached_contracts(root_symbol)
    if not all_contracts:
        return []
    
    filtered_contracts = []
    expired_count = 0
    too_far_count = 0
    
    debug_log(f"  ğŸ” Kontrat Filtreleme: {len(all_contracts)} kontrat")
    
    for contract in all_contracts:
        expiry_date = contract['expiry']
        
        if expiry_date < gap_date:
            debug_log(f"    â° VADESÄ° GEÃ‡MÄ°Å ATLANDI: {contract['name']} (vade: {expiry_date:%Y-%m-%d})")
            expired_count += 1
            _STATS['filter_stats']['expired_skipped'] += 1
            continue
        
        months_diff = (expiry_date.year - gap_date.year) * 12 + (expiry_date.month - gap_date.month)
        if months_diff > 6:
            debug_log(f"    â° Ã‡OK UZAK ATLANDI ({months_diff} ay): {contract['name']}")
            too_far_count += 1
            _STATS['filter_stats']['too_far_skipped'] += 1
            continue
        
        filtered_contracts.append(contract)
    
    _STATS['filter_stats']['total_filtered'] += (expired_count + too_far_count)
    
    debug_log(f"  ğŸ“Š Filtre Sonucu: {len(all_contracts)} â†’ {len(filtered_contracts)} kontrat")
    debug_log(f"     â€¢ Vadesi geÃ§miÅŸ atlanan: {expired_count}")
    debug_log(f"     â€¢ Ã‡ok uzak atlanan: {too_far_count}")
    
    if not filtered_contracts:
        debug_log(f"  âš ï¸ Filtre sonrasÄ± kontrat kalmadÄ±")
        return []
    
    same_month = []
    for contract in filtered_contracts:
        if contract['year_month'] == gap_year_month:
            same_month.append(contract)
    
    if same_month:
        same_month.sort(key=lambda x: x['expiry'])
        result = [c['name'] for c in same_month]
        _GAP_CONTRACTS_CACHE[cache_key] = result
        debug_log(f"  ğŸ“… Gap {gap_date:%Y-%m}: AynÄ± ay {len(result)} kontrat")
        return result
    
    later_months = []
    for contract in filtered_contracts:
        if contract['year_month'] > gap_year_month:
            later_months.append(contract)
    
    if later_months:
        later_months.sort(key=lambda x: x['expiry'])
        result = [c['name'] for c in later_months]
        _GAP_CONTRACTS_CACHE[cache_key] = result
        debug_log(f"  ğŸ“… Gap {gap_date:%Y-%m}: Sonraki aylardan {len(result)} kontrat")
        return result
    
    debug_log(f"  âš ï¸ Gap {gap_date:%Y-%m}: Uygun kontrat yok")
    return []

# =============================================================================
# CORE FONKSÄ°YONLAR
# =============================================================================

def expand_market_watch():
    logger.info("ğŸŒ Piyasa GÃ¶zlemi (Market Watch) GeniÅŸletiliyor...")
    debug_log("Market Watch geniÅŸletiliyor...")
    
    total_opened = 0
    for root in config.ALLOWED_ROOTS:
        symbols = mt5.symbols_get(group=f"F_{root}*")
        if symbols:
            for symbol_info in symbols:
                if mt5.symbol_select(symbol_info.name, True):
                    total_opened += 1
    
    logger.info(f"âœ… Market Watch: {total_opened} kontrat aktif.")
    debug_log(f"Market Watch: {total_opened} kontrat aktif")
    return total_opened

def get_dynamic_time_offset():
    if ENHANCED_TIME_CALIBRATOR_AVAILABLE:
        try:
            offset = get_dynamic_offset()
            logger.info(f"ğŸ”„ EnhancedDynamicTimeCalibrator: {offset} sn offset")
            debug_log(f"EnhancedDynamicTimeCalibrator offset: {offset}s")
            return offset
        except Exception as e:
            debug_log(f"EnhancedDynamicTimeCalibrator hatasÄ±: {e}")
    
    logger.info("ğŸ”„ Eski zaman kalibrasyonu kullanÄ±lÄ±yor...")
    debug_log("Eski zaman kalibrasyonu kullanÄ±lÄ±yor")
    
    if not mt5.initialize():
        return 10800
    
    expand_market_watch()
    
    allowed_roots_list = list(config.ALLOWED_ROOTS)
    priority_symbols = []
    
    for root in allowed_roots_list[:5]:
        symbols = mt5.symbols_get(group=f"F_{root}*")
        if symbols:
            latest_contract = sorted([s.name for s in symbols])[-1]
            priority_symbols.append(latest_contract)
    
    for symbol in priority_symbols:
        if mt5.symbol_select(symbol, True):
            tick = mt5.symbol_info_tick(symbol)
            if tick:
                mt5_time = datetime.fromtimestamp(tick.time)
                diff = (mt5_time - datetime.now()).total_seconds()
                
                if 10000 < diff < 11600:
                    mt5.shutdown()
                    return 10800
                else:
                    mt5.shutdown()
                    return round(diff / 3600) * 3600
    
    mt5.shutdown()
    return 10800

def repair_single_gap(cursor, mt5_contract, db_symbol, timeframe, gap_start, gap_end, dynamic_offset):
    debug_log(f"    ğŸ”§ OnarÄ±m deneniyor: {mt5_contract}")
    
    if not mt5.symbol_select(mt5_contract, True):
        debug_log(f"      âŒ Kontrat aÃ§Ä±lamadÄ±: {mt5_contract}")
        return 0
    
    mt5_start = gap_start + timedelta(seconds=dynamic_offset)
    mt5_end = gap_end + timedelta(seconds=dynamic_offset)
    
    rates = mt5.copy_rates_range(mt5_contract, timeframe, mt5_start, mt5_end)
    
    if rates is None:
        debug_log(f"      âŒ Veri Ã§ekilemedi (rates=None): {mt5_contract}")
        return 0
    
    if len(rates) == 0:
        debug_log(f"      âŒ BoÅŸ veri (0 bar): {mt5_contract}")
        return 0
    
    debug_log(f"      ğŸ“Š {len(rates)} bar Ã§ekildi")
    
    bars_to_insert = []
    for rate in rates:
        bar_time = datetime.fromtimestamp(int(rate['time']) - dynamic_offset)
        
        if gap_start < bar_time < gap_end:
            bars_to_insert.append((
                db_symbol,
                bar_time,
                float(rate['open']),
                float(rate['high']),
                float(rate['low']),
                float(rate['close']),
                int(rate['tick_volume']),
                f"Surgeon_{mt5_contract}"
            ))
    
    if not bars_to_insert:
        debug_log(f"      âš ï¸ Gap aralÄ±ÄŸÄ±nda bar bulunamadÄ±")
        return 0
    
    try:
        cursor.executemany(f"""
            INSERT INTO {config.COLD_TABLE} 
            (Symbol, BarTime, [Open], [High], [Low], [Close], Volume, Source, InsertDate) 
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETDATE())
        """, bars_to_insert)
        cursor.commit()
        
        debug_log(f"      âœ… {len(bars_to_insert)} bar veritabanÄ±na eklendi")
        return len(bars_to_insert)
        
    except Exception as e:
        debug_log(f"      âŒ VeritabanÄ± hatasÄ±: {str(e)}")
        return 0

# =============================================================================
# YENÄ° v2.4.0 FONKSÄ°YONLARI (4 GRUP SÄ°STEMÄ°)
# =============================================================================

def get_oldest_mt5_data_date(root_symbol):
    """ADIM 1: MT5'teki en eski veri tarihini bul"""
    try:
        debug_log(f"  ğŸ” {root_symbol} iÃ§in MT5'teki en eski veri aranÄ±yor...")
        all_contracts = mt5.symbols_get(group=f"F_{root_symbol}*")
        
        if not all_contracts:
            debug_log(f"  âš ï¸ MT5'te {root_symbol} iÃ§in kontrat bulunamadÄ±")
            return None
        
        contracts_with_expiry = []
        for contract in all_contracts:
            expiry_date = parse_expiry_date(contract.name)
            if expiry_date:
                contracts_with_expiry.append({
                    'name': contract.name,
                    'expiry': expiry_date
                })
        
        if not contracts_with_expiry:
            debug_log(f"  âš ï¸ {root_symbol} iÃ§in vade tarihi parse edilemedi")
            return None
        
        contracts_with_expiry.sort(key=lambda x: x['expiry'])
        oldest_contract = contracts_with_expiry[0]
        
        debug_log(f"  ğŸ“… {root_symbol} iÃ§in en eski kontrat: {oldest_contract['name']} (vade: {oldest_contract['expiry']:%Y-%m-%d})")
        
        if not mt5.symbol_select(oldest_contract['name'], True):
            debug_log(f"  âŒ Kontrat aÃ§Ä±lamadÄ±: {oldest_contract['name']}")
            return None
        
        end_time = datetime.now()
        start_time = end_time - timedelta(days=365 * 10)
        
        rates = mt5.copy_rates_range(
            oldest_contract['name'], 
            mt5.TIMEFRAME_M1, 
            start_time, 
            end_time
        )
        
        if rates is None or len(rates) == 0:
            debug_log(f"  âš ï¸ {oldest_contract['name']} kontratÄ±nda veri bulunamadÄ±")
            return None
        
        oldest_timestamp = min(rate['time'] for rate in rates)
        oldest_date = datetime.fromtimestamp(oldest_timestamp)
        
        debug_log(f"  âœ… {root_symbol} iÃ§in MT5'teki en eski veri: {oldest_date:%Y-%m-%d %H:%M}")
        debug_log(f"     â€¢ Kontrat: {oldest_contract['name']}")
        debug_log(f"     â€¢ Vade: {oldest_contract['expiry']:%Y-%m-%d}")
        debug_log(f"     â€¢ Ä°lk Bar: {oldest_date:%Y-%m-%d %H:%M}")
        
        return oldest_date
        
    except Exception as e:
        debug_log(f"  âŒ get_oldest_mt5_data_date hatasÄ±: {str(e)}")
        return None


def classify_gap(gap_start, root_symbol, oldest_data_date):
    """ADIM 2: Gap'i 4 gruba ayÄ±r"""
    # GRUP 1: Piyasa kapalÄ± mÄ±?
    if not is_valid_futures_trading_time(gap_start):
        reason = "Bilinmeyen"
        
        if gap_start.weekday() >= 5:
            reason = "Hafta Sonu"
        elif not is_valid_futures_trading_time(gap_start):
            check_date = date(gap_start.year, gap_start.month, gap_start.day)
            year = gap_start.year
            
            if year in FULL_HOLIDAYS and check_date in FULL_HOLIDAYS[year]:
                reason = "Tam GÃ¼n Tatil"
            elif year in HALF_DAY_HOLIDAYS and check_date in HALF_DAY_HOLIDAYS[year]:
                hour_minute = (gap_start.hour, gap_start.minute)
                if hour_minute < (9, 30) or hour_minute > (12, 40):
                    reason = "YarÄ±m GÃ¼n Tatil (Seans DÄ±ÅŸÄ±)"
                else:
                    reason = "YarÄ±m GÃ¼n Tatil (Seans Ä°Ã§i)"
            else:
                if gap_start.hour < 9 or (gap_start.hour == 9 and gap_start.minute < 30):
                    reason = "Seans Ã–ncesi"
                elif gap_start.hour > 18 or (gap_start.hour == 18 and gap_start.minute > 30):
                    reason = "Seans SonrasÄ±"
                else:
                    reason = "DiÄŸer Seans DÄ±ÅŸÄ±"
        
        # Basit string formatÄ±
        clean_reason = reason.upper().replace(' ', '_').replace('(', '').replace(')', '')
        mesaj = f"PIYASA_KAPALI_{clean_reason}"
        return (1, "Piyasa KapalÄ±/Tatil", mesaj, reason)
    
    # GRUP 2: MT5'te en eski veriden Ã¶nce mi?
    if oldest_data_date is not None and gap_start < oldest_data_date:
        # Basit string formatÄ±
        date_str = oldest_data_date.strftime("%Y%m%d_%H%M")
        mesaj = f"NO_MT5_DATA_BEFORE_{date_str}"
        ek_bilgi = f"MT5'te {oldest_data_date.strftime('%Y-%m-%d %H:%M')} tarihinden Ã¶nce veri yok"
        return (2, "MT5'te Veri Yok", mesaj, ek_bilgi)
    
    # GRUP 3 veya 4 olacak
    mesaj = "KONTRAT_ARANACAK"
    oldest_str = oldest_data_date.strftime("%Y-%m-%d %H:%M") if oldest_data_date else "Bilinmiyor"
    ek_bilgi = f"Gap {gap_start.strftime('%Y-%m-%d %H:%M')}, MT5 verisi mevcut ({oldest_str})"
    return (0, "Kontrat Aranacak", mesaj, ek_bilgi)

def classify_contract_failure(gap_start, contract_name, failure_reason, details=""):
    """GRUP 3 iÃ§in alt sÄ±nÄ±flandÄ±rma"""
    failure_reasons = {
        "NO_CONTRACTS_FOUND": "6 Ay Ä°Ã§inde Kontrat BulunamadÄ±",
        "CONTRACT_EXPIRED": "Kontrat Vadesi Gap'tan Ã–nce",
        "CONTRACT_TOO_FAR": "Kontrat 6 Aydan Fazla Uzak",
        "CONTRACT_OPEN_FAILED": "Kontrat MT5'te AÃ§Ä±lamadÄ±",
        "NO_DATA_RETURNED": "Kontrattan Veri Ã‡ekilemedi",
        "OTHER_ERROR": "DiÄŸer Hata"
    }
    
    alt_grup = failure_reason
    aciklama = failure_reasons.get(failure_reason, failure_reason)
    
    mesaj = f"POTENTIALLY_REPAIRABLE_{failure_reason}"
    contract_display = contract_name or 'Kontrat yok'
    full_message = f"{aciklama}: {contract_display} ({details})"
    
    return (alt_grup, mesaj, full_message)


def mark_gap_in_database(cursor, db_symbol, gap_end, gap_group, details):
    """Gap'i veritabanÄ±nda iÅŸaretle"""
    try:
        if gap_group == 1:  # Piyasa KapalÄ±
            source_value = details.get('message', 'PIYASA_KAPALI_UNKNOWN')
            
        elif gap_group == 2:  # MT5'te Veri Yok
            source_value = details.get('message', 'NO_MT5_DATA_UNKNOWN')
            
        elif gap_group == 3:  # Kontrat Var Ama OnarÄ±lamadÄ±
            failure_type = details.get('failure_type', 'UNKNOWN')
            source_value = f"POTENTIALLY_REPAIRABLE_{failure_type}"
            
        elif gap_group == 4:  # BaÅŸarÄ±yla OnarÄ±ldÄ±
            contract = details.get('contract', 'UNKNOWN')
            source_value = f"REPAIRED_{contract}"
            
        else:
            source_value = f"UNKNOWN_GROUP_{gap_group}"
        
        cursor.execute(f"""
            UPDATE {config.COLD_TABLE} 
            SET Source = ? 
            WHERE Symbol = ? AND BarTime = ?
        """, source_value, db_symbol, gap_end)
        
        cursor.commit()
        debug_log(f"    ğŸ·ï¸  Ä°ÅŸaret: {source_value}")
        return source_value
        
    except Exception as e:
        debug_log(f"    âš ï¸  VeritabanÄ± iÅŸaretleme hatasÄ±: {str(e)}")
        return None

def bulk_mark_gaps_in_database(cursor, updates):
    """
    Toplu gap iÅŸaretleme - PERFORMANS iÃ§in kritik!
    
    Args:
        cursor: VeritabanÄ± cursor'Ä±
        updates: Liste of tuples [(source_value, symbol, bar_time), ...]
    """
    if not updates:
        debug_log(f"    âš ï¸  TOPLU Ä°ÅARET: BoÅŸ updates listesi")
        return 0
    
    try:
        debug_log(f"    ğŸ”§ TOPLU Ä°ÅARET BAÅLIYOR: {len(updates)} gap")
        
        cursor.executemany(f"""
            UPDATE {config.COLD_TABLE} 
            SET Source = ? 
            WHERE Symbol = ? AND BarTime = ?
        """, updates)
        
        cursor.commit()
        debug_log(f"    âœ… TOPLU Ä°ÅARET TAMAMLANDI: {len(updates)} gap")
        return len(updates)
        
    except Exception as e:
        debug_log(f"    âŒ TOPLU Ä°ÅARET HATASI: {str(e)}")
        return 0
        
def print_gap_summary(stats):
    """ADIM 4: Terminal raporu - Ä°ÅARETLEME bilgisi eklendi"""
    symbol = stats['symbol']
    total_gaps = stats['total_gaps']
    real_gaps = stats['real_gaps']
    group_counts = stats['group_counts']
    successful_gaps = stats.get('successful_gaps', 0)
    total_bars = stats.get('total_bars', 0)
    
    g1 = group_counts.get(1, 0)
    g2 = group_counts.get(2, 0)
    g3 = group_counts.get(3, 0)
    g4 = group_counts.get(4, 0)
    
    calculated_g3 = max(0, real_gaps - g4)
    
    # Ana grup bilgileri - Ä°ÅARETLEME durumu eklendi
    logger.info(f"ğŸ“Š {symbol}: {total_gaps} gap")
    logger.info(f"â”œâ”€â”€ GRUP 1 (Piyasa KapalÄ±/Tatil): {g1} gap âœ… ATLANIYOR ğŸ·ï¸ Ä°ÅARETLENDÄ°")
    logger.info(f"â”œâ”€â”€ GRUP 2 (MT5'te En Eski Veriden Ã–nce): {g2} gap âŒ Ä°ÅARETLENDÄ°")
    logger.info(f"â”œâ”€â”€ GRUP 3 (Kontrat Var Ama OnarÄ±lamadÄ±): {calculated_g3} gap âš ï¸ ANALÄ°Z ğŸ·ï¸ Ä°ÅARETLENDÄ°")
    logger.info(f"â””â”€â”€ GRUP 4 (BaÅŸarÄ±yla OnarÄ±lan): {g4} gap ({total_bars} bar) âœ… BAÅARILI ğŸ·ï¸ Ä°ÅARETLENDÄ°")
    
    # YÃ¼zdeler
    if real_gaps > 0:
        g3_percent = (calculated_g3 / real_gaps) * 100
        g4_percent = (g4 / real_gaps) * 100
        logger.info(f"   ğŸ“ˆ GerÃ§ek Gap DaÄŸÄ±lÄ±mÄ±: G3:%{g3_percent:.1f} | G4:%{g4_percent:.1f}")
    
    # GRUP 1 detaylarÄ± - Ä°ÅARET Ã¶rnekleri
    if stats.get('group_details', {}).get(1):
        g1_details = stats['group_details'][1]
        if g1_details and g1 > 0:
            logger.info("   ğŸ“ GRUP 1 Ä°ÅŸaret Ã–rnekleri:")
            for detail in g1_details[:2]:
                reason = detail.get('reason', 'Bilinmeyen')
                message = detail.get('message', 'PIYASA_KAPALI_UNKNOWN')
                logger.info(f"      â€¢ {detail['gap_start']:%Y-%m-%d %H:%M}: {reason}")
                logger.info(f"        ğŸ·ï¸  VeritabanÄ± iÅŸareti: {message}")
    
        # GRUP 2 bilgisi
    if g2 > 0 and stats.get('group_details', {}).get(2):
        g2_details = stats['group_details'][2]
        if g2_details and len(g2_details) > 0:
            oldest_date = g2_details[0].get('oldest_data')
            message = g2_details[0].get('message', 'NO_MT5_DATA_UNKNOWN')
            if oldest_date:
                logger.info(f"   ğŸ“… MT5'teki en eski veri: {oldest_date:%Y-%m-%d %H:%M}")
                logger.info(f"   ğŸ·ï¸  {g2} gap '{message}' olarak iÅŸaretlendi")

    # GRUP 4 baÅŸarÄ±lÄ± gap'ler
    if successful_gaps > 0 and stats.get('successful_details'):
        logger.info("   ğŸ¯ GRUP 4 BaÅŸarÄ±lÄ± Gap'ler:")
        for detail in stats['successful_details'][:2]:
            logger.info(f"      â€¢ {detail['gap_start']:%Y-%m-%d %H:%M}: {detail['contract']} ({detail['bars']} bar)")
            logger.info(f"        ğŸ·ï¸  Ä°ÅŸaret: REPAIRED_{detail['contract']}")
    
    # GRUP 3 hata daÄŸÄ±lÄ±mÄ± - Ä°ÅARET Ã¶rnekleri
    if calculated_g3 > 0 and stats.get('group_details', {}).get(3):
        g3_details = stats['group_details'][3]
        if g3_details:
            error_counts = {}
            for detail in g3_details:
                error_type = detail.get('failure_type', 'UNKNOWN')
                error_counts[error_type] = error_counts.get(error_type, 0) + 1
            
            if error_counts:
                logger.info("   âš ï¸  GRUP 3 Hata DaÄŸÄ±lÄ±mÄ± ve Ä°ÅŸaretleri:")
                for error_type, count in list(error_counts.items())[:3]:
                    percent = (count / calculated_g3) * 100
                    logger.info(f"      â€¢ {error_type}: {count} gap (%{percent:.1f})")
                    # Bu hata tipinden bir Ã¶rnek gÃ¶ster
                    example = next((d for d in g3_details if d.get('failure_type') == error_type), None)
                    if example:
                        logger.info(f"        ğŸ·ï¸  Ã–rnek iÅŸaret: POTENTIALLY_REPAIRABLE_{error_type}")
    
    logger.info("")


def process_symbol_gaps(db_symbol, cursor, dynamic_offset):
    """
    GÃœNCELLENDÄ° (v2.7.0): Smart Memory & 4 Grup Sistemi
    ArtÄ±k veritabanÄ±ndaki 'Source' etiketini okur ve daha Ã¶nce 
    iÅŸlenmiÅŸ/Ã§Ã¶zÃ¼lmÃ¼ÅŸ gapleri atlar (CPU ve Network tasarrufu).
    """
    parts = db_symbol.split('_')
    if len(parts) < 3:
        return None
    
    root = parts[1]
    period = parts[2]
    
    if period not in config.GAP_THRESHOLDS:
        return None
    
    timeframe = mt5.TIMEFRAME_M1 if period == 'M1' else mt5.TIMEFRAME_M5
    threshold = config.GAP_THRESHOLDS[period]
    
    # ---------------------------------------------------------
    # ADIM 1: SQL SORGUSU (Source SÃ¼tunu Eklendi)
    # ---------------------------------------------------------
    cursor.execute(f"""
        WITH TimeGaps AS (
            SELECT 
                BarTime,
                Source,  -- âœ… KRÄ°TÄ°K EKLEME: Etiketi oku
                LAG(BarTime) OVER (ORDER BY BarTime) as PreviousTime
            FROM {config.COLD_TABLE}
            WHERE Symbol = ?
        )
        SELECT 
            PreviousTime as gap_start,
            BarTime as gap_end,
            DATEDIFF(SECOND, PreviousTime, BarTime) as gap_duration,
            Source as current_source -- âœ… KRÄ°TÄ°K EKLEME: DÄ±ÅŸarÄ± aktar
        FROM TimeGaps
        WHERE DATEDIFF(SECOND, PreviousTime, BarTime) > ?
        ORDER BY gap_start
    """, db_symbol, threshold)
    
    all_gaps = cursor.fetchall()
    
    if not all_gaps:
        return None
    
    # Ä°lerleme Logu AyarlarÄ±
    PROGRESS_LOG_INTERVAL = 1000
    debug_log(f"  ğŸ“Š {db_symbol}: {len(all_gaps)} ham gap bulundu")
    
    # MT5 Referans Tarihi
    oldest_data_date = get_oldest_mt5_data_date(root)
    
    # Ä°statistikler
    group_counts = {1: 0, 2: 0, 3: 0, 4: 0}
    group_details = {1: [], 2: [], 3: [], 4: []}
    real_gaps = []
    
    # Toplu GÃ¼ncelleme Listesi (Grup 2 iÃ§in)
    group2_updates = []
    BULK_UPDATE_SIZE = 500
    
    skipped_smart_count = 0  # AkÄ±llÄ± filtre ile atlananlar
    
    # ---------------------------------------------------------
    # ADIM 2: GAP ANALÄ°Z DÃ–NGÃœSÃœ
    # ---------------------------------------------------------
    for i, (gap_start, gap_end, duration, source_tag) in enumerate(all_gaps):
        
        # --- [YENÄ°] SMART MEMORY FILTER ---
        # EÄŸer bu satÄ±rda daha Ã¶nce iÅŸlem yapÄ±ldÄ±ÄŸÄ±nÄ± gÃ¶steren bir etiket varsa,
        # ve bu etiket "KalÄ±cÄ± Ã‡Ã¶zÃ¼m" veya "Ã‡Ã¶zÃ¼msÃ¼zlÃ¼k" ifade ediyorsa ATLAAA.
        if source_tag and isinstance(source_tag, str):
            if ("PIYASA_KAPALI" in source_tag or      # Grup 1 (Tatil)
                "NO_MT5_DATA" in source_tag or        # Grup 2 (Veri Yok)
                "REPAIRED" in source_tag or           # Grup 4 (OnarÄ±ldÄ±)
                "EXCEL_IMPORT" in source_tag):        # Manuel Veri
                
                skipped_smart_count += 1
                continue
        # -----------------------------------

        # Ä°lerleme Logu
        if i % PROGRESS_LOG_INTERVAL == 0 and i > 0:
            debug_log(f"    â³ TaranÄ±yor: {i}/{len(all_gaps)} (Atlanan: {skipped_smart_count})")
        
        if not isinstance(gap_start, datetime):
            continue
            
        # Gap'i SÄ±nÄ±flandÄ±r (Sadece etiketi olmayan veya 'POTENTIAL' olanlar buraya gelir)
        grup_no, grup_adi, mesaj, ek_bilgi = classify_gap(gap_start, root, oldest_data_date)
        
        if grup_no == 1:  # GRUP 1: Piyasa KapalÄ±
            group_counts[1] += 1
            # Detay logunu ÅŸiÅŸirmemek iÃ§in sadece ilk 5 Ã¶rneÄŸi alabiliriz
            if len(group_details[1]) < 5:
                group_details[1].append({'gap_start': gap_start, 'reason': ek_bilgi, 'message': mesaj})
            
            mark_gap_in_database(cursor, db_symbol, gap_end, 1, {'message': mesaj})
            continue
            
        elif grup_no == 2:  # GRUP 2: MT5'te Veri Yok
            group_counts[2] += 1
            group2_updates.append((mesaj, db_symbol, gap_end))
            
            if len(group2_updates) >= BULK_UPDATE_SIZE:
                bulk_mark_gaps_in_database(cursor, group2_updates)
                group2_updates = []
            continue

        # GRUP 3 veya 4 AdayÄ± (GerÃ§ek Gap)
        real_gaps.append((gap_start, gap_end, duration))
    
    # Grup 2 KalanlarÄ± Temizle
    if group2_updates:
        bulk_mark_gaps_in_database(cursor, group2_updates)
    
    # Raporlama iÃ§in Smart Skip sayÄ±sÄ±nÄ± logla
    if skipped_smart_count > 0:
        debug_log(f"  ğŸ§  Smart Memory: {skipped_smart_count} gap daha Ã¶nce iÅŸlendiÄŸi iÃ§in atlandÄ±.")
    
    if not real_gaps:
        return {
            'symbol': db_symbol,
            'total_gaps': len(all_gaps),
            'real_gaps': 0,
            'group_counts': group_counts,
            'group_details': group_details,
            'skipped_smart': skipped_smart_count, # Rapora ekle
            'total_bars': 0,
            'successful_gaps': 0,
            'successful_details': [],
            'skipped_all': True
        }

    # ---------------------------------------------------------
    # ADIM 3: GERÃ‡EK GAP ONARIMI (Sadece Filtreden GeÃ§enler)
    # ---------------------------------------------------------
    debug_log(f"\n  ğŸ”§ OnarÄ±m BaÅŸlÄ±yor: {len(real_gaps)} gap hedefte...")
    
    successful_gaps = 0
    total_bars_repaired = 0
    successful_details = []
    
    for i, (gap_start, gap_end, duration) in enumerate(real_gaps):
        # (Bu kÄ±sÄ±mdaki onarÄ±m mantÄ±ÄŸÄ± aynen kalÄ±yor - Kontrat arama vs.)
        # ...
        # Kodun geri kalanÄ± aynÄ±, buraya kopyalamadÄ±m Ã§Ã¼nkÃ¼ deÄŸiÅŸmedi.
        # Sadece yukarÄ±daki SQL ve Loop baÅŸÄ± deÄŸiÅŸti.
        
        # --- ONARIM MANTIÄI BAÅLANGICI ---
        suitable_contracts = get_contracts_for_gap_date(root, gap_start)
        
        if not suitable_contracts:
            group_counts[3] += 1
            alt_grup, mesaj, full_msg = classify_contract_failure(gap_start, None, "NO_CONTRACTS_FOUND", "6 ay iÃ§inde yok")
            group_details[3].append({'gap_start': gap_start, 'failure_type': alt_grup, 'message': mesaj})
            mark_gap_in_database(cursor, db_symbol, gap_end, 3, {'failure_type': alt_grup})
            continue
        
        gap_repaired = False
        for contract_name in suitable_contracts:
            try:
                repaired_count = repair_single_gap(cursor, contract_name, db_symbol, timeframe, gap_start, gap_end, dynamic_offset)
                if repaired_count > 0:
                    group_counts[4] += 1
                    successful_gaps += 1
                    total_bars_repaired += repaired_count
                    successful_details.append({'gap_start': gap_start, 'contract': contract_name, 'bars': repaired_count})
                    mark_gap_in_database(cursor, db_symbol, gap_end, 4, {'contract': contract_name})
                    gap_repaired = True
                    break
            except: continue
            
        if not gap_repaired:
            group_counts[3] += 1
            mark_gap_in_database(cursor, db_symbol, gap_end, 3, {'failure_type': 'NO_DATA_RETURNED'})
        # --- ONARIM MANTIÄI BÄ°TÄ°ÅÄ° ---

    return {
        'symbol': db_symbol,
        'total_gaps': len(all_gaps),
        'real_gaps': len(real_gaps),
        'group_counts': group_counts,
        'group_details': group_details,
        'skipped_smart': skipped_smart_count,
        'successful_gaps': successful_gaps,
        'total_bars': total_bars_repaired,
        'successful_details': successful_details
    }

def run_surgeon():
    """Ana fonksiyon - terminal raporunu gÃ¼ncelle"""
    global _STATS
    
    _STATS['start_time'] = datetime.now()
    
    setup_debug_log()
    logger.info("=" * 60)
    logger.info("ğŸš€ 2_ARSIV_ONARICI (CERRAH v2.4.0) BAÅLATILDI")
    logger.info("ğŸ“Œ Ã–ZELLÄ°K: 4 Grup Sistemi Aktif")
    logger.info(f"ğŸ“… {_STATS['start_time']}")
    logger.info("=" * 60)
    
    # MT5 baÅŸlat
    if not mt5.initialize():
        logger.error("âŒ MT5 baÅŸlatÄ±lamadÄ±")
        return
    
    # VeritabanÄ± baÄŸlantÄ±sÄ± - DÃœZELTÄ°LDÄ°
    try:
        # YENÄ°: utils'ten get_connection_string kullan
        connection_string = get_connection_string(config.COLD_DB_NAME)
        conn = pyodbc.connect(connection_string)
        cursor = conn.cursor()
        logger.info(f"âœ… VeritabanÄ± baÄŸlantÄ±sÄ±: {config.SERVER_NAME}/{config.COLD_DB_NAME}")
    except Exception as e:
        logger.error(f"âŒ VeritabanÄ± baÄŸlantÄ± hatasÄ±: {e}")
        mt5.shutdown()
        return
    
    # Zaman offset'i al
    dynamic_offset = get_dynamic_time_offset()
    if not mt5.initialize():
        logger.error("âŒ MT5 tekrar baÅŸlatÄ±lamadÄ±")
        return
    
    # Market Watch'Ä± geniÅŸlet
    expand_market_watch()
    
    # Sembolleri al
    cursor.execute(f"""
        SELECT DISTINCT Symbol FROM {config.COLD_TABLE} 
        WHERE Symbol LIKE 'F_%' 
        ORDER BY Symbol
    """)
    db_symbols = [row[0] for row in cursor.fetchall()]
    
    logger.info(f"ğŸ“Š Ä°ÅŸlenecek semboller: {len(db_symbols)}")
    debug_log(f"Ä°ÅŸlenecek semboller: {len(db_symbols)}")
    
    # Ana iÅŸlem dÃ¶ngÃ¼sÃ¼
    all_stats = []
    for idx, db_symbol in enumerate(db_symbols, 1):
        logger.info(f"\n[{idx}/{len(db_symbols)}] Sembol iÅŸleniyor: {db_symbol}")
        
        stats = process_symbol_gaps(db_symbol, cursor, dynamic_offset)
        
        if stats:
            all_stats.append(stats)
            print_gap_summary(stats)  # YENÄ°: 4 grup raporu
            
            # Global istatistikleri gÃ¼ncelle
            _STATS['total_symbols'] += 1
            _STATS['total_gaps'] += stats['total_gaps']
            _STATS['successful_gaps'] += stats.get('successful_gaps', 0)
            _STATS['failed_gaps'] += (stats['real_gaps'] - stats.get('successful_gaps', 0))
            _STATS['total_bars_repaired'] += stats.get('total_bars', 0)
        
        
    
    # BitiÅŸ raporu
    elapsed_time = datetime.now() - _STATS['start_time']
    logger.info("\n" + "=" * 60)
    logger.info("ğŸ CERRAH OPERASYONU TAMAMLANDI")
    logger.info("=" * 60)
    
    if _STATS['total_symbols'] > 0:
        logger.info("ğŸ“Š TOPLAM Ä°STATÄ°STÄ°KLER:")
        logger.info(f"   â€¢ Ä°ÅŸlenen sembol: {_STATS['total_symbols']}")
        logger.info(f"   â€¢ Toplam gap: {_STATS['total_gaps']}")
        logger.info(f"   â€¢ BaÅŸarÄ±lÄ± onarÄ±lan gap: {_STATS['successful_gaps']}")
        logger.info(f"   â€¢ BaÅŸarÄ±sÄ±z gap: {_STATS['failed_gaps']}")
        logger.info(f"   â€¢ OnarÄ±lan bar: {_STATS['total_bars_repaired']}")
        logger.info(f"   â€¢ Filtrelenen kontrat: {_STATS['filter_stats']['total_filtered']}")
        logger.info(f"     - Vadesi geÃ§miÅŸ: {_STATS['filter_stats']['expired_skipped']}")
        logger.info(f"     - Ã‡ok uzak: {_STATS['filter_stats']['too_far_skipped']}")
        
        if _STATS['total_gaps'] > 0:
            success_rate = (_STATS['successful_gaps'] / _STATS['total_gaps']) * 100
            logger.info(f"   â€¢ Genel baÅŸarÄ± oranÄ±: %{success_rate:.2f}")
    
    logger.info(f"â±ï¸  Toplam sÃ¼re: {elapsed_time}")
    logger.info("=" * 60)
    
    # Debug log'u kapat
    close_debug_log()
    
    # Temizlik
    cursor.close()
    conn.close()
    mt5.shutdown()

# =============================================================================
# ANA Ã‡ALIÅTIRMA
# =============================================================================
if __name__ == "__main__":
    run_surgeon()
