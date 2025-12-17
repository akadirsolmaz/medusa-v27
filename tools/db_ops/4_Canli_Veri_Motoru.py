# utils/4_Canli_Veri_Motoru.py - FIXED VERSION
# =============================================================================
# Modül: 4_Canli_Veri_Motoru (Real-Time Data Engine v2.7.0 - Clean Writer)
# DÜZELTME: Ham sembol isimlerini (F_GARAN1224) veritabanına yazarken 
#           normalize eder (F_GARAN). Çöp tablo oluşumunu engeller.
# =============================================================================

import os
import sys
import re  # Regex eklendi

# Root path setup
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.insert(0, parent_dir)

import MetaTrader5 as mt5
import pyodbc
import time
import traceback
from datetime import datetime
from typing import List, Optional, Tuple, Dict, Any

try:
    from utils import (
        config,
        MedusaLogger,
        get_connection_string,
        get_time_offset,
        mt5_to_local_time,
        bootstrap_system,
        get_time_calibration_info
    )
    logger = MedusaLogger.get_logger(__name__)
except ImportError:
    import medusa_ayar as config
    import logging
    logger = logging.getLogger("4_CANLI_VERI_MOTORU")

class LiveEngine:
    def __init__(self) -> None:
        self.conn_str: str = get_connection_string(config.HOT_DB_NAME)
        # DEĞİŞİKLİK 1: Liste yerine Dictionary kullanıyoruz
        # Key: MT5 Sembolü (F_THYAO1224), Value: DB Kökü (F_THYAO)
        self.symbol_map: Dict[str, str] = {} 
        
        self._mt5_initialized: bool = False
        self._cached_offset: Optional[int] = None
        self._offset_cache_ttl: int = 30
        self._last_offset_update: Optional[datetime] = None

    @property
    def time_offset(self) -> int:
        # (Bu kısım aynı kalıyor, offset yönetimi)
        now = datetime.now()
        if (self._cached_offset is not None and 
            self._last_offset_update is not None and
            (now - self._last_offset_update).total_seconds() < self._offset_cache_ttl):
            return self._cached_offset
        
        try:
            fresh_offset = get_time_offset()
            self._cached_offset = fresh_offset
            self._last_offset_update = now
            return fresh_offset
        except:
            return 10800

    def initialize(self) -> bool:
        """
        Initialize system and MT5 connection with SURGICAL SCANNING.
        """
        logger.info("🔌 MT5 Bağlantısı Kuruluyor...")
        
        try:
            if not mt5.initialize():
                error = mt5.last_error()
                logger.error(f"❌ MT5 Başlatılamadı: {error}")
                return False
            
            self._mt5_initialized = True
            
            # Merkezi Zamanın Durumu
            status = config.TIME_CALIBRATION_STATUS
            logger.info(f"⏳ MERKEZİ ZAMAN KONTROLÜ: {status}")
            logger.info(f"   ✅ Aktif Ofset: {self.time_offset} sn")
            
            # --- CERRAHİ TARAMA BAŞLANGICI ---
            logger.info("🎯 Cerrahi Tarama Başlıyor (Sadece Allowed Roots)...")
            
            allowed_roots = config.ALLOWED_ROOTS
            self.symbol_map = {} # Haritayı sıfırla
            total_scanned_roots = 0
            
            # Tüm piyasayı çekmek yerine (mt5.symbols_get()),
            # Sadece listemizdeki kökleri tek tek istiyoruz.
            for root in allowed_roots:
                # MT5'ten spesifik grup iste: "F_THYAO*" gibi
                group_pattern = f"F_{root}*"
                root_symbols = mt5.symbols_get(group=group_pattern)
                
                if root_symbols:
                    total_scanned_roots += 1
                    for symbol_obj in root_symbols:
                        raw_name = symbol_obj.name # Örn: F_THYAO1224
                        
                        # Filtre 1: M1/M5 tablolarını (kendimizi) okuma
                        if raw_name.endswith(("_M1", "_M5")):
                            continue
                            
                        # Filtre 2: Regex ile sağlamasını yap
                        match = re.match(r"F_([A-Z]+)\d+", raw_name)
                        if match:
                            detected_root = match.group(1)
                            # Kök gerçekten bizim istediğimiz mi?
                            if detected_root == root:
                                normalized_name = f"F_{root}"
                                self.symbol_map[raw_name] = normalized_name
                                mt5.symbol_select(raw_name, True)
            
            logger.info(f"🛡️ Hedeflenen Kök: {total_scanned_roots}")
            logger.info(f"🛡️ Aktif Kontrat Sayısı: {len(self.symbol_map)}")
            
            if not self.symbol_map:
                logger.error("❌ Hiçbir sembol bulunamadı! Market Watch kapalı olabilir mi?")
                return False

            # Warm-Up (Isınma)
            return self.warm_up()
            
        except Exception as e:
            logger.error(f"❌ Initialization exception: {e}")
            traceback.print_exc()
            return False
        
    def warm_up(self) -> bool:
        logger.info("🔥 WARM-UP (Normalize İsimlerle)...")
        if not self.symbol_map:
            return True
            
        try:
            with pyodbc.connect(self.conn_str) as conn:
                cursor = conn.cursor()
                
                # DEĞİŞİKLİK 2: Döngü artık harita üzerinden dönüyor
                for mt5_symbol, db_root in self.symbol_map.items():
                    
                    for timeframe, tf_code in [('M1', mt5.TIMEFRAME_M1), ('M5', mt5.TIMEFRAME_M5)]:
                        # DEĞİŞİKLİK 3: Tablo adı artık temiz kökten oluşuyor
                        # F_THYAO1224_M1 YERİNE F_THYAO_M1 oluyor
                        table_name = f"{db_root}_{timeframe}"
                        
                        try:
                            # Tablo Oluşturma (Değişmedi, sadece ismi düzeldi)
                            cursor.execute(f"""
                                IF NOT EXISTS (SELECT * FROM sysobjects WHERE name=? AND xtype='U')
                                CREATE TABLE [{table_name}] (
                                    BarTime DATETIME PRIMARY KEY, [Open] FLOAT, High FLOAT, Low FLOAT, 
                                    [Close] FLOAT, Volume BIGINT, Source NVARCHAR(20)
                                )
                            """, table_name)
                            
                            rates = mt5.copy_rates_from_pos(mt5_symbol, tf_code, 0, 50)
                            if rates is None: continue
                            
                            records = []
                            for rate in rates:
                                bar_time = mt5_to_local_time(rate['time'])
                                records.append((bar_time, float(rate['open']), float(rate['high']), 
                                              float(rate['low']), float(rate['close']), 
                                              int(rate['tick_volume']), 'WarmUp'))
                            
                            if records:
                                cursor.executemany(f"""
                                    MERGE [{table_name}] AS target
                                    USING (VALUES (?, ?, ?, ?, ?, ?, ?)) AS source (BarTime, [Open], High, Low, [Close], Volume, Source)
                                    ON target.BarTime = source.BarTime
                                    WHEN MATCHED THEN UPDATE SET target.[Close] = source.[Close], target.Volume = source.Volume, target.High = source.High, target.Low = source.Low
                                    WHEN NOT MATCHED THEN INSERT (BarTime, [Open], High, Low, [Close], Volume, Source) VALUES (source.BarTime, source.[Open], source.High, source.Low, source.[Close], source.Volume, source.Source);
                                """, records)
                                conn.commit()
                                
                        except Exception: continue
                return True
        except Exception as e:
            logger.error(f"Warm-up hatası: {e}")
            return False

    def run(self) -> None:
        logger.info(f"⚡ CANLI AKIŞ (Ofset: {self.time_offset}s)...")
        while True:
            loop_start = time.time()
            try:
                with pyodbc.connect(self.conn_str) as conn:
                    cursor = conn.cursor()
                    cursor.fast_executemany = True
                    
                    # DEĞİŞİKLİK 4: Canlı akışta da harita kullanımı
                    for mt5_symbol, db_root in self.symbol_map.items():
                        for timeframe, tf_code in [('M1', mt5.TIMEFRAME_M1), ('M5', mt5.TIMEFRAME_M5)]:
                            rates = mt5.copy_rates_from_pos(mt5_symbol, tf_code, 0, 1)
                            if rates is None or len(rates) == 0: continue
                            
                            rate = rates[0]
                            bar_time = mt5_to_local_time(rate['time'])
                            # Tablo adı temizlenmiş haliyle: F_THYAO_M1
                            table_name = f"{db_root}_{timeframe}"
                            
                            cursor.execute(f"""
                                MERGE [{table_name}] AS target
                                USING (VALUES (?, ?, ?, ?, ?, ?, ?)) AS source (BarTime, [Open], High, Low, [Close], Volume, Source)
                                ON target.BarTime = source.BarTime
                                WHEN MATCHED THEN UPDATE SET target.[Close] = source.[Close], target.Volume = source.Volume, target.High = source.High, target.Low = source.Low
                                WHEN NOT MATCHED THEN INSERT (BarTime, [Open], High, Low, [Close], Volume, Source) VALUES (source.BarTime, source.[Open], source.High, source.Low, source.[Close], source.Volume, source.Source);
                            """, (bar_time, float(rate['open']), float(rate['high']), float(rate['low']), 
                                  float(rate['close']), int(rate['tick_volume']), 'Live'))
                    
                    conn.commit()
                
                elapsed = time.time() - loop_start
                time.sleep(max(0.1, 1.0 - elapsed))
                
            except Exception as e:
                logger.error(f"Loop hatası: {e}")
                time.sleep(5)

    def shutdown(self):
        if self._mt5_initialized: mt5.shutdown()

def main():
    bootstrap_system()
    engine = LiveEngine()
    if engine.initialize():
        try: engine.run()
        except KeyboardInterrupt: pass
        finally: engine.shutdown()

if __name__ == "__main__":
    main()