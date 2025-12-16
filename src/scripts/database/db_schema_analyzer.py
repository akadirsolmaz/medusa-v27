"""
MEDUSA - Database Schema Analyzer
Dosya Yolu: src/scripts/database/db_schema_analyzer.py
Amaç: MEDUSA V2.7 projesinin SQL Server veritabanının tam şemasını, indekslerini ve örnek verilerini analiz ederek rapor üretmek.

KULLANIM BİLGİSİ:
    Çalıştırma Komutu: python scripts/db_schema_analyzer.py
    Çalışma Kök Dizini: src/ (proje ana dizini)
    Gerektirdiği Ortam: MEDUSA Python sanal ortamı (Python 3.12)
    Bağımlılıklar: pyodbc, datetime (standart kütüphane)

GİRDİ:
    - Komut satırı argümanı YOK
    - Script içinde tanımlı SQL Server bağlantı bilgileri (değiştirilmesi gerekir)
    - Ortam değişkeni: Yok (şu an için hard-coded bağlantı bilgisi kullanıyor)

ÇIKTI:
    1. Konsol çıktısı: Veritabanı şemasının detaylı analizi
    2. Dosya çıktısı: database_schema_report.txt (proje kök dizininde oluşturulur)

ÖNEMLİ NOTLAR/KISITLAR:
    1. Scripti çalıştırmadan ÖNCE bağlantı bilgilerini güncellemelisiniz (server, database, authentication method)
    2. Bu script SADECE OKUMA işlemi yapar, veritabanında hiçbir değişiklik yapmaz.
    3. Windows Authentication kullanıyorsanız, SQL Server'ın "Trusted_Connection" özelliğinin aktif olduğundan emin olun.
    4. Eğer "VIOP_HOT_DB" dışında bir veritabanı kullanıyorsanız, database değişkenini güncellemelisiniz.

DEĞİŞİKLİK KAYDI:
    2025-01-15 - v1.0 - MedusaAI - İlk sürüm, tam şema analizi ve raporlama
    2025-01-15 - v1.1 - MedusaAI - Protokol uyumlu başlık eklendi, çalıştırma talimatları netleştirildi
"""

import pyodbc
from datetime import datetime

# ================================
# 1. KULLANICI AYARLARI - BU BÖLÜMÜ DEĞİŞTİRİN!
# ================================
# Bu bölümdeki değerleri kendi SQL Server kurulumunuza göre düzenleyin

SERVER = 'localhost'            # SQL Server adresi veya IP
DATABASE = 'VIOP_HOT_DB'   # Veritabanı adı
USE_WINDOWS_AUTH = True         # True: Windows Authentication, False: SQL Authentication

# Eğer SQL Authentication kullanıyorsanız (USE_WINDOWS_AUTH = False):
SQL_USERNAME = 'your_db_username'  # SQL kullanıcı adı
SQL_PASSWORD = 'your_db_password'  # SQL şifresi

# ================================
# 2. BAĞLANTI KURULUMU
# ================================
def create_connection():
    """SQL Server bağlantısı oluşturur ve bağlantı nesnesini döndürür."""
    if USE_WINDOWS_AUTH:
        connection_string = (
            f'DRIVER={{SQL Server}};'
            f'SERVER={SERVER};'
            f'DATABASE={DATABASE};'
            f'Trusted_Connection=yes;'
        )
    else:
        connection_string = (
            f'DRIVER={{SQL Server}};'
            f'SERVER={SERVER};'
            f'DATABASE={DATABASE};'
            f'UID={SQL_USERNAME};'
            f'PWD={SQL_PASSWORD};'
        )
    
    try:
        conn = pyodbc.connect(connection_string)
        print(f"✅ Bağlantı başarılı: {SERVER}/{DATABASE}")
        return conn
    except pyodbc.Error as e:
        print(f"❌ Bağlantı hatası: {e}")
        print("\n🔎 SORUN GİDERME:")
        print("1. SQL Server'ın çalıştığından emin olun")
        print("2. Sunucu adını/IP'sini kontrol edin")
        print("3. Authentication metodunu kontrol edin")
        print("4. Veritabanı adını doğrulayın")
        print(f"5. Kullanılan bağlantı dizesi: {connection_string[:80]}...")
        return None

