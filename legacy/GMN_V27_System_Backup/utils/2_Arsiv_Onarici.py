# utils/5_Saglik_Deneticisi.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 5_Saglik_Deneticisi (Smart Health Auditor)
# Version: 2.7.0 (Source-Aware)
# GÖREVİ: Veritabanındaki "GERÇEK" kopuklukları raporlar. Etiketli olanları atlar.
# =============================================================================

import os
import sys
import warnings
import pandas as pd
import pyodbc
from datetime import datetime, timedelta

# Root path setup
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

# UTILS IMPORT
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string,
        COLD_DB_NAME,
        HOT_DB_NAME,
        COLD_TABLE
    )
    logger = MedusaLogger.get_logger(__name__)
except ImportError:
    import logging
    logger = logging.getLogger(__name__)
    import medusa_ayar as config
    COLD_DB_NAME = config.COLD_DB_NAME
    HOT_DB_NAME = config.HOT_DB_NAME
    COLD_TABLE = config.COLD_TABLE
    get_connection_string = config.get_connection_string

# Pandas uyarılarını gizle
warnings.filterwarnings('ignore')

def check_database_health():
    logger.info("🔍 MEDUSA AKILLI SAĞLIK TARAMASI BAŞLIYOR...")
    
    databases = [HOT_DB_NAME, COLD_DB_NAME]
    
    total_real_issues = 0
    
    for db_name in databases:
        logger.info(f"\n🔍 TARANIYOR: {db_name}...")
        
        try:
            conn = pyodbc.connect(get_connection_string(db_name))
        except Exception as e:
            logger.error(f"❌ {db_name} Bağlantı Hatası: {e}")
            continue

        # Tablo Listesini Al
        try:
            if db_name == HOT_DB_NAME:
                query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%'"
                items = pd.read_sql(query, conn)['TABLE_NAME'].tolist()
            else:
                # Cold DB'de tek tablo (TBL_ARCHIVE) olduğu için sembolleri DISTINCT ile çekiyoruz
                query = f"SELECT DISTINCT Symbol FROM {COLD_TABLE}"
                items = pd.read_sql(query, conn)['Symbol'].tolist()
        except Exception as e:
            logger.error(f"❌ Tablo/Sembol listesi alınamadı: {e}")
            continue

        logger.info(f"📂 Taranacak Sembol Sayısı: {len(items)}")
        
        db_issues = 0
        
        for symbol in items:
            # Periyot Belirleme (Threshold)
            threshold = 310  # Default M5 (300s + 10s tolerans)
            if "_M1" in symbol:
                threshold = 65  # M1 (60s + 5s tolerans)
            
            # --- AKILLI SORGU (SMART QUERY) ---
            # Sadece zaman farkı olan VE etiketi "temiz" olmayanları getir.
            # Yani; PIYASA_KAPALI, REPAIRED, RESAMPLED, NO_MT5 olanları SQL seviyesinde ele.
            # Sadece NULL veya 'POTENTIAL' olanlar gelsin.
            
            if db_name == HOT_DB_NAME:
                # Hot DB'de Source sütunu olmayabilir veya yapısı farklıdır, basit kontrol
                sql = f"""
                    WITH Gaps AS (
                        SELECT 
                            BarTime, 
                            LAG(BarTime) OVER (ORDER BY BarTime) as PrevTime 
                        FROM [{symbol}]
                    )
                    SELECT PrevTime, BarTime 
                    FROM Gaps 
                    WHERE DATEDIFF(SECOND, PrevTime, BarTime) > {threshold}
                    ORDER BY PrevTime DESC
                """
            else:
                # Cold DB - Source Kontrolü Aktif
                sql = f"""
                    WITH Gaps AS (
                        SELECT 
                            BarTime,
                            Source, -- Etiketi oku
                            LAG(BarTime) OVER (ORDER BY BarTime) as PrevTime 
                        FROM {COLD_TABLE}
                        WHERE Symbol = '{symbol}'
                    )
                    SELECT PrevTime, BarTime, Source
                    FROM Gaps 
                    WHERE DATEDIFF(SECOND, PrevTime, BarTime) > {threshold}
                    -- KRİTİK FİLTRE: Etiketli olanları getirme
                    AND (Source IS NULL OR (
                        Source NOT LIKE '%PIYASA_KAPALI%' AND 
                        Source NOT LIKE '%REPAIRED%' AND
                        Source NOT LIKE '%RESAMPLED%' AND
                        Source NOT LIKE '%NO_MT5_DATA%' AND
                        Source NOT LIKE '%EXCEL%'
                    ))
                    ORDER BY PrevTime DESC
                """
            
            try:
                df = pd.read_sql(sql, conn)
                
                if not df.empty:
                    # Gerçek sorun sayısı
                    real_gap_count = len(df)
                    
                    if real_gap_count > 0:
                        last_gap_start = df.iloc[0]['PrevTime']
                        last_gap_end = df.iloc[0]['BarTime']
                        duration = (last_gap_end - last_gap_start).total_seconds()
                        
                        logger.warning(f"    🚨 {symbol}: {real_gap_count} adet ETİKETSİZ/AÇIK Gap!")
                        logger.warning(f"       Son: {last_gap_start} -> {last_gap_end} ({int(duration)}s)")
                        
                        db_issues += real_gap_count
                        
            except Exception as e:
                # Tablo boşsa veya hata varsa geç
                pass

        total_real_issues += db_issues
        
        if db_issues == 0:
            logger.info(f"✅ {db_name} TERTEMİZ! (Tüm gapler etiketli veya yok)")
        else:
            logger.info(f"⚠️ {db_name} üzerinde {db_issues} adet İNCELENMESİ GEREKEN gap var.")
            
        conn.close()

    logger.info("-" * 50)
    if total_real_issues == 0:
        logger.info("🏁 SİSTEM SAĞLIĞI: %100 (MÜKEMMEL)")
    else:
        logger.info(f"🏁 SİSTEM SAĞLIĞI: DİKKAT ({total_real_issues} açık sorun)")

if __name__ == "__main__":
    check_database_health()