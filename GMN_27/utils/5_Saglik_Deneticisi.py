# utils/5_Saglik_Deneticisi.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 5_Saglik_Deneticisi (Health Auditor)
# Version: 2.1.0 (Stable)
# GÖREVİ: Hot ve Cold DB'deki M1/M5 tablolarını tarar, kopuklukları (GAP) raporlar.
# =============================================================================

import pandas as pd
import pyodbc
import sys
import os
import logging

# Config Erişim
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

config.setup_logger("5_SAGLIK_DENETICISI")

def check_db(db_name, is_hot):
    logging.info(f"\n🔍 TARANIYOR: {db_name}...")
    try:
        conn = pyodbc.connect(config.get_connection_string(db_name))
    except Exception as e:
        logging.error(f"❌ Bağlantı Hatası: {e}")
        return

    # Tablo/Sembol Listesini Al
    if is_hot:
        # Hot DB'de Tablo İsimlerine Bak (F_THYAO_M1 gibi)
        query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'"
        try:
            items = pd.read_sql(query, conn)['TABLE_NAME'].tolist()
        except: items = []
    else:
        # Cold DB'de MarketData tablosundaki Symbol kolonuna bak
        query = f"SELECT DISTINCT Symbol FROM {config.COLD_TABLE} WHERE Symbol LIKE '%_M%'"
        try:
            items = pd.read_sql(query, conn)['Symbol'].tolist()
        except: items = []
        
    logging.info(f"📂 Taranacak Sembol Sayısı: {len(items)}")

    total_gaps = 0
    for item in items:
        # Periyodu isminden anla (M1 veya M5)
        period = item.split('_')[-1]
        
        # Sadece config'de tanımlı periyotları tara
        if period not in config.GAP_THRESHOLDS: continue
        
        threshold = config.GAP_THRESHOLDS[period]
        
        # Sorgu Kaynağı
        if is_hot:
            source = f"[{item}]" # Tablo
            where_clause = ""
        else:
            source = f"{config.COLD_TABLE}" # Tek Tablo
            where_clause = f"WHERE Symbol='{item}'"
        
        # GAP ANALİZİ SQL (Lag fonksiyonu ile)
        sql = f"""
        WITH Gaps AS (
            SELECT BarTime, LAG(BarTime) OVER(ORDER BY BarTime) as Prev 
            FROM {source} {where_clause}
        )
        SELECT Prev, BarTime, DATEDIFF(second, Prev, BarTime) as Diff 
        FROM Gaps 
        WHERE DATEDIFF(second, Prev, BarTime) > {threshold}
        ORDER BY BarTime DESC
        """
        
        try:
            df = pd.read_sql(sql, conn)
            if not df.empty:
                logging.warning(f"   🚨 {item}: {len(df)} Gap Bulundu (Eşik: {threshold}s).")
                # Son gap'i göster
                last_gap = df.iloc[0]
                logging.warning(f"      Son: {last_gap['Prev']} -> {last_gap['BarTime']} ({last_gap['Diff']}s)")
                total_gaps += len(df)
        except Exception as e:
            logging.error(f"   ❌ Hata ({item}): {e}")

    if total_gaps == 0:
        logging.info(f"✅ {db_name} TEMİZ (SAĞLIKLI).")
    else:
        logging.info(f"⚠️ {db_name} TOPLAM {total_gaps} BOŞLUK İÇERİYOR.")

    conn.close()

if __name__ == "__main__":
    check_db(config.HOT_DB_NAME, True)
    check_db(config.COLD_DB_NAME, False)
    logging.info("\n🏁 SAĞLIK DENETİMİ TAMAMLANDI.")