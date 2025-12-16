import os
import sys
import logging
import asyncio
from datetime import datetime, timedelta

# --- KRİTİK YOL DÜZELTMESİ ---
# Python'ın 'config', 'core' gibi kardeş klasörleri görmesini sağlar.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# --- MODÜL İÇE AKTARMALARI ---
try:
    from config.settings import GMNConfig 
    # Time Machine motorunu çağırma
    from simulation.time_machine import GMNV27SimulationEngine 
    
except ImportError as e:
    print(f"❌ FATAL HATA: Gerekli Proje Modülleri Yüklenemedi -> {e}")
    sys.exit(1)

# Loglama Ayarları
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("GMN_MAIN_RUNNER")


def get_simulation_dates(config: GMNConfig) -> GMNConfig:
    """
    Kullanıcıdan interaktif olarak başlangıç ve bitiş tarihlerini alır.
    """
    start_default = config.SIM_START_DATE
    end_default = config.SIM_END_DATE
    
    print("\n----------------------------------------------------")
    print("⏳ TIME MACHINE SİMÜLASYON BAŞLANGICI")
    print("----------------------------------------------------")
    
    start_input = input(f"Simülasyon BAŞLANGIÇ Tarihini (YYYY-MM-DD HH:MM) girin [Varsayılan: {start_default}]: ")
    end_input = input(f"Simülasyon BİTİŞ Tarihini (YYYY-MM-DD HH:MM) girin [Varsayılan: {end_default}]: ")
    
    # Eğer kullanıcı değer girmezse varsayılanı kullan
    config.SIM_START_DATE = start_input if start_input else start_default
    config.SIM_END_DATE = end_input if end_input else end_default
    
    # Tarih formatını kontrol etme
    try:
        datetime.strptime(config.SIM_START_DATE, "%Y-%m-%d %H:%M")
        datetime.strptime(config.SIM_END_DATE, "%Y-%m-%d %H:%M")
    except ValueError:
        print("\n❌ UYARI: Girilen tarih formatı HATA VERDİ. Varsayılanlar kullanılıyor.")
        config.SIM_START_DATE = start_default
        config.SIM_END_DATE = end_default

    print(f"\n✅ SİMÜLASYON ARALIĞI: {config.SIM_START_DATE} -> {config.SIM_END_DATE}\n")
    return config


async def run_system_simulation(config: GMNConfig):
    """
    Sistemin ana başlatma ve simülasyon döngüsü.
    """
    logger.info("🚀 GMN_V27 Time Machine Başlatılıyor...")
    
    # Simülasyon Motorunu Başlatma (Güncel Config ile)
    sim_engine = GMNV27SimulationEngine(config) 
    
    await sim_engine.run_simulation_loop()
    
    logger.info("✅ GMN_V27 Time Machine Simülasyonu Başarıyla Tamamlandı.")


if __name__ == "__main__":
    # 1. Konfigürasyonu başlat ve interaktif giriş al
    CONFIG = GMNConfig()
    CONFIG = get_simulation_dates(CONFIG)
    
    # 2. Asenkron döngüyü başlat
    asyncio.run(run_system_simulation(CONFIG))