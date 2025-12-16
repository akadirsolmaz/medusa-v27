import pyodbc

# Standart bağlantı ayarları
server = 'localhost' 
driver = '{ODBC Driver 17 for SQL Server}'

print(f"📡 Sunucuya bağlanılıyor: {server}...")

try:
    # Önce MASTER veritabanına bağlanıp listeyi çekelim
    conn_str = f'DRIVER={driver};SERVER={server};DATABASE=master;Trusted_Connection=yes;'
    conn = pyodbc.connect(conn_str)
    cursor = conn.cursor()
    
    print("✅ Sunucu bağlantısı BAŞARILI! (Master DB)")
    
    print("\n📂 Mevcut Veritabanları:")
    print("-" * 30)
    cursor.execute("SELECT name FROM sys.databases WHERE name NOT IN ('master', 'tempdb', 'model', 'msdb')")
    dbs = cursor.fetchall()
    
    found_target = False
    for db in dbs:
        print(f" - {db[0]}")
        if "VIOP" in db[0] or "PAIR" in db[0]:
            found_target = True
            
    print("-" * 30)
    
    if not found_target:
        print("⚠️ 'VIOP' veya 'PAIR' içeren bir veritabanı bulunamadı.")
        print("   Lütfen GMN_V27_System içindeki ayarları kontrol edin.")
    
    conn.close()

except Exception as e:
    print(f"\n❌ BAĞLANTI HATASI:\n{e}")
    print("\nOlası Sebepler:")
    print("1. SQL Server servisi çalışmıyor olabilir.")
    print("2. 'localhost' yerine 'SOLMAZ_VICTUS' yazmanız gerekebilir.")