# utils/7_Cop_Temizleyici.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 7_Cop_Temizleyici (Constitution Enforcer)
# Version: 2.4.0 (Strict Mode)
# GÖREVİ: 
#   1. İsim bozukluğu olanları (1225 vb.) siler.
#   2. İsmi düzgün olsa bile, 'medusa_ayar.ALLOWED_ROOTS' listesinde 
#      OLMAYAN (Kaçak) sembolleri tespit eder ve siler.
# =============================================================================

import pyodbc
import pandas as pd
import sys
import os
import re
import logging

# Config Erişim
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

config.setup_logger("7_COP_TEMIZLEYICI (STRICT)")

def is_allowed(symbol_name):
    """
    Bir sembolün Anayasa'ya (Allowed Roots) uygun olup olmadığını denetler.
    F_THYAO_M1 -> Kök: THYAO -> Listede var mı?
    """
    # 1. Regex ile Kök İsmi Çıkar (F_ ve _M1 kısımlarını at)
    # Örn: F_XPDUSD_M1 -> XPDUSD
    match = re.match(r"F_([A-Z0-9]+)_M", symbol_name)
    
    if not match:
        return False # Format bozuksa zaten yasaktır
        
    root = match.group(1)
    
    # 2. Config listesinde var mı?
    if root in config.ALLOWED_ROOTS:
        return True
    
    return False

def clean_hot_db():
    logging.info("\n🔥 HOT DB (Canlı) Denetleniyor...")
    conn = pyodbc.connect(config.get_connection_string(config.HOT_DB_NAME))
    cursor = conn.cursor()
    
    # Tüm tabloları çek
    tables = pd.read_sql("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES", conn)['TABLE_NAME'].tolist()
    
    garbage = []
    
    for t in tables:
        # Kural 1: İçinde tarih (rakam) varsa çöptür.
        if re.search(r'\d{4}_M', t):
            garbage.append(t)
            continue
            
        # Kural 2: Allowed List'te yoksa çöptür.
        if not is_allowed(t):
            garbage.append(t)

    if not garbage:
        logging.info("   ✅ Hot DB tertemiz (Tüm semboller onaylı).")
        return

    logging.warning(f"   ⚠️ {len(garbage)} adet İZİNSİZ/ESKİ tablo tespit edildi.")
    print(f"   Örnekler: {garbage[:5]}...")
    
    confirm = input("   🗑️ Bu tablolar silinsin mi? (E/H): ").strip().upper()
    if confirm != 'E':
        logging.info("   ❌ İşlem iptal edildi.")
        return

    count = 0
    for t in garbage:
        try:
            cursor.execute(f"DROP TABLE [{t}]")
            count += 1
            print(f"\r   Siliniyor: {t} ({count}/{len(garbage)})", end="")
        except: pass
        
    conn.commit()
    print(f"\n   ✅ {count} tablo imha edildi.")
    conn.close()

def clean_cold_db():
    logging.info("\n🧊 COLD DB (Arşiv) Denetleniyor...")
    conn = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME), autocommit=True)
    cursor = conn.cursor()
    
    # Tüm sembolleri çek
    query = f"SELECT DISTINCT Symbol FROM {config.COLD_TABLE}"
    try:
        symbols = [row[0] for row in cursor.execute(query).fetchall()]
    except: symbols = []

    garbage_symbols = []
    
    for s in symbols:
        # Kural 1: Tarihli olanlar
        if re.search(r'\d{4}_M', s):
            garbage_symbols.append(s)
            continue
            
        # Kural 2: İzinli listede olmayanlar
        if not is_allowed(s):
            garbage_symbols.append(s)

    if not garbage_symbols:
        logging.info("   ✅ Cold DB tertemiz (Tüm semboller onaylı).")
        return

    logging.warning(f"   ⚠️ {len(garbage_symbols)} adet İZİNSİZ/ESKİ sembol tespit edildi.")
    print(f"   Örnekler: {garbage_symbols[:5]}...")
    
    confirm = input("   🗑️ Bu veriler arşivden silinsin mi? (E/H): ").strip().upper()
    if confirm != 'E':
        logging.info("   ❌ İşlem iptal edildi.")
        return

    logging.info("   ⏳ Silme işlemi başladı...")
    
    # Toplu Silme (IN Clause ile daha hızlı)
    # Listeyi parçalara bölerek silelim (SQL limitine takılmamak için)
    batch_size = 50
    total_deleted = 0
    
    for i in range(0, len(garbage_symbols), batch_size):
        batch = garbage_symbols[i:i + batch_size]
        placeholders = ','.join(f"'{sym}'" for sym in batch)
        
        delete_query = f"DELETE FROM {config.COLD_TABLE} WHERE Symbol IN ({placeholders})"
        cursor.execute(delete_query)
        total_deleted += cursor.rowcount
        print(f"\r   İlerliyor... ({min(i+batch_size, len(garbage_symbols))}/{len(garbage_symbols)}) sembol temizlendi.", end="")
    
    print(f"\n   ✅ Temizlik Bitti. Toplam {total_deleted} satır veri silindi.")
    conn.close()

if __name__ == "__main__":
    print("🧹 MEDUSA ANAYASA KORUYUCU (v2.4.0)")
    print("===================================")
    clean_hot_db()
    clean_cold_db()
    print("\n✨ SİSTEM %100 UYUMLU HALE GELDİ.")