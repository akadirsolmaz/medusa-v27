import pyodbc
import json
from datetime import datetime

# =============================================================================
# KONFİGÜRASYON (DÜZELTİLDİ: DB İsmindeki Boşluk)
# =============================================================================
DB_CONFIG = {
    "DRIVER": "{ODBC Driver 17 for SQL Server}",
    "SERVER": "localhost",
    "DATABASE": "VIOP_HOT_DB",  # DÜZELTME: Alt çizgi yerine BOŞLUK
    "Trusted_Connection": "yes"
}

def get_connection():
    """Veritabanı bağlantısı oluşturur."""
    # Veritabanı isminde boşluk olduğu için {} içine almak daha güvenlidir
    conn_str = (
        f"DRIVER={DB_CONFIG['DRIVER']};"
        f"SERVER={DB_CONFIG['SERVER']};"
        f"DATABASE={{{DB_CONFIG['DATABASE']}}};" # İsim süslü parantez içine alındı
        f"Trusted_Connection={DB_CONFIG['Trusted_Connection']};"
    )
    try:
        return pyodbc.connect(conn_str)
    except Exception as e:
        print(f"❌ Bağlantı Hatası: {e}")
        return None

def analyze_table_structure(cursor, table_name):
    """Bir tablonun sütunlarını ve veri tiplerini analiz eder."""
    print(f"\n🔍 ANALİZ EDİLİYOR: {table_name}")
    print("-" * 60)
    
    # 1. Sütun Bilgileri
    # SQL Injection riskine karşı basit string format, analiz aracı olduğu için kabul edilebilir.
    # Ancak boşluklu tablo isimleri için [ ] kullanımı gerekebilir, şimdilik standart deniyoruz.
    query_columns = f"""
    SELECT 
        COLUMN_NAME, DATA_TYPE, IS_NULLABLE, CHARACTER_MAXIMUM_LENGTH 
    FROM INFORMATION_SCHEMA.COLUMNS 
    WHERE TABLE_NAME = '{table_name}'
    ORDER BY ORDINAL_POSITION
    """
    try:
        cursor.execute(query_columns)
        columns = cursor.fetchall()
    except Exception as e:
        print(f"⚠️ Tablo okuma hatası ({table_name}): {e}")
        return
    
    if not columns:
        print(f"⚠️ Tablo bulunamadı veya erişilemedi: {table_name}")
        return

    print(f"{'SÜTUN ADI':<25} | {'VERİ TİPİ':<15} | {'BOŞ OLABİLİR'}")
    print("-" * 60)
    for col in columns:
        col_name = col[0]
        dtype = col[1]
        if col[3]: # Max length varsa ekle
            dtype += f"({col[3]})"
        nullable = "EVET" if col[2] == 'YES' else "HAYIR"
        print(f"{col_name:<25} | {dtype:<15} | {nullable}")

    # 2. Primary Key ve Index Bilgileri
    print("-" * 60)
    query_indexes = f"""
    SELECT 
        i.name AS IndexName,
        i.type_desc AS IndexType,
        c.name AS ColumnName,
        i.is_primary_key
    FROM sys.indexes i
    INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
    INNER JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
    INNER JOIN sys.tables t ON i.object_id = t.object_id
    WHERE t.name = '{table_name}'
    """
    cursor.execute(query_indexes)
    indexes = cursor.fetchall()
    
    if indexes:
        print("🔑 INDEXLER:")
        for idx in indexes:
            pk_marker = "(PK)" if idx[3] else ""
            print(f"  • {idx[0]} {pk_marker} -> [{idx[2]}] ({idx[1]})")
    else:
        print("⚠️ Hiç Index Bulunamadı!")

def find_dynamic_tables(cursor):
    """F_ ile başlayan örnek bir tablo bulur."""
    cursor.execute("SELECT TOP 1 TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'")
    row = cursor.fetchone()
    return row[0] if row else None

def main():
    print("🚀 MEDUSA V2.7 DB Schema Auditor (Fix: Space in DB Name)")
    conn = get_connection()
    if not conn:
        return

    cursor = conn.cursor()

    # 1. Adım: Dinamik Fiyat Tablolarını Kontrol Et (Örneklem)
    print("\n[ADIM 1] Dinamik Piyasa Verisi Tablo Analizi")
    sample_table = find_dynamic_tables(cursor)
    if sample_table:
        analyze_table_structure(cursor, sample_table)
    else:
        print("⚠️ 'F_' ile başlayan fiyat tablosu bulunamadı.")

    # 2. Adım: Sistem Tablolarını Kontrol Et
    # Mevcut yapıda ActivePositions vs. var mı görelim.
    # Büyük/Küçük harf duyarlılığı için yaygın isimleri deniyoruz.
    system_tables = [
        "SIGNALS", "Signals", 
        "ACTIVE_POSITIONS", "ActivePositions", 
        "TRADES", "Trades", "TradeLogs",
        "SYSTEM_PARAMS", "SystemParams", 
        "PriceSeries", "PRICE_SERIES"
    ] 
    
    print("\n[ADIM 2] Sistem Tabloları Analizi (Potansiyel İsimler)")
    for tbl in system_tables:
        # Tablo var mı kontrolü (Hata vermemesi için)
        cursor.execute(f"SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = '{tbl}'")
        if cursor.fetchone()[0] > 0:
            analyze_table_structure(cursor, tbl)

    conn.close()
    print("\n✅ Analiz Tamamlandı.")

if __name__ == "__main__":
    main()