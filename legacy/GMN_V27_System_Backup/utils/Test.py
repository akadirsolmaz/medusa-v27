import os
import sys

# ✅ IMPORT ORDER FIX - Root path'i ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)


# ✅ UTILS IMPORT
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string
    )
    
    logger = MedusaLogger.get_logger(__name__)
    
except ImportError as e:
    print(f"❌ utils import hatası: {e}")
    # Emergency fallback
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)

# test_final_fix.py
MEDUSA_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

print("🧪 FINAL FIX TEST")
print("=" * 60)

# MT5 bağlantısı
mt5.initialize()

print(f"📊 YENİ THRESHOLDS:")
print(f"  FRESH: {config.TIME_CALIBRATION_CONFIG['fresh_threshold']}s")
print(f"  RECENT: {config.TIME_CALIBRATION_CONFIG['recent_threshold']}s")
print(f"  STALE: {config.TIME_CALIBRATION_CONFIG['stale_threshold']}s")
print()

symbols = config.TIME_CALIBRATION_SYMBOLS
print(f"🎯 Testing {len(symbols)} symbols:")

for symbol in symbols:
    print(f"\n{symbol}:")
    
    # Sembolü seç
    if not mt5.symbol_select(symbol, True):
        print(f"  ❌ Failed to select")
        continue
    
    # Tick al
    tick = mt5.symbol_info_tick(symbol)
    if not tick or tick.time == 0:
        print(f"  ❌ No tick data")
        continue
    
    # Zaman hesapla
    mt5_time = datetime.datetime.fromtimestamp(tick.time)
    local_time = datetime.datetime.now()
    
    age = abs((local_time - mt5_time).total_seconds())
    offset = (mt5_time - local_time).total_seconds()
    
    print(f"  MT5: {mt5_time}")
    print(f"  Local: {local_time}")
    print(f"  Age: {age:.0f}s, Offset: {offset:.0f}s")
    
    # Manuel status hesaplama (yeni logic)
    cfg = config.TIME_CALIBRATION_CONFIG
    status = "TOO_OLD"
    
    if age <= cfg["fresh_threshold"]:
        status = "FRESH"
    elif age <= cfg["recent_threshold"]:
        status = "RECENT"
    elif age <= cfg["stale_threshold"]:
        status = "STALE"
    
    # Info Yatırım kontrolü
    if 10600 <= abs(offset) <= 11000:
        old_status = status
        status = "FRESH (Info Yatırım)"
        print(f"  Status: {old_status} → {status}")
    else:
        print(f"  Status: {status}")

mt5.shutdown()

print("\n" + "=" * 60)
print("✅ Expected results:")
print("   - Age: ~10800s")
print("   - Offset: ~10800s (Info Yatırım)")
print("   - Status: FRESH (Info Yatırım özel durumu)")
print("=" * 60)