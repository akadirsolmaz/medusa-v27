# utils/1_Arsiv_Yukleyici.py
# =============================================================================
# Modül: 1_Arsiv_Yukleyici (Tedarikçi)
# GÖREVİ: Excel/CSV dosyalarını okur, isimlendirme protokolüne uygun olarak
#         (F_THYAO_M1 / F_THYAO_M5) Cold DB'ye yükler.
# ÇALIŞMA ZAMANI: MANUEL (Sadece dışarıdan toplu veri geldiğinde).
# =============================================================================

import pandas as pd
import pyodbc
import os
import sys
import glob
import logging
from datetime import datetime, timedelta

# Config Erişim Ayarı
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import medusa_ayar as config

config.setup_logger("1_ARSIV_YUKLEYICI")

def generate_protocol_symbol(filename):
    """Dosya adını MEDUSA protokolüne (F_ROOT_M1/M5) çevirir."""
    base = os.path.splitext(filename)[0].upper()
    
    if "1DK" in base or "1M" in base:
        tf = "M1"
        clean = base.replace("_1DK", "").replace("1DK", "").replace("_1M", "")
    elif "5DK" in base or "5M" in base:
        tf = "M5"
        clean = base.replace("_5DK", "").replace("5DK", "").replace("_5M", "")
    else:
        tf = "M1"; clean = base

    if clean.startswith("F") and len(clean) > 4 and not clean.startswith("F_"): 
        clean = "F_" + clean[1:]
    if not clean.startswith("F_"): 
        clean = "F_" + clean

    return f"{clean}_{tf}"

def import_file(cursor, file_path, timezone_shift):
    filename = os.path.basename(file_path)
    db_symbol = generate_protocol_symbol(filename)
    
    logging.info(f"📂 Okunuyor: {filename} -> Hedef: {db_symbol}")

    try:
        if file_path.endswith('.csv'): df = pd.read_csv(file_path)
        else: df = pd.read_excel(file_path)
        
        df.columns = [c.strip().lower() for c in df.columns]
        
        # Tarih Parse
        if 'tarih' in df.columns: df['BarTime'] = pd.to_datetime(df['tarih'])
        elif 'date' in df.columns: df['BarTime'] = pd.to_datetime(df['date'])
        else: return

        # Zaman Kaydırma (Varsa)
        if timezone_shift != 0:
            df['BarTime'] = df['BarTime'] + timedelta(hours=timezone_shift)

        # Kolon Eşleme
        col_map = {'acilis': 'Open', 'yuksek': 'High', 'dusuk': 'Low', 'kapanis': 'Close', 'hacimlot': 'Volume', 'open': 'Open', 'high': 'High', 'low': 'Low', 'close': 'Close', 'volume': 'Volume'}
        for ex, sql in col_map.items():
            if ex in df.columns: df[sql] = df[ex]

        # Tip Zorlama
        df['Volume'] = df['Volume'].fillna(0).astype(int)
        df['Open'] = df['Open'].astype(float)
        
        records = []
        tag = f"Excel_Import_{datetime.now().strftime('%Y%m%d')}"
        for _, row in df.iterrows():
            records.append((db_symbol, row['BarTime'], row['Open'], row['High'], row['Low'], row['Close'], int(row['Volume']), tag))

        cursor.fast_executemany = False 
        cursor.executemany(f"INSERT INTO {config.COLD_TABLE} (Symbol, BarTime, [Open], [High], [Low], [Close], Volume, Source, InsertDate) VALUES (?, ?, ?, ?, ?, ?, ?, ?, GETDATE())", records)
        
        logging.info(f"   ✅ Kaydedildi: {len(records)} satır.")

    except Exception as e:
        logging.error(f"   ❌ Hata: {e}")

if __name__ == "__main__":
    conn = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME), autocommit=True)
    cursor = conn.cursor()
    
    path = input(f"📂 Klasör Yolu: ").strip().strip('"')
    try: shift = int(input("🌍 Saat Farkı (Enter=0): ") or 0)
    except: shift = 0
    
    for f in glob.glob(os.path.join(path, "*.xlsx")) + glob.glob(os.path.join(path, "*.csv")):
        if "~$" not in f: import_file(cursor, f, shift)
    
    conn.close()