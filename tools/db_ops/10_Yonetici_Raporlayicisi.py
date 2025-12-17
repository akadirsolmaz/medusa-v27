import os
import sys

# ✅ IMPORT ORDER FIX - Root path'i ekle
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)


# ✅ UTILS IMPORT
try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string
    )
    
    logger = MedusaLogger.get_logger(__name__)
    
except ImportError as e:
    print(f"❌ utils import hatası: {e}")
    # Emergency fallback
    import medusa_ayar as config
    import logging
    logger = logging.getLogger(__name__)

# utils/10_Yonetici_Raporlayicisi.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 10_Yonetici_Raporlayicisi (Executive Reporter - Syntax Perfect)
# Version: 2.5.8 (Final Syntax Correction)
# GÜNCELLEME: Pylance hataları için try-except blokları alt alta açıldı.
# =============================================================================

# Uyarıları Sustur
warnings.filterwarnings('ignore', category=UserWarning)

config.setup_logger("10_YONETICI_RAPORLAYICISI (v2.5.8)")

class DatabaseManager:
    """Gelişmiş veritabanı bağlantı yöneticisi."""
    @staticmethod
    def get_connection(db_name: str, timeout: int = 60) -> Optional[pyodbc.Connection]:
        try:
            conn_str = f"{config.get_connection_string(db_name)}Connection Timeout={timeout};"
            return pyodbc.connect(conn_str)
        except pyodbc.Error as e:
            logging.error(f"❌ Veritabanı bağlantı hatası ({db_name}): {e}")
            return None

def get_valid_output_path(filename):
    """Masaüstü yolunu güvenli bir şekilde bulur."""
    user_home = os.path.expanduser("~")
    paths = [
        os.path.join(user_home, "OneDrive", "Desktop"),
        os.path.join(user_home, "OneDrive", "Masaüstü"),
        os.path.join(user_home, "Desktop"),
        os.path.join(user_home, "Masaüstü"),
        os.path.join(user_home, "Documents"),
        os.getcwd()
    ]
    for p in paths:
        if os.path.exists(p):
            return os.path.join(p, filename)
    return filename 

