# utils/6_Tarih_Kontrol.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 6_Tarih_Kontrol (Date Verifier)
# GÖREVİ: Hot ve Cold DB'deki en son veri tarihlerini raporlar.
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
except ImportError:
    import medusa_ayar as config
    COLD_DB_NAME = config.COLD_DB_NAME
    HOT_DB_NAME = config.HOT_DB_NAME
    COLD_TABLE = config.COLD_TABLE
    get_connection_string = config.get_connection_string

def check_dates():
    print("\n" + "="*60)
    print(f"📅 TARİH KONTROL RAPORU - {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("="*60)

    # ---------------------------------------------------------
    # 1. COLD DB (ARŞİV) KONTROLÜ
    # ---------------------------------------------------------
    print(f"\n🧊 COLD DB ({COLD_DB_NAME}) ANALİZİ:")
    try:
        conn = pyodbc.connect(get_connection_string(COLD_DB_NAME))
        
        # Tüm sembollerin son tarihini tek sorguda çek
        sql = f"""
            SELECT Symbol, MAX(BarTime) as LastDate 
            FROM {COLD_TABLE} 
            GROUP BY Symbol 
            ORDER BY LastDate ASC -- En eskileri önce göster (Sorunluları)
        """
        df_cold = pd.read_sql(sql, conn)
        
        if df_cold.empty:
            print("   ⚠️ Arşiv boş!")
        else:
            print(f"   📂 Toplam Sembol: {len(df_cold)}")
            print("-" * 50)
            print(f"   {'SEMBOL':<15} | {'SON TARİH':<20}")
            print("-" * 50)
            
            # İlk 5 (En eski tarihli olanlar - Sorunlu muhtemel)
            for _, row in df_cold.head(5).iterrows():
                print(f"   {row['Symbol']:<15} | {str(row['LastDate'])}")
            print("   ... (Listelenenler en eski tarihli olanlardır)")
            
            # İstatistik
            min_date = df_cold['LastDate'].min()
            max_date = df_cold['LastDate'].max()
            print(f"\n   📉 En Eski Veri Kapanışı: {min_date}")
            print(f"   📈 En Yeni Veri Kapanışı: {max_date}")
            
        conn.close()
    except Exception as e:
        print(f"   ❌ Hata: {e}")

    # ---------------------------------------------------------
    # 2. HOT DB (CANLI) KONTROLÜ
    # ---------------------------------------------------------
    print(f"\n🔥 HOT DB ({HOT_DB_NAME}) ANALİZİ:")
    try:
        conn = pyodbc.connect(get_connection_string(HOT_DB_NAME))
        
        # Tablo listesini al
        tables = pd.read_sql("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE'", conn)['TABLE_NAME'].tolist()
        
        results = []
        for tbl in tables:
            try:
                # Her tablonun son tarihini çek
                last_dt = pd.read_sql(f"SELECT MAX(BarTime) as LastDate FROM [{tbl}]", conn).iloc[0]['LastDate']
                results.append({'Symbol': tbl, 'LastDate': last_dt})
            except:
                pass
        
        df_hot = pd.DataFrame(results).sort_values('LastDate', ascending=True)

        if df_hot.empty:
            print("   ⚠️ Hot DB boş!")
        else:
            print(f"   📂 Toplam Sembol: {len(df_hot)}")
            print("-" * 50)
            print(f"   {'SEMBOL':<15} | {'SON TARİH':<20}")
            print("-" * 50)
            
            # İlk 5 (En eski tarihli olanlar)
            for _, row in df_hot.head(5).iterrows():
                print(f"   {row['Symbol']:<15} | {str(row['LastDate'])}")
            
            # Son 5 (En güncel olanlar - Görmek için)
            print("   ...")
            for _, row in df_hot.tail(5).iterrows():
                print(f"   {row['Symbol']:<15} | {str(row['LastDate'])}")

            print(f"\n   🔥 ÖZET: Hot DB'deki veriler {df_hot['LastDate'].min()} ile {df_hot['LastDate'].max()} arasındadır.")

        conn.close()
    except Exception as e:
        print(f"   ❌ Hata: {e}")

    print("\n" + "="*60)

if __name__ == "__main__":
    check_dates()