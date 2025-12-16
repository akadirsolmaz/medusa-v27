# =============================================================================
# MEDUSA V2.7 - MAIN RUNNER WITH DASHBOARD
# -----------------------------------------------------------------------------
# Dosya: src/main.py
# Mimari AdÄ±m: 8 (The Command Center)
# Versiyon: 2.1.0 (Fix: Variable Name Mismatch exposure -> notional)
# AÃ§Ä±klama: Sistemi sonsuz dÃ¶ngÃ¼de Ã§alÄ±ÅŸtÄ±rÄ±r ve canlÄ± durum tablosu basar.
# =============================================================================

import time
import sys
import os
import logging
from datetime import datetime
from pathlib import Path
import signal

# --- PATH SETUP ---
try:
    current_file = Path(__file__).resolve()
    project_root = current_file.parents[1] # MEDUSA/
    if str(project_root) not in sys.path:
        sys.path.insert(0, str(project_root))
except Exception as e:
    print(f"âŒ Path Error: {e}")

# MEDUSA Imports
from medusa.config.settings import settings
from medusa.application.services.trading_engine import get_trading_engine
from medusa.infrastructure.market_data.hot_db_provider import get_hot_db_provider

# Logger Setup (DetaylÄ± loglar dosyaya, kritik olanlar ekrana)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S',
    handlers=[
        logging.FileHandler("medusa_runtime.log", mode='a', encoding='utf-8')
    ]
)
logger = logging.getLogger("MEDUSA_MAIN")

class MedusaDashboard:
    def __init__(self):
        self.running = True
        self.trading_engine = get_trading_engine()
        self.db_provider = get_hot_db_provider()
        self.start_time = datetime.now()
        self.cycle_count = 0
        
        # Sinyal yakalama
        signal.signal(signal.SIGINT, self.shutdown)
        signal.signal(signal.SIGTERM, self.shutdown)

    def clear_screen(self):
        os.system('cls' if os.name == 'nt' else 'clear')

    def print_dashboard(self):
        """Matrix Style CLI Dashboard"""
        self.clear_screen()
        
        uptime = datetime.now() - self.start_time
        balance = self.trading_engine.balance
        positions = self.trading_engine.positions
        
        # Risk Parametrelerini Al
        regime = self.trading_engine.market_regime
        vol = self.trading_engine.vol_score
        
        # Header
        print(f"â•”{'â•'*78}â•—")
        print(f"â•‘ MEDUSA V2.7 HYBRID TRADING SYSTEM {' '*36}â•‘")
        print(f"â• {'â•'*78}â•£")
        print(f"â•‘ ğŸŸ¢ STATUS: ONLINE  | â±ï¸ UPTIME: {str(uptime).split('.')[0]}  | ğŸ”„ CYCLES: {self.cycle_count:<5} {' '*9}â•‘")
        print(f"â•‘ ğŸ’° BALANCE: {balance:,.2f} TL | ğŸ“Š MODE: {regime} (Vol: {vol:.1f}%) {' '*12}â•‘")
        print(f"â• {'â•'*78}â•£")
        
        # Positions Table
        print(f"â•‘ ğŸ“Š OPEN POSITIONS ({len(positions)}) {' '*56}â•‘")
        print(f"â•Ÿ{'-'*78}â•¢")
        print(f"â•‘ {'SYMBOL':<15} | {'DIR':<5} | {'SIZE (Kon)':<12} | {'VALUE (TL)':<12} | {'PNL':<10} â•‘")
        print(f"â•Ÿ{'-'*78}â•¢")
        
        if not positions:
            print(f"â•‘ {'WAITING FOR SIGNALS...':^76} â•‘")
        else:
            for pid, pos in positions.items():
                # Leg 1
                pnl_str = f"{pos.pnl:+.1f}" if pos.pnl != 0 else "-"
                # DÃœZELTME: pos.exposure1 -> pos.notional1
                print(f"â•‘ {pos.symbol_leg1:<15} | {pos.dir1_str:<5} | {pos.qty1:<12.0f} | {pos.notional1:<12,.0f} | {pnl_str:<10} â•‘")
                
                # Leg 2 (Hedge)
                # DÃœZELTME: pos.exposure2 -> pos.notional2
                print(f"â•‘ â†³ {pos.symbol_leg2:<13} | {pos.dir2_str:<5} | {pos.qty2:<12.0f} | {pos.notional2:<12,.0f} | {'HEDGE':<10} â•‘")
                print(f"â•Ÿ{'-'*78}â•¢")
                
        print(f"â•š{'â•'*78}â•")
        print("\n[LOGS] (See medusa_runtime.log for details)")

    def run(self):
        """Ana DÃ¶ngÃ¼"""
        logger.info("MEDUSA STARTED")
        print("Initializing systems...")
        
        if not self.db_provider.health_check()[0]:
            print("âŒ DB Connection Failed!")
            return

        while self.running:
            try:
                self.cycle_count += 1
                logger.info(f"Cycle {self.cycle_count} started")
                
                # 1. Trading Ä°ÅŸlemleri
                self.trading_engine.run_cycle()
                
                # 2. EkranÄ± GÃ¼ncelle
                self.print_dashboard()
                
                # 3. Bekleme (Her dakika baÅŸÄ±)
                print("Processing... (Next update in 10s)")
                time.sleep(10) # Test iÃ§in 10sn, CanlÄ±da 60sn
                
            except Exception as e:
                logger.error(f"CRITICAL ERROR: {e}")
                print(f"âŒ Error: {e}")
                time.sleep(5)

    def shutdown(self, signum, frame):
        self.running = False
        print("\nğŸ›‘ Shutting down...")
        self.db_provider.shutdown()
        sys.exit(0)

if __name__ == "__main__":
    dashboard = MedusaDashboard()
    dashboard.run()
    