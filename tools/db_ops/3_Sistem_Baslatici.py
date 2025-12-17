# utils/3_Sistem_Baslatici.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 3_Sistem_Baslatici (System Bootloader)
# Version: 2.7.0 (Production Ready)
# GÖREVİ: Cold DB'den (Arşiv) temiz veriyi alır, Hot DB'ye (Canlı) yükler.
# =============================================================================

import os
import sys
import pandas as pd
import pyodbc
from datetime import datetime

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

def build_hot_db():
    logger.info("🔍 Arşiv Taranıyor ve Hot DB Kuruluyor...")

    try:
        cold_conn = pyodbc.connect(get_connection_string(COLD_DB_NAME))
        hot_conn = pyodbc.connect(get_connection_string(HOT_DB_NAME))
        hot_cursor = hot_conn.cursor()
        hot_conn.autocommit = False 
    except Exception as e:
        logger.error(f"❌ Veritabanı Bağlantı Hatası: {e}")
        return

    # 1. Hot DB Temizliği (Eski tablıları sil)
    try:
        # Mevcut tabloları bul
        tables_query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'"
        tables = pd.read_sql(tables_query, hot_conn)['TABLE_NAME'].tolist()
        
        for table in tables:
            hot_cursor.execute(f"DROP TABLE [{table}]")
        hot_conn.commit()
        logger.info("🧹 Hot DB temizlendi (Eski tablolar silindi).")
    except Exception as e:
        logger.warning(f"⚠️ Tablo silme sırasında uyarı: {e}")

    # 2. Sembol Listesini Al (Cold DB'den)
    try:
        df_sym = pd.read_sql(f"SELECT DISTINCT Symbol FROM {COLD_TABLE}", cold_conn)
        symbols = df_sym['Symbol'].tolist()
        
        # TEST KİLİDİ KALDIRILDI (Tüm sembolleri işler)
        # symbols = symbols[:3]  <-- BU SATIR ARTIK YOK
        
        logger.info(f"📂 Toplam {len(symbols)} sembol aktarılacak.")
        
    except Exception as e:
        logger.error(f"❌ Sembol listesi alınamadı: {e}")
        return

    # 3. Veri Aktarımı
    for i, sym in enumerate(symbols):
        # M1 için daha çok, M5 için daha az bar (Örn: M1->25k, M5->11k)
        limit = 25000 if "_M1" in sym else 11000
        
        # Tablo Oluştur (Hot DB)
        create_sql = f"""
            IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='{sym}' AND xtype='U')
            CREATE TABLE {sym} (
                BarTime DATETIME PRIMARY KEY,
                [Open] FLOAT,
                High FLOAT,
                Low FLOAT,
                [Close] FLOAT,
                Volume BIGINT,
                Source NVARCHAR(50)
            )
        """
        try:
            hot_cursor.execute(create_sql)
            hot_conn.commit()
        except Exception as e:
            logger.error(f"❌ Tablo oluşturma hatası ({sym}): {e}")
            continue

        # Veriyi Çek (Cold DB'den - Son X bar)
        query = f"""
            SELECT TOP {limit} BarTime, [Open], High, Low, [Close], Volume, Source
            FROM {COLD_TABLE}
            WHERE Symbol = '{sym}'
            ORDER BY BarTime DESC
        """
        
        try:
            df = pd.read_sql(query, cold_conn)
            
            if df.empty:
                logger.warning(f"⚠️ {sym}: Arşivde veri yok.")
                continue

            # === KRİTİK DÜZELTME: DUPLICATE TEMİZLİĞİ ===
            # Primary Key hatasını önlemek için mükerrer zamanları temizle
            df.drop_duplicates(subset=['BarTime'], keep='first', inplace=True)
            # =============================================
            
            # Tarihe göre eskiden yeniye sırala (Hot DB için önemli)
            df = df.sort_values('BarTime', ascending=True)
            
            # Veriyi listeye çevir
            data = df.values.tolist()
            
            # Batch Insert (Performanslı)
            hot_cursor.executemany(f"""
                INSERT INTO {sym} (BarTime, [Open], High, Low, [Close], Volume, Source) 
                VALUES (?,?,?,?,?,?,?)
            """, data)
            
            hot_conn.commit()
            logger.info(f"✅ {sym}: {len(data)} satır yüklendi.")
            
        except Exception as e:
            logger.error(f"❌ {sym} Aktarım Hatası: {e}")
            hot_conn.rollback()

    # Kapanış
    cold_conn.close()
    hot_conn.close()
    logger.info("🚀 SİSTEM BAŞLATMA TAMAMLANDI. Hot DB Canlı İşleme Hazır.")

if __name__ == "__main__":
    build_hot_db()