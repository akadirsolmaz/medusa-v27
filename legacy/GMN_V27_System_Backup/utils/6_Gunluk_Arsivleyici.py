# utils/6_Gunluk_Arsivleyici.py - FIXED
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 6_Gunluk_Arsivleyici (Daily Archiver - FAANG Edition)
# Version: 2.7.0 (Syntax Fixed)
# GÖREVİ: Gün sonunda Hot DB'deki (Canlı) yeni verileri Cold DB'ye (Arşiv) taşır.
# =============================================================================

import os
import sys
import warnings

# Root path setup
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import pyodbc
import pandas as pd

# Pandas'ın "SQLAlchemy kullanın" uyarısını gizle
warnings.filterwarnings('ignore', category=UserWarning, module='pandas')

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
    # Emergency fallback
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)
    # Fallback tanımları
    COLD_TABLE = config.COLD_TABLE
    HOT_DB_NAME = config.HOT_DB_NAME
    COLD_DB_NAME = config.COLD_DB_NAME
    get_connection_string = config.get_connection_string


def sync_databases():
    logger.info("🔄 GÜNLÜK ARŞİVLEME OPERASYONU BAŞLIYOR (EOD)...")
    
    try:
        conn_hot = pyodbc.connect(get_connection_string(HOT_DB_NAME))
        conn_cold = pyodbc.connect(get_connection_string(COLD_DB_NAME), autocommit=True)
        cursor_cold = conn_cold.cursor()
    except Exception as e:
        logger.error(f"❌ Veritabanı Bağlantı Hatası: {e}")
        return
    
    # Hot DB'deki M1 ve M5 tablolarını bul
    try:
        query = "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'"
        tables = pd.read_sql(query, conn_hot)['TABLE_NAME'].tolist()
    except Exception as e:
        logger.error(f"❌ Tablo listesi alınamadı: {e}")
        return

    logger.info(f"📂 İşlenecek Tablo Sayısı: {len(tables)}")
    total_transferred_rows = 0
    
    for table_name in tables:
        # 1. Arşivdeki En Son Tarihi Bul
        try:
            # Parametreli sorgu kullanarak SQL Injection riskini önle
            cursor_cold.execute(f"SELECT MAX(BarTime) FROM {COLD_TABLE} WHERE Symbol = ?", table_name)
            result = cursor_cold.fetchone()
            last_date = result[0] if result else None
        except Exception as e:
            logger.debug(f"   ⚠️ {table_name} için son tarih alınamadı: {e}")
            last_date = None
        
        # Eğer hiç veri yoksa milattan öncesine git
        if last_date is None:
            last_date = '2000-01-01'
            
        # 2. Hot DB'den SADECE YENİ Verileri Çek (Delta)
        delta_query = f"""
            SELECT 
                '{table_name}' as Symbol,
                BarTime,
                [Open], [High], [Low], [Close],
                Volume,
                'Daily_Sync' as Source
            FROM [{table_name}]
            WHERE BarTime > ?
            ORDER BY BarTime ASC
        """
        
        try:
            new_data = pd.read_sql(delta_query, conn_hot, params=[last_date])
            
            if not new_data.empty:
                # Veri Tiplerini Garantiye Al
                new_data['Volume'] = new_data['Volume'].fillna(0).astype(int)
                new_data['Open'] = new_data['Open'].astype(float)
                new_data['High'] = new_data['High'].astype(float)
                new_data['Low'] = new_data['Low'].astype(float)
                new_data['Close'] = new_data['Close'].astype(float)
                
                records = new_data.values.tolist()
                
                # 3. Arşive Yaz (Bulk Insert)
                cursor_cold.fast_executemany = True
                cursor_cold.executemany(f"""
                    INSERT INTO {COLD_TABLE} 
                    (Symbol, BarTime, [Open], [High], [Low], [Close], Volume, Source, InsertDate) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETDATE())
                """, records)
                
                logger.info(f"   ✅ {table_name}: {len(records)} yeni bar arşivlendi.")
                total_transferred_rows += len(records)
            else:
                # Veri yoksa sessizce geç veya debug log bas
                pass
                
        except Exception as e:
            logger.error(f"   ❌ Transfer Hatası ({table_name}): {e}")

    logger.info("-" * 50)
    logger.info(f"🏁 ARŞİVLEME TAMAMLANDI. Toplam Aktarılan: {total_transferred_rows} Satır")
    
    try:
        conn_hot.close()
        conn_cold.close()
    except:
        pass


if __name__ == "__main__":
    sync_databases()