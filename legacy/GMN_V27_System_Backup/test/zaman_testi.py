# tests/zaman_testi.py
# =============================================================================
# MEDUSA DIAGNOSTIC TOOL
# Module: Time Offset & DB Freshness Tester
# Description: 
#   1. Compares Local PC Time vs. MT5 Server Time to validate Offset.
#   2. Checks the absolute latest record in Cold DB to ensure no "Future Data".
# =============================================================================

import MetaTrader5 as mt5
from datetime import datetime
import pyodbc
import sys
import os
import math

# Ayar dosyasına erişim
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

def test_time_sync():
    print("\n⏱️  ZAMAN SENKRONİZASYON TESTİ")
    print("==================================================")
    
    if not mt5.initialize():
        print("❌ MT5 Bağlantı Hatası!"); return

    # Referans Sembol (En aktif olanlardan biri seçilir)
    ref_symbol = None
    for root in ["XU030", "GARAN", "THYAO"]:
        candidates = mt5.symbols_get(group=f"F_{root}*")
        if candidates:
            ref_symbol = sorted([c.name for c in candidates])[-1] # En yeni vade
            break
    
    if not ref_symbol:
        print("❌ Referans sembol bulunamadı. Piyasa kapalı mı?"); return

    # Market Watch'a ekle ve Tick al
    mt5.symbol_select(ref_symbol, True)
    tick = mt5.symbol_info_tick(ref_symbol)
    
    if tick is None:
        print(f"❌ {ref_symbol} için tick alınamadı."); return

    # --- KRİTİK HESAPLAMA ---
    server_time = datetime.fromtimestamp(tick.time)
    pc_time = datetime.now()
    diff_seconds = (server_time - pc_time).total_seconds()
    calculated_offset = math.ceil(diff_seconds / 3600) * 3600
    
    print(f"🔹 Referans Sembol: {ref_symbol}")
    print(f"🌍 MT5 Sunucu Saati : {server_time}")
    print(f"💻 Sizin PC Saatiniz: {pc_time}")
    print(f"--------------------------------------------------")
    print(f"⚠️  Ham Fark (Saniye): {diff_seconds:.2f}")
    print(f"✅  Hesaplanan Ofset : {calculated_offset} ({calculated_offset/3600} Saat)")
    print(f"--------------------------------------------------")
    
    if calculated_offset == 14400:
        print("🟢 SONUÇ: Scriptin bulduğu 14400 (4 Saat) değeri DOĞRULANDI.")
    else:
        print(f"🔴 DİKKAT: Scriptin bulduğu değerden FARKLI bir durum var! ({calculated_offset})")

def test_db_freshness():
    print("\n🧊  COLD DB SAĞLIK TESTİ (Son Kayıt)")
    print("==================================================")
    
    conn = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME))
    cursor = conn.cursor()
    
    # Veritabanındaki EN SON kaydı çek
    cursor.execute(f"SELECT TOP 1 Symbol, BarTime, [Close] FROM {config.COLD_TABLE} ORDER BY BarTime DESC")
    row = cursor.fetchone()
    
    if row:
        symbol, db_time, price = row
        print(f"📂 En Son Kayıt Sembolü: {symbol}")
        print(f"🕒 Kayıt Tarihi (DB)   : {db_time}")
        print(f"💰 Kapanış Fiyatı      : {price}")
        
        # Gelecek kontrolü
        now = datetime.now()
        if db_time > now:
            print(f"\n❌ KRİTİK HATA: Veritabanında GELECEK tarihli veri var! ({db_time})")
            print("   -> Zaman Ofseti YANLIŞ hesaplanmış.")
        else:
            print(f"\n✅ BAŞARILI: Son kayıt {db_time} zamanına ait.")
            print("   -> Veritabanı zamanı ile Yerel zaman uyumlu.")
    else:
        print("⚠️ Veritabanı BOŞ.")
        
    conn.close()

if __name__ == "__main__":
    test_time_sync()
    test_db_freshness()
    print("\n🏁 TEST BİTTİ.")