def generate_enhanced_report() -> Tuple[bool, str]:
    logging.info("📊 DETAYLI PERFORMANS RAPORU HAZIRLANIYOR (v2.5.8)...")
    
    conn_cold = None
    conn_hot = None
    report_path = ""
    
    try:
        # 1. BAĞLANTI
        conn_cold = DatabaseManager.get_connection(config.COLD_DB_NAME, timeout=60)
        if not conn_cold: return False, "Cold DB bağlantısı başarısız"
        
        # Dosya Yolu
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"MEDUSA_Rapor_{timestamp}.xlsx"
        report_path = get_valid_output_path(filename)
        
        with pd.ExcelWriter(report_path, engine='openpyxl') as writer:
            
            # --- RAPOR 1: INDEX ---
            logging.info("   QUERY 1: Index Sağlığı...")
            sql_index = """
            SELECT TOP 50 OBJECT_NAME(i.object_id) as Tablo, i.name as Index_Adi,
            us.user_seeks, us.user_scans, us.last_user_seek, ps.avg_fragmentation_in_percent
            FROM sys.indexes i
            LEFT JOIN sys.dm_db_index_usage_stats us ON i.object_id=us.object_id AND i.index_id=us.index_id AND us.database_id=DB_ID()
            LEFT JOIN sys.dm_db_index_physical_stats(DB_ID(), NULL, NULL, NULL, 'LIMITED') ps ON i.object_id=ps.object_id AND i.index_id=ps.index_id
            WHERE i.name LIKE 'IX_%' ORDER BY us.user_seeks DESC
            """
            df_index = pd.read_sql(sql_index, conn_cold)
            if not df_index.empty: df_index.to_excel(writer, sheet_name='Index_Sagligi', index=False)
            
            # --- RAPOR 2: GAP (365 GÜN) ---
            logging.info("   QUERY 2: Gap Analizi (Son 365 Gün)...")
            
            sql_gap = f"""
            WITH RecentData AS (
                SELECT Symbol, BarTime FROM {config.COLD_TABLE} WITH (INDEX(IX_MarketData_Symbol_BarTime))
                WHERE BarTime > DATEADD(DAY, -365, GETDATE())
            ),
            GapData AS (
                SELECT Symbol, DATEDIFF(SECOND, LAG(BarTime) OVER(PARTITION BY Symbol ORDER BY BarTime), BarTime) as Gap_Saniye
                FROM RecentData
            )
            SELECT Symbol, COUNT(*) as Toplam_Bar,
            SUM(CASE WHEN Gap_Saniye > ? THEN 1 ELSE 0 END) as Gap_Sayisi,
            MAX(CASE WHEN Gap_Saniye > ? THEN Gap_Saniye ELSE NULL END) as En_Buyuk_Gap_Sn
            FROM GapData GROUP BY Symbol HAVING SUM(CASE WHEN Gap_Saniye > ? THEN 1 ELSE 0 END) > 0
            ORDER BY Gap_Sayisi DESC
            """
            thresh = config.GAP_THRESHOLDS.get('M1', 65)
            df_gap = pd.read_sql(sql_gap, conn_cold, params=[thresh, thresh, thresh])
            if not df_gap.empty: df_gap.to_excel(writer, sheet_name='Gap_Analizi_365Gun', index=False)
            
            # --- RAPOR 3: HOT DB ---
            logging.info("   QUERY 3: Canlı Veritabanı...")
            conn_hot = DatabaseManager.get_connection(config.HOT_DB_NAME, timeout=30)
            if conn_hot:
                sql_hot = """
                SELECT TOP 50 t.NAME, p.rows, CAST(ROUND(((SUM(a.total_pages) * 8) / 1024.00), 2) AS NUMERIC(36, 2)) AS MB
                FROM sys.tables t
                INNER JOIN sys.indexes i ON t.OBJECT_ID = i.object_id
                INNER JOIN sys.partitions p ON i.object_id = p.object_id AND i.index_id = p.index_id
                INNER JOIN sys.allocation_units a ON p.partition_id = a.container_id
                WHERE t.NAME LIKE 'F_%' GROUP BY t.NAME, p.rows ORDER BY p.rows DESC
                """
                df_hot = pd.read_sql(sql_hot, conn_hot)
                if not df_hot.empty: df_hot.to_excel(writer, sheet_name='Canli_DB', index=False)

        file_size_mb = os.path.getsize(report_path) / (1024 * 1024)
        logging.info("-" * 60)
        logging.info(f"✅ RAPOR OLUŞTURULDU: {report_path}")
        logging.info(f"   💾 Boyut: {file_size_mb:.2f} MB")
        return True, report_path
        
    except Exception as e:
        logging.error(f"❌ Raporlama Hatası: {e}")
        return False, str(e)
    
    finally:
        # PYLANCE DÜZELTMESİ: Bloklar alt alta açıldı
        if conn_cold: 
            try: 
                conn_cold.close()
            except: 
                pass
        
        if conn_hot: 
            try: 
                conn_hot.close()
            except: 
                pass
        
        logging.info("🔒 Bağlantılar temizlendi.")

def benchmark_execution():
    print("\n⏱️  PERFORMANS TESTİ BAŞLATILIYOR...")
    start_time = time.time()
    success, result = generate_enhanced_report()
    duration = time.time() - start_time
    
    if success:
        print(f"\n🚀 TEST SONUCU: {duration:.2f} saniye")
        if duration < 20: print("   🏆 DERECE: MÜKEMMEL")
        elif duration < 45: print("   ✅ DERECE: İYİ")
        else: print("   ⚠️ DERECE: KABUL EDİLEBİLİR")
    else:
        print(f"\n❌ BAŞARISIZ: {result}")

if __name__ == "__main__":
    logging.info(f"🚀 MEDUSA Executive Reporter v2.5.8")
    if input("Rapor üretip performans testi yapılsın mı? (E/H): ").strip().upper() == 'E':
        benchmark_execution()