# ================================
# 3. ANALİZ FONKSİYONLARI
# ================================
def get_database_schema(conn):
    """Tüm kullanıcı tablolarını, sütunlarını, PK'larını ve indekslerini getirir."""
    cursor = conn.cursor()
    report_sections = []
    
    # Tüm tabloları listele
    cursor.execute("""
        SELECT TABLE_SCHEMA, TABLE_NAME 
        FROM INFORMATION_SCHEMA.TABLES 
        WHERE TABLE_TYPE = 'BASE TABLE'
        ORDER BY TABLE_SCHEMA, TABLE_NAME
    """)
    tables = cursor.fetchall()
    
    report_sections.append(f"📊 VERİTABANI ŞEMA ANALİZİ")
    report_sections.append(f"Toplam {len(tables)} tablo bulundu\n")
    
    for table_schema, table_name in tables:
        full_table_name = f"[{table_schema}].[{table_name}]"
        
        # Tablo başlığı
        report_sections.append(f"{'='*70}")
        report_sections.append(f"📁 TABLO: {full_table_name}")
        report_sections.append(f"{'='*70}")
        
        # Sütun bilgileri
        cursor.execute("""
            SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE, 
                   CHARACTER_MAXIMUM_LENGTH, COLUMN_DEFAULT
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ?
            ORDER BY ORDINAL_POSITION
        """, table_schema, table_name)
        
        columns = cursor.fetchall()
        report_sections.append("\n  📋 SÜTUNLAR:")
        for col_name, data_type, nullable, max_len, default_val in columns:
            length = f"({max_len})" if max_len else ""
            default = f" DEFAULT {default_val}" if default_val else ""
            report_sections.append(f"    • {col_name:30} {data_type}{length:10} "
                                 f"{nullable:8}{default}")
        
        # Primary Key bilgisi
        cursor.execute("""
            SELECT COLUMN_NAME
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
            WHERE OBJECTPROPERTY(OBJECT_ID(CONSTRAINT_SCHEMA + '.' + CONSTRAINT_NAME), 'IsPrimaryKey') = 1
                AND TABLE_SCHEMA = ? AND TABLE_NAME = ?
        """, table_schema, table_name)
        
        pk_columns = [row[0] for row in cursor.fetchall()]
        if pk_columns:
            report_sections.append(f"\n  🔑 PRIMARY KEY: {', '.join(pk_columns)}")
        
        # İndeks bilgileri
        cursor.execute("""
            SELECT i.name, i.type_desc, i.is_unique,
                   STUFF((
                       SELECT ', ' + COL_NAME(ic.object_id, ic.column_id)
                       FROM sys.index_columns ic
                       WHERE ic.object_id = i.object_id 
                           AND ic.index_id = i.index_id
                           AND ic.is_included_column = 0
                       ORDER BY ic.key_ordinal
                       FOR XML PATH('')
                   ), 1, 2, '') AS columns
            FROM sys.indexes i
            JOIN sys.tables t ON t.object_id = i.object_id
            JOIN sys.schemas s ON s.schema_id = t.schema_id
            WHERE i.type > 0 AND t.name = ? AND s.name = ?
                AND i.is_primary_key = 0
            ORDER BY i.type_desc, i.name
        """, table_name, table_schema)
        
        indexes = cursor.fetchall()
        if indexes:
            report_sections.append("\n  🗂️  İNDEKSLER:")
            for name, type_desc, is_unique, columns in indexes:
                unique = "UNIQUE " if is_unique else ""
                report_sections.append(f"    • {unique}{type_desc}: {name} ({columns})")
        
        report_sections.append("")  # Boş satır
    
    return "\n".join(report_sections)

