# utils/6_Gunluk_Arsivleyici.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 6_Gunluk_Arsivleyici (Daily Archiver)
# Version: 2.1.1 (Silent Mode)
# GÖREVİ: Gün sonunda Hot DB'deki yeni verileri Cold DB'ye yedekler.
# ÖZELLİK: Pandas'ın 'SQLAlchemy' uyarısını susturur.
# =============================================================================

import pyodbc
import pandas as pd
import sys
import os
import logging
import warnings # <--- SUSTURUCU PARÇA 1

# Pandas'ın "SQLAlchemy kullanın" uyarısını gizle
warnings.filterwarnings('ignore', category=UserWarning, module='pandas') # <--- SUSTURUCU PARÇA 2

# Config Erişim
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

config.setup_logger("6_GUNLUK_ARSIVLEYICI")

def sync_databases():
    logging.info("🔄 GÜNLÜK ARŞİVLEME OPERASYONU BAŞLIYOR...")
    
    try:
        conn_hot = pyodbc.connect(config.get_connection_string(config.HOT_DB_NAME))
        conn_cold = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME), autocommit=True)
        cursor_cold = conn_cold.cursor()
    except Exception as e:
        logging.error(f"❌ Veritabanı Bağlantı Hatası: {e}")
        return
    
    # Hot DB'deki M1 ve M5 tablolarını bul
    try:
        tables = pd.read_sql("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'", conn_hot)['TABLE_NAME'].tolist()
    except:
        logging.error("❌ Tablo listesi alınamadı.")
        return

    logging.info(f"📂 İşlenecek Tablo Sayısı: {len(tables)}")
    total_transferred_rows = 0
    
    for table_name in tables:
        # 1. Arşivdeki En Son Tarihi Bul
        try:
            cursor_cold.execute(f"SELECT MAX(BarTime) FROM {config.COLD_TABLE} WHERE Symbol = ?", table_name)
            last_date = cursor_cold.fetchone()[0]
        except: last_date = None
        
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
            # Uyarıyı veren kısım burasıydı, üstteki 'warnings' komutu bunu susturur.
            new_data = pd.read_sql(delta_query, conn_hot, params=[last_date])
            
            if not new_data.empty:
                # Veri Tiplerini Garantiye Al
                new_data['Volume'] = new_data['Volume'].fillna(0).astype(int)
                new_data['Open'] = new_data['Open'].astype(float)
                
                records = new_data.values.tolist()
                
                # 3. Arşive Yaz (Bulk Insert)
                cursor_cold.fast_executemany = False 
                cursor_cold.executemany(f"""
                    INSERT INTO {config.COLD_TABLE} 
                    (Symbol, BarTime, [Open], [High], [Low], [Close], Volume, Source, InsertDate) 
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETDATE())
                """, records)
                
                logging.info(f"   ✅ {table_name}: {len(records)} yeni bar arşivlendi.")
                total_transferred_rows += len(records)
                
        except Exception as e:
            logging.error(f"   ❌ Transfer Hatası ({table_name}): {e}")

    logging.info("-" * 50)
    logging.info(f"🏁 ARŞİVLEME TAMAMLANDI. Toplam Aktarılan: {total_transferred_rows} Satır")
    
    conn_hot.close()
    conn_cold.close()

if __name__ == "__main__":
    sync_databases()