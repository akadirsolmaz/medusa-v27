# C:\Projects\MEDUSA\apps\medusa_algo_pair\main.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM v2.7
# Module: main.py (Application Entry Point)
# Author: GMN & Medusa AI
# Last Updated: 2025-12-17
# Version: 2.7.3 (Log Format UI Update)
# -----------------------------------------------------------------------------
# GÖREVİ: 
# Uygulamanın giriş kapısıdır. Konfigürasyonu yükler, Loglamayı başlatır.
#
# DEPENDENCIES:
# - config.settings
# - application.services.trading_engine
# =============================================================================

import sys
import os
import time
import logging

# [FIX] Windows Terminali için UTF-8 Zorlaması
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')

# Path Ayarı
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from config.settings import get_settings
    from application.services.trading_engine import TradingEngine 
except ImportError as e:
    print(f"❌ KRİTİK BAŞLATMA HATASI: Importlar yapılamadı.\nDetay: {e}")
    sys.exit(1)

# Logger Kurulumu (GÜNCELLENDİ: Zaman sonda)
logging.basicConfig(
    level=logging.INFO,
    format="[%(levelname)s] %(message)-60s [%(asctime)s]", # <--- İSTEDİĞİNİZ FORMAT
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.FileHandler("medusa_runtime.log", encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("MEDUSA_MAIN")

def main():
    print(r"""
   __  ___ ___  ___  __  __  __   ___    _ _  __  
  /  |/  /| __||   \|  ||  || _ \ /   \  | | ||_  ) 
 | |\/| || _| | |) | \/ | .` |/ /|  -  | \   / / /  
 |_|  |_||___||___/ \__/|_|\_/_/ |_|_|   \_/ /___| 
                               PLATINUM EDITION v2.7
    """)
    
    logger.info("🚀 MEDUSA SYSTEM BOOT SEQUENCE INITIATED...")
    
    try:
        settings = get_settings()
        logger.info(f"✅ Configuration Loaded. Env: {settings.ENV}")
        
        logger.info("⚙️ Initializing Trading Engine...")
        engine = TradingEngine()
        
        logger.info("🦅 STARTING STRATEGY LOOP...")
        engine.run()
        
    except KeyboardInterrupt:
        logger.warning("🛑 User initiated shutdown (CTRL+C).")
    except Exception as e:
        logger.error(f"❌ FATAL ERROR: {str(e)}", exc_info=True)
    finally:
        logger.info("👋 System Shutdown Complete.")

if __name__ == "__main__":
    main()