def get_system_configuration(conn):
    """SystemParams tablosundaki konfigürasyon parametrelerini getirir."""
    cursor = conn.cursor()
    report = ["\n🔧 SİSTEM KONFİGÜRASYONU (SystemParams)"]
    
    try:
        cursor.execute("""
            SELECT ParamName, ParamValue, Description 
            FROM SystemParams 
            ORDER BY ParamName
        """)
        params = cursor.fetchall()
        
        if params:
            for name, value, desc in params:
                desc_text = f"  # {desc}" if desc else ""
                report.append(f"  • {name:30} = {value:20} {desc_text}")
        else:
            report.append("  (Tablo boş veya bulunamadı)")
    except Exception as e:
        report.append(f"  (Sorgu hatası: {str(e)[:50]}...)")
    
    return "\n".join(report)

def get_table_statistics(conn):
    """Tablo istatistiklerini ve kayıt sayılarını getirir."""
    cursor = conn.cursor()
    report = ["\n📈 TABLO İSTATİSTİKLERİ"]
    
    cursor.execute("""
        SELECT 
            QUOTENAME(s.name) + '.' + QUOTENAME(t.name) AS TableName,
            SUM(p.rows) AS RowCount,
            SUM(a.total_pages) * 8 / 1024 AS SizeMB
        FROM sys.tables t
        JOIN sys.schemas s ON t.schema_id = s.schema_id
        JOIN sys.partitions p ON t.object_id = p.object_id
        JOIN sys.allocation_units a ON p.partition_id = a.container_id
        WHERE p.index_id IN (0, 1)
        GROUP BY s.name, t.name
        ORDER BY RowCount DESC
    """)
    
    stats = cursor.fetchall()
    if stats:
        report.append(f"{'Tablo':40} {'Kayıt':>10} {'Boyut (MB)':>12}")
        report.append("-" * 65)
        for table_name, row_count, size_mb in stats:
            report.append(f"{table_name:40} {row_count:10,} {size_mb:12.1f}")
    else:
        report.append("  (İstatistik alınamadı)")
    
    return "\n".join(report)

# ================================
# 4. ANA PROGRAM
# ================================
def main():
    """Ana program akışı."""
    print("=" * 70)
    print("MEDUSA - Database Schema Analyzer")
    print("=" * 70)
    
    # Bağlantıyı kur
    conn = create_connection()
    if not conn:
        return
    
    try:
        # Rapor bölümlerini oluştur
        report_content = []
        report_content.append("MEDUSA V2.7 - VERİTABANI ŞEMA RAPORU")
        report_content.append(f"Oluşturulma: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report_content.append(f"Veritabanı: {SERVER}/{DATABASE}")
        report_content.append("=" * 70)
        
        # Şema analizi
        print("\n📊 Veritabanı şeması analiz ediliyor...")
        report_content.append(get_database_schema(conn))
        
        # Sistem konfigürasyonu
        print("🔧 Sistem konfigürasyonu okunuyor...")
        report_content.append(get_system_configuration(conn))
        
        # İstatistikler
        print("📈 Tablo istatistikleri hesaplanıyor...")
        report_content.append(get_table_statistics(conn))
        
        # Raporu birleştir
        full_report = "\n".join(report_content)
        
        # Konsola yazdır
        print("\n" + full_report)
        
        # Dosyaya kaydet
        output_file = "database_schema_report.txt"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(full_report)
        
        print(f"\n✅ Rapor başarıyla oluşturuldu: {output_file}")
        print(f"📁 Dosya yolu: {output_file}")
        
    finally:
        # Bağlantıyı kapat
        conn.close()
        print("\n🔒 Veritabanı bağlantısı kapatıldı.")

# ================================
# 5. PROGRAM GİRİŞ NOKTASI
# ================================
if __name__ == "__main__":
    # Çalıştırma kök dizini kontrolü (opsiyonel ama faydalı)
    import os
    expected_files = ['src', 'scripts', 'requirements.txt']
    
    if not all(os.path.exists(item) for item in expected_files):
        print("⚠️  UYARI: Beklenen proje yapısı bulunamadı.")
        print("   Script'in 'GMN_V27_System/' kök dizininden çalıştırıldığından emin olun.")
        print("   Devam etmek istiyor musunuz? (e/h): ", end="")
        if input().lower() != 'e':
            print("İşlem kullanıcı tarafından iptal edildi.")
            exit()
    
    main()

