# utils/5_Saglik_Deneticisi.py - DOĞRU HALİ
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 5_Saglik_Deneticisi (Health Auditor)
# Version: 2.1.0 (Stable)
# GÖREVİ: Hot ve Cold DB'deki M1/M5 tablolarını tarar, kopuklukları (GAP) raporlar.
# =============================================================================

import os
import sys

# ✅ IMPORT ORDER FIX - Root path'i ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import pandas as pd
import pyodbc

# ✅ UTILS IMPORT
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string,
        GAP_THRESHOLDS,
        COLD_TABLE,
        HOT_DB_NAME,
        COLD_DB_NAME
    )
    
    logger = MedusaLogger.get_logger(__name__)
    
except ImportError as e:
    print(f"❌ utils import hatası: {e}")
    # Emergency fallback
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)


def check_db(db_name, is_hot):
    logger.info(f"\n🔍 TARANIYOR: {db_name}...")
    try:
        conn = pyodbc.connect(get_connection_string(db_name))
    except Exception as e:
        logger.error(f"❌ Bağlantı Hatası: {e}")
        return

    # Tablo/Sembol Listesini Al
    if is_hot:
        # Hot DB'de Tablo İsimlerine Bak (F_THYAO_M1 gibi)
        query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'"
        try:
            items = pd.read_sql(query, conn)['TABLE_NAME'].tolist()
        except:
            items = []
    else:
        # Cold DB'de MarketData tablosundaki Symbol kolonuna bak
        query = f"SELECT DISTINCT Symbol FROM {COLD_TABLE} WHERE Symbol LIKE '%_M%'"
        try:
            items = pd.read_sql(query, conn)['Symbol'].tolist()
        except:
            items = []
        
    logger.info(f"📂 Taranacak Sembol Sayısı: {len(items)}")

    total_gaps = 0
    for item in items:
        # Periyodu isminden anla (M1 veya M5)
        period = item.split('_')[-1]
        
        # Sadece config'de tanımlı periyotları tara
        if period not in GAP_THRESHOLDS:
            continue
        
        threshold = GAP_THRESHOLDS[period]
        
        # Sorgu Kaynağı
        if is_hot:
            source = f"[{item}]"  # Tablo
            where_clause = ""
        else:
            source = f"{COLD_TABLE}"  # Tek Tablo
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
                logger.warning(f"   🚨 {item}: {len(df)} Gap Bulundu (Eşik: {threshold}s).")
                # Son gap'i göster
                last_gap = df.iloc[0]
                logger.warning(f"      Son: {last_gap['Prev']} -> {last_gap['BarTime']} ({last_gap['Diff']}s)")
                total_gaps += len(df)
        except Exception as e:
            logger.error(f"   ❌ Hata ({item}): {e}")

    if total_gaps == 0:
        logger.info(f"✅ {db_name} TEMİZ (SAĞLIKLI).")
    else:
        logger.info(f"⚠️ {db_name} TOPLAM {total_gaps} BOŞLUK İÇERİYOR.")

    conn.close()


if __name__ == "__main__":
    check_db(HOT_DB_NAME, True)
    check_db(COLD_DB_NAME, False)
    logger.info("\n🏁 SAĞLIK DENETİMİ TAMAMLANDI.")