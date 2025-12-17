# utils/8_Performans_Artirici_Ultimate.py - FIXED
# =============================================================================
# MEDUSA Index Optimizer v3.5 (Syntax Fixed)
# GÖREVİ: Veritabanı tablolarına (Hot & Cold) eksik indeksleri ekler.
# =============================================================================

import os
import sys

# Root path setup
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import pyodbc

# ✅ UTILS IMPORT (DÜZELTİLDİ)
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string,
        COLD_TABLE,
        HOT_DB_NAME,
        COLD_DB_NAME
    )
    logger = MedusaLogger.get_logger(__name__)
    
except ImportError as e:
    print(f"❌ utils import hatası: {e}")
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)
    # Fallback tanımları
    COLD_TABLE = config.COLD_TABLE
    HOT_DB_NAME = config.HOT_DB_NAME
    COLD_DB_NAME = config.COLD_DB_NAME
    get_connection_string = config.get_connection_string


def create_index_safely(cursor, table_name, index_name, key_columns, include=None):
    """
    Güvenli index oluşturucu.
    """
    try:
        # Index var mı kontrol et
        cursor.execute(f"SELECT 1 FROM sys.indexes WHERE name = '{index_name}' AND object_id = OBJECT_ID('{table_name}')")
        if cursor.fetchone():
            logger.info(f"   [Mevcut] {index_name} zaten var.")
            return

        # Key kolonları hazırla
        key_parts = []
        for part in key_columns.split(","):
            part = part.strip()
            if not part: continue
            parts = part.split()
            col_name = parts[0]
            direction = parts[1] if len(parts) > 1 else "ASC"
            key_parts.append(f"[{col_name}] {direction}")
        key_sql = ", ".join(key_parts)

        # Include kolonları hazırla
        include_sql = ""
        if include:
            cols = [x.strip() for x in include.split(",") if x.strip()]
            include_sql = " INCLUDE (" + ", ".join(f"[{c}]" for c in cols) + ")"

        # SQL oluştur ve çalıştır
        sql = f"CREATE NONCLUSTERED INDEX [{index_name}] ON [{table_name}] ({key_sql}){include_sql}"
        
        logger.info(f"   [Oluşturuluyor] {index_name}...")
        cursor.execute(sql)
        logger.info(f"      ✅ {index_name} tamamlandı.")

    except Exception as e:
        logger.error(f"      ❌ Hata ({index_name}): {e}")


def optimize_cold_db():
    logger.info("\n🧊 COLD DB Index Optimizasyonu Başlıyor...")
    try:
        conn = pyodbc.connect(get_connection_string(COLD_DB_NAME), autocommit=True)
        cur = conn.cursor()

        create_index_safely(
            cur,
            COLD_TABLE,
            "IX_MarketData_Symbol_BarTime",
            "Symbol ASC, BarTime ASC",
            "Open, High, Low, Close, Volume, Source"
        )

        create_index_safely(
            cur,
            COLD_TABLE,
            "IX_MarketData_BarTime",
            "BarTime ASC",
            "Symbol, Open, High, Low, Close, Volume"
        )

        conn.close()
        logger.info("✅ COLD DB Optimizasyonu Tamamlandı.")
        
    except Exception as e:
        logger.error(f"❌ Cold DB Bağlantı Hatası: {e}")


def optimize_hot_db():
    logger.info("\n🔥 HOT DB Index Optimizasyonu Başlıyor...")
    try:
        conn = pyodbc.connect(get_connection_string(HOT_DB_NAME), autocommit=True)
        cur = conn.cursor()

        # Tabloları bul
        cur.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'")
        tables = [row.TABLE_NAME for row in cur.fetchall()]

        logger.info(f"📊 {len(tables)} adet tablo optimize edilecek...")

        for tbl in tables:
            # DESC Index (Sistem Başlatıcı için kritik)
            create_index_safely(
                cur,
                tbl,
                f"IX_{tbl}_BarTime_DESC",
                "BarTime DESC",
                "Open, High, Low, Close, Volume"
            )
            # ASC Index (Gap Analizi için kritik)
            create_index_safely(
                cur,
                tbl,
                f"IX_{tbl}_BarTime_ASC",
                "BarTime ASC",
                "Open, High, Low, Close, Volume"
            )

        conn.close()
        logger.info("✅ HOT DB Optimizasyonu Tamamlandı.")
        
    except Exception as e:
        logger.error(f"❌ Hot DB Bağlantı Hatası: {e}")


if __name__ == "__main__":
    print("\n🚀 MEDUSA INDEX OPTIMIZER v3.5")
    print("==================================")
    optimize_cold_db()
    optimize_hot_db()
    print("\n✨ TÜM İŞLEMLER TAMAMLANDI.")