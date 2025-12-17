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

# utils/9_Performans_Izleyici.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM
# Module: 9_Performans_Izleyici (Performance Monitor - FAANG Edition)
# Version: 2.0.0 (User Provided Logic + Dynamic Table Fix)
# GÖREVİ: Index kullanımını (Seeks/Scans) ve sorgu sürelerini milisaniye 
#         hassasiyetinde ölçer.
# =============================================================================

config.setup_logger("9_PERFORMANS_IZLEYICI")

class PerformanceMonitor:
    """Index performance monitoring and reporting."""
    
    def __init__(self):
        try:
            self.cold_conn = pyodbc.connect(config.get_connection_string(config.COLD_DB_NAME))
            self.hot_conn = pyodbc.connect(config.get_connection_string(config.HOT_DB_NAME))
        except Exception as e:
            logging.error(f"❌ Veritabanı Bağlantı Hatası: {e}")
            sys.exit(1)
        
    def check_index_usage(self) -> Dict[str, Dict]:
        """SQL Server'ın kendi istatistiklerinden Index kullanımını çeker."""
        query = """
        SELECT 
            OBJECT_NAME(ius.object_id) as TableName,
            i.name as IndexName,
            ius.user_seeks,
            ius.user_scans,
            ius.user_lookups,
            ius.user_updates,
            ius.last_user_seek
        FROM sys.dm_db_index_usage_stats ius
        INNER JOIN sys.indexes i ON ius.object_id = i.object_id AND ius.index_id = i.index_id
        WHERE ius.database_id = DB_ID()
            AND i.name LIKE 'IX_%'
        ORDER BY ius.user_seeks + ius.user_scans DESC
        """
        
        results = {}
        try:
            cursor = self.cold_conn.cursor()
            cursor.execute(query)
            for row in cursor.fetchall():
                key = f"{row.TableName}.{row.IndexName}"
                results[key] = {
                    'seeks': row.user_seeks,
                    'scans': row.user_scans,
                    'lookups': row.user_lookups,
                    'updates': row.user_updates,
                    'last_used': row.last_user_seek
                }
            cursor.close()
        except Exception as e:
            logging.error(f"⚠️ Index istatistikleri alınamadı: {e}")
        
        return results
    
    def get_active_tables(self, limit=5):
        """Hot DB'deki gerçek tabloları dinamik olarak bulur."""
        try:
            query = "SELECT TOP 5 TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'F_%_M%'"
            return pd.read_sql(query, self.hot_conn)['TABLE_NAME'].tolist()
        except:
            return []

    def measure_query_performance(self) -> Tuple[float, float]:
        """Sağlık denetçisi sorgusunun hızını test eder."""
        
        # 1. COLD DB TESTİ
        cold_query = f"""
        WITH Gaps AS (
            SELECT Symbol, BarTime, 
                   LAG(BarTime) OVER(PARTITION BY Symbol ORDER BY BarTime) as Prev
            FROM {config.COLD_TABLE}
        )
        SELECT COUNT(*) as GapCount
        FROM Gaps
        WHERE DATEDIFF(SECOND, Prev, BarTime) > 65
        """
        
        logging.info("   ⏱️  Cold DB Benchmark Başlıyor...")
        start_time = time.time()
        try:
            cursor = self.cold_conn.cursor()
            cursor.execute(cold_query)
            cursor.fetchone()
            cursor.close()
        except Exception as e:
            logging.error(f"Cold DB Hatası: {e}")
            
        cold_duration = time.time() - start_time
        
        # 2. HOT DB TESTİ (Dinamik Tablolarla)
        hot_duration = 0
        sample_tables = self.get_active_tables(5) # Otomatik bul
        
        if not sample_tables:
            logging.warning("   ⚠️ Hot DB'de test edilecek tablo bulunamadı.")
            return cold_duration, 0.0

        logging.info(f"   ⏱️  Hot DB Benchmark ({len(sample_tables)} tablo)...")
        
        total_time = 0
        for table in sample_tables:
            hot_query = f"""
            WITH Gaps AS (
                SELECT BarTime, LAG(BarTime) OVER(ORDER BY BarTime) as Prev
                FROM [{table}]
            )
            SELECT COUNT(*) as GapCount
            FROM Gaps
            WHERE DATEDIFF(SECOND, Prev, BarTime) > 65
            """
            
            t_start = time.time()
            try:
                cursor = self.hot_conn.cursor()
                cursor.execute(hot_query)
                cursor.fetchone()
                cursor.close()
            except: pass
            total_time += (time.time() - t_start)
        
        if len(sample_tables) > 0:
            hot_duration = total_time / len(sample_tables)  # Ortalama
        
        return cold_duration, hot_duration
    
    def generate_report(self):
        """Performans raporunu oluşturur."""
        logging.info("\n📊 MEDUSA PERFORMANS KARNESİ OLUŞTURULUYOR...")
        
        # Index Kullanımı
        index_usage = self.check_index_usage()
        
        if index_usage:
            logging.info(f"\n📈 AKTİF KULLANILAN INDEXLER ({len(index_usage)} adet):")
            for idx, stats in index_usage.items():
                usage = stats['seeks'] + stats['scans']
                if usage > 0:
                    logging.info(f"   🔹 {idx}: {usage} İşlem (Seek: {stats['seeks']} | Scan: {stats['scans']})")
        else:
            logging.warning("\n⚠️ Henüz Index istatistiği oluşmamış (Sistem yeni olabilir).")
        
        # Sorgu Hızı
        cold_time, hot_time = self.measure_query_performance()
        
        logging.info(f"\n⚡ HIZ TESTİ SONUÇLARI:")
        logging.info(f"   • Cold DB Gap Sorgusu : {cold_time:.4f} sn (Hedef: < 1.0 sn)")
        logging.info(f"   • Hot DB Gap Sorgusu  : {hot_time:.4f} sn (Ortalama)")
        
        # Karşılaştırma (Eski vs Yeni)
        baseline_cold = 47.0  # Indexsiz Hali
        baseline_hot = 2.1    # Indexsiz Hali
        
        imp_cold = (baseline_cold / cold_time) if cold_time > 0.001 else 0
        
        logging.info(f"\n🚀 İYİLEŞME ORANI:")
        if imp_cold > 1:
            logging.info(f"   ✅ Cold DB: {imp_cold:.1f}x KAT daha hızlı!")
        else:
            logging.info("   ⚠️ Henüz belirgin bir hızlanma ölçülemedi (Veri az olabilir).")

    def __del__(self):
        try:
            self.cold_conn.close()
            self.hot_conn.close()
        except: pass

if __name__ == "__main__":
    monitor = PerformanceMonitor()
    monitor.generate_report()