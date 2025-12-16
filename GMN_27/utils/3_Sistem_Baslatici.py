# utils/3_Sistem_Baslatici.py
# =============================================================================
# Modül: 3_Sistem_Baslatici (Bridge)
# GÖREVİ: Sabah açılışında Hot DB'yi SİLER ve Cold DB'den limitli veri ile
#         (M1=25k, M5=11k) sıfırdan kurar. Şişmeyi önler.
# ÇALIŞMA ZAMANI: OTOMATİK - SABAH BİLGİSAYAR AÇILDIĞINDA (09:00).
# =============================================================================

import pyodbc
import pandas as pd
import sys
import os
import logging

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

config.setup_logger("3_SISTEM_BASLATICI (KURUCU)")

def build_hot_db():
    cold_conn = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME))
    hot_conn = pyodbc.connect(config.get_connection_string(config.HOT_DB_NAME))
    hot_cursor = hot_conn.cursor()

    logging.info("🔍 Arşiv Taranıyor ve Hot DB Kuruluyor...")
    df_sym = pd.read_sql(f"SELECT DISTINCT Symbol FROM {config.COLD_TABLE}", cold_conn)
    
    for sym in df_sym['Symbol']:
        period = sym.split('_')[-1]
        if period not in config.ROW_LIMITS: continue
        
        limit = config.ROW_LIMITS[period]
        
        # En güncel N satırı çek (Rolling Window)
        query = f"SELECT TOP {limit} BarTime, [Open], High, Low, [Close], Volume FROM {config.COLD_TABLE} WHERE Symbol='{sym}' ORDER BY BarTime DESC"
        df = pd.read_sql(query, cold_conn)
        df.sort_values('BarTime', inplace=True)
        
        if df.empty: continue

        # Tabloyu Yeniden Kur (DROP & CREATE)
        hot_cursor.execute(f"IF OBJECT_ID('{sym}', 'U') IS NOT NULL DROP TABLE {sym}")
        hot_cursor.execute(f"""
            CREATE TABLE {sym} (
                BarTime DATETIME NOT NULL PRIMARY KEY,
                [Open] DECIMAL(18,4) NOT NULL, [High] DECIMAL(18,4) NOT NULL, 
                [Low] DECIMAL(18,4) NOT NULL, [Close] DECIMAL(18,4) NOT NULL, 
                Volume BIGINT, Source NVARCHAR(50) DEFAULT 'Bridge', KayitZamani DATETIME DEFAULT GETDATE()
            )
        """)
        
        df['Source'] = 'Cold_Archive'
        data = df[['BarTime', 'Open', 'High', 'Low', 'Close', 'Volume', 'Source']].values.tolist()
        
        hot_cursor.fast_executemany = True
        hot_cursor.executemany(f"INSERT INTO {sym} (BarTime, [Open], High, Low, [Close], Volume, Source) VALUES (?,?,?,?,?,?,?)", data)
        hot_cursor.commit()
        
        logging.info(f"✅ {sym}: {len(data)} satır aktarıldı (Limit: {limit}).")

    logging.info("🏁 HOT DB KURULUMU TAMAMLANDI.")

if __name__ == "__main__": build_hot_db()