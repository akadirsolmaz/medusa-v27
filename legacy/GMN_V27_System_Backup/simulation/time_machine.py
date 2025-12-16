# simulation/time_machine.py (v2.6 - Strict Data Validation)

from config.bist_calendar import BISTCalendar # <--- YENİ
import asyncio
import logging
import pandas as pd
import numpy as np
import pyodbc 
from typing import List, Dict, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import os
from statsmodels.tsa.stattools import coint

# Gerekli Temel Modüller
from config.settings import GMNConfig
from utils.file_manager import auto_copy_csv_to_mt5_files
from core.signal_engine import HybridSignalEngine

# --- 1. PORTFÖY VE POZİSYON SINIFLARI (Değişiklik Yok) ---
@dataclass
class SimulatedPosition:
    pair: str
    s1: str
    s2: str
    entry_p1: float
    entry_p2: float
    entry_beta: float
    entry_z: float
    entry_spread_std: float = 1.0
    kontrat1: int = 0
    kontrat2: int = 0
    direction: int = 0
    entry_time: datetime = field(default_factory=datetime.now)
    initial_margin_used: float = 0.0
    unrealized_pnl: float = 0.0
    
@dataclass
class SimulatedPortfolioState:
    config: GMNConfig
    capital: float = field(default_factory=lambda: GMNConfig().INITIAL_CAPITAL)
    positions: Dict[str, SimulatedPosition] = field(default_factory=dict)
    realized_pnl: float = 0.0
    trade_count: int = 0
    trade_history: List[Dict] = field(default_factory=list) 
    
    @property
    def total_equity(self) -> float:
        return self.capital + sum(p.unrealized_pnl for p in self.positions.values())

class SimulatedOrderManager:
    def __init__(self, config: GMNConfig, portfolio: SimulatedPortfolioState):
        self.config = config
        self.portfolio = portfolio
        self.logger = logging.getLogger("OrderManager")

    def calculate_pnl(self, pos: SimulatedPosition, curr_p1: float, curr_p2: float) -> float:
        size = self.config.BIST_CONTRACT_SIZE 
        if pos.direction == 1:
            pnl_p1 = (curr_p1 - pos.entry_p1) * pos.kontrat1 * size
            pnl_p2 = (pos.entry_p2 - curr_p2) * pos.kontrat2 * size
        else:
            pnl_p1 = (pos.entry_p1 - curr_p1) * pos.kontrat1 * size
            pnl_p2 = (curr_p2 - pos.entry_p2) * pos.kontrat2 * size
        
        gross_pnl = pnl_p1 + pnl_p2
        total_notional = (pos.entry_p1 * pos.kontrat1 + pos.entry_p2 * pos.kontrat2 + curr_p1 * pos.kontrat1 + curr_p2 * pos.kontrat2) * size
        commission_cost = total_notional * self.config.TOTAL_COMMISSION_RATE
        slippage_cost = self.config.SLIPPAGE_TICKS * self.config.TICK_VALUE_DEFAULT * (pos.kontrat1 + pos.kontrat2)
        return gross_pnl - commission_cost - slippage_cost

    def open_position_sim(self, signal: Dict, prices: Dict, current_time: datetime):
        kontrat_qty = 5 
        p1_price = prices.get(signal['s1_root'])
        p2_price = prices.get(signal['s2_root'])
        beta = signal.get('beta', 1.0)

        pos = SimulatedPosition(
            pair=signal['pair'], s1=signal['s1_root'], s2=signal['s2_root'],
            entry_p1=p1_price, entry_p2=p2_price,
            entry_beta=beta, entry_z=signal['entry_z'], 
            kontrat1=kontrat_qty, kontrat2=int(kontrat_qty * beta), 
            direction=signal['direction'], entry_time=current_time
        )
        self.portfolio.positions[pos.pair] = pos
        self.portfolio.trade_count += 1
        
        dir_str = "LONG SPREAD" if signal['direction'] == 1 else "SHORT SPREAD"
        s1_side = "AL" if signal['direction'] == 1 else "SAT"
        s2_side = "SAT" if signal['direction'] == 1 else "AL"
        
        self.logger.info(f"[{current_time.strftime('%Y-%m-%d %H:%M')}] 🟢 AÇILIŞ: {signal['pair']} ({dir_str})")
        self.logger.info(f"       📐 Hedge: {pos.s1} ({pos.kontrat1} x {s1_side}) | {pos.s2} ({pos.kontrat2} x {s2_side}) | Beta: {beta:.2f}")
        self.logger.info(f"       🏷️ Fiyat: {pos.s1}={p1_price:.2f}, {pos.s2}={p2_price:.2f} | Z: {pos.entry_z:.2f}")

    def close_position_sim(self, pair: str, curr_prices: Dict, reason: str, current_time: datetime):
        if pair not in self.portfolio.positions: return 0
        pos = self.portfolio.positions.pop(pair)
        
        p1 = curr_prices.get(pos.s1)
        p2 = curr_prices.get(pos.s2)
        realized_pnl = self.calculate_pnl(pos, p1, p2)
        
        self.portfolio.capital += realized_pnl
        self.portfolio.realized_pnl += realized_pnl
        
        self.logger.info(f"[{current_time.strftime('%Y-%m-%d %H:%M')}] 🔴 KAPANIŞ: {pair} | Net PnL: {realized_pnl:+.2f} TL")
        self.logger.info(f"       🕒 Süre: {pos.entry_time.strftime('%Y-%m-%d %H:%M')} -> {current_time.strftime('%Y-%m-%d %H:%M')}")
        self.logger.info(f"       🏷️ Fiyat: {pos.s1}={p1:.2f}, {pos.s2}={p2:.2f} | Bakiye: {self.portfolio.total_equity:,.0f} TL | Sebep: {reason}")
        
        trade_record = {
            'Symbol': pos.pair, 'Type': 'BUY' if pos.direction == 1 else 'SELL',
            'OpenTime': pos.entry_time.strftime('%Y.%m.%d %H:%M'),
            'CloseTime': current_time.strftime('%Y.%m.%d %H:%M'),
            'Qty_S1': pos.kontrat1, 'Qty_S2': pos.kontrat2,
            'OpenPrice_S1': pos.entry_p1, 'OpenPrice_S2': pos.entry_p2,
            'ClosePrice_S1': p1, 'ClosePrice_S2': p2,
            'PnL': round(realized_pnl, 2), 'Reason': reason, 'Balance': round(self.portfolio.total_equity, 2),
            'Initial_Capital': self.config.INITIAL_CAPITAL
        }
        self.portfolio.trade_history.append(trade_record)
        return realized_pnl

# --- 2. GERÇEK VERİ YÜKLEYİCİ (STRICT VALIDATION) ---

class SqlDataFeeder:
    """Cold DB'den veri çeker ve Strateji Uyumluluğunu Denetler."""
    def __init__(self, config: GMNConfig, symbol_list: List[str]):
        self.config = config
        self.symbols = symbol_list
        self.logger = logging.getLogger("DataFeeder")
        
        try:
            self.sim_start = datetime.strptime(self.config.SIM_START_DATE, "%Y-%m-%d %H:%M")
            self.sim_end_time = datetime.strptime(self.config.SIM_END_DATE, "%Y-%m-%d %H:%M")
        except:
            self.sim_start = datetime.now() - timedelta(days=30)
            self.sim_end_time = datetime.now()

        self.current_sim_time = self.sim_start
        self.all_data = self._load_data_from_cold_db()

    def _load_data_from_cold_db(self):
        self.logger.info(f"⏳ SQL Cold DB'den Veri Çekiliyor ({self.sim_start.strftime('%Y-%m-%d')} - {self.sim_end_time.strftime('%Y-%m-%d')})...")
        data = {}
        conn_str = self.config.DB_CONN_COLD
        
        # Strateji için gerekli minimum geçmiş (Buffer)
        # 90 Gün (Coint Window) + Kullanıcı Tarihi
        load_start = self.sim_start - timedelta(days=120)

        for sym_root in self.symbols:
            # Geniş Arama Sorgusu
            query = f"""
                SELECT BarTime, [Close]
                FROM [VIOP_COLD_DB].[dbo].[MarketData]
                WHERE (Symbol = 'F_{sym_root}' OR Symbol LIKE 'F_{sym_root}%' OR Symbol LIKE 'VIOP_F_{sym_root}%')
                AND BarTime >= '{load_start}' AND BarTime <= '{self.sim_end_time}'
                ORDER BY BarTime ASC
            """
            try:
                conn = pyodbc.connect(conn_str)
                df = pd.read_sql(query, conn)
                conn.close()
                
                if df.empty:
                    self.logger.warning(f"⚠️ {sym_root}: Veri bulunamadı. (SQL'de bu tarih aralığında kayıt yok)")
                    continue
                    
                df['BarTime'] = pd.to_datetime(df['BarTime'])
                df['BarTime'] = df['BarTime'].dt.floor('min') # Saniye temizliği
                df = df.drop_duplicates(subset=['BarTime'], keep='last')
                df.set_index('BarTime', inplace=True)

                # --- KRİTİK DOĞRULAMA (The Brain'in İhmal Ettiği Nokta) ---
                # Kullanıcının istediği simülasyon başlangıç tarihinde veri var mı?
                # Eğer sim_start tarihinde veri yoksa, sistem "Isınamaz" (Warm-up yapamaz).
                
                if self.sim_start not in df.index:
                    # En yakın tarihi bul
                    nearest_idx = df.index.searchsorted(self.sim_start)
                    if nearest_idx < len(df.index):
                        actual_start = df.index[nearest_idx]
                        if actual_start > self.sim_end_time:
                            self.logger.error(f"❌ {sym_root}: Veri mevcut ama simülasyon aralığından SONRA başlıyor ({actual_start}). Bu sembol test edilemez.")
                            continue
                    else:
                        self.logger.error(f"❌ {sym_root}: Simülasyon aralığında veri yok.")
                        continue
                
                data[sym_root] = df
                self.logger.info(f"   ✅ {sym_root}: {len(df)} bar yüklendi. (Analize Hazır)")
                
            except Exception as e:
                self.logger.error(f"❌ SQL Hatası ({sym_root}): {e}")
                
        return data

    def get_resampled_data(self, sym_root: str, timestamp: datetime, timeframe: str) -> pd.DataFrame:
        df_all = self.all_data.get(sym_root)
        if df_all is None or df_all.empty: return pd.DataFrame()
        
        start_lookback = timestamp - timedelta(minutes=self.config.COINT_WINDOW * 15) 
        df_slice = df_all.loc[start_lookback:timestamp]
        
        if df_slice.empty: return pd.DataFrame()
        
        df_resampled = df_slice.resample(timeframe).agg({'Close': 'last'})
        df_resampled.dropna(inplace=True)
        return df_resampled.iloc[-self.config.COINT_WINDOW:]

# --- 3. MOCK SINYAL (YEDEK - KULLANILMIYOR) ---
class MockSignalEngine:
    def __init__(self, config): self.config = config
    def scan_for_signals(self, current_time: datetime) -> List[Dict]: return []

# --- 4. ANA SİMÜLASYON MOTORU ---

class GMNV27SimulationEngine:
    def __init__(self, config: GMNConfig): 
        self.config = config
        self.logger = logging.getLogger("TIME_MACHINE")
        
        self.symbol_roots = [
            "XU030", "AKBNK", "GARAN", "THYAO", "PGSUS", "EREGL", "SAHOL", "KCHOL", "SISE"
            # Listeyi ihtiyaca göre genişletebilirsiniz
        ]
        
        self.feeder = SqlDataFeeder(self.config, self.symbol_roots) 
        self.portfolio = SimulatedPortfolioState(self.config)
        self.order_manager = SimulatedOrderManager(self.config, self.portfolio)
        self.signal_engine = HybridSignalEngine(self.config)
        self.signal_engine.data_feeder = self.feeder 

    def generate_trade_log_report(self):
        if not self.portfolio.trade_history:
            self.logger.warning("⚠️ Rapor oluşturulamadı: Hiç işlem yok.")
            return
        df_report = pd.DataFrame(self.portfolio.trade_history)
        cols = ['Symbol', 'Type', 'OpenTime', 'Qty_S1', 'OpenPrice_S1', 'Qty_S2', 'OpenPrice_S2', 
                'CloseTime', 'ClosePrice_S1', 'ClosePrice_S2', 
                'PnL', 'Balance', 'Reason', 'Initial_Capital']
        existing_cols = [c for c in cols if c in df_report.columns]
        df_report = df_report[existing_cols]
        file_path = f"GMN_V27_REPORT_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        try:
            df_report.to_csv(file_path, index=False, sep=';')
            self.logger.info(f"📊 RAPOR OLUŞTURULDU: {file_path}")
            roi = ((self.portfolio.total_equity - self.config.INITIAL_CAPITAL) / self.config.INITIAL_CAPITAL) * 100
            self.logger.info(f"   Toplam Getiri (ROI): {roi:.2f}%")
            auto_copy_csv_to_mt5_files(file_path)
        except Exception as e:
            self.logger.error(f"❌ RAPOR YAZMA HATASI: {e}")

    def _get_current_sim_prices(self, current_time: datetime) -> Dict[str, float]:
        prices = {}
        for sym in self.symbol_roots:
            df = self.feeder.all_data.get(sym)
            if df is not None and not df.empty and current_time in df.index:
                prices[sym] = df.loc[current_time]['Close'] 
        return prices

    def _is_trading_day(self, current_time: datetime) -> bool:
        """Piyasa saatlerini (Tatiller ve Yarım Günler dahil) kontrol eder."""
        current_date = current_time.date()
        
        # 1. Tatil Kontrolü (BISTCalendar üzerinden)
        if not BISTCalendar.is_trading_day(current_date):
            return False

        # 2. Seans Saatleri
        # Sabah Açılış (VİOP 09:30)
        if current_time.hour < 9 or (current_time.hour == 9 and current_time.minute < 30):
            return False
            
        # Kapanış Saati (Yarım Günler Dahil Dinamik)
        close_hour, close_minute = BISTCalendar.get_market_close_time(current_date)
        
        # Eğer şu anki saat kapanış saatinden büyükse işlem yok
        if current_time.hour > close_hour: return False
        if current_time.hour == close_hour and current_time.minute >= close_minute: return False
        
        return True

    def _check_exit_criteria(self, current_time: datetime, curr_prices: Dict):
        exit_pairs = []
        for pair, pos in list(self.portfolio.positions.items()):
            p1 = curr_prices.get(pos.s1)
            p2 = curr_prices.get(pos.s2)
            if p1 is None or p2 is None: continue
            
            pnl = self.order_manager.calculate_pnl(pos, p1, p2)
            pos.unrealized_pnl = pnl

            if pnl < -self.config.INITIAL_CAPITAL * self.config.MAX_RISK_PER_TRADE_RATIO: 
                exit_pairs.append((pair, "VAR STOP"))
            elif current_time.hour == self.config.HARD_EOD_HOUR and current_time.minute == self.config.HARD_EOD_MINUTE: 
                exit_pairs.append((pair, "HARD EOD"))
                 
        for pair, reason in exit_pairs:
            self.order_manager.close_position_sim(pair, curr_prices, reason, current_time)

    def _execute_minute_step(self, current_time: datetime):
        prices = self._get_current_sim_prices(current_time)
        if not prices: return

        self._check_exit_criteria(current_time, prices)

        if current_time.minute % 15 == 0 and current_time.second == 0:
            signals = self.signal_engine.scan_for_signals(current_time)
            
            if signals:
                for signal in signals:
                    if len(self.portfolio.positions) >= self.config.MAX_POS: break
                    if signal['s1_root'] in prices and signal['s2_root'] in prices:
                        self.order_manager.open_position_sim(signal, prices, current_time)
            
        if current_time.minute == 0:
             self.logger.info(f"[{current_time.strftime('%Y-%m-%d %H:%M')}] PORTFÖY: {len(self.portfolio.positions)} Pos | Equity: {self.portfolio.total_equity:,.0f} TL")

    async def run_simulation_loop(self):
        try:
            sim_start = datetime.strptime(self.config.SIM_START_DATE, "%Y-%m-%d %H:%M")
            sim_end = datetime.strptime(self.config.SIM_END_DATE, "%Y-%m-%d %H:%M")
        except ValueError:
            self.logger.error("❌ Tarih formatı hatalı.")
            return
            
        self.feeder.sim_start = sim_start
        self.feeder.sim_end_time = sim_end
        self.feeder.current_sim_time = sim_start
        self.feeder.all_data = self.feeder._load_data_from_cold_db()

        # Veri Kontrolü: Eğer hiç sembol yüklenemediyse dur.
        if not self.feeder.all_data:
            self.logger.error("❌ KRİTİK HATA: Hiçbir sembol için geçerli veri yüklenemedi. Tarihleri veya SQL'i kontrol edin.")
            return

        self.logger.info(f"⌛ Simülasyon Başladı (KULLANICI AYARLI): {sim_start} -> {sim_end}")
        
        index = pd.date_range(start=sim_start, end=sim_end, freq='min')
        if index.empty:
            self.logger.error("❌ SİMÜLASYON HATA: Başlangıç tarihi bitişten sonra.")
            return

        for timestamp in index:
            self.current_sim_time = timestamp
            if self._is_trading_day(self.current_sim_time):
                self._execute_minute_step(self.current_sim_time)
            if self.current_sim_time.day != (self.current_sim_time - timedelta(minutes=1)).day:
                self.logger.info(f"--- Yeni Gün: {self.current_sim_time.date()} ---")
        
        self.generate_trade_log_report() 
        self.logger.info(f"✅ SİMÜLASYON SONU. Toplam Gerçekleşen PnL: {self.portfolio.realized_pnl:,.2f} TL")