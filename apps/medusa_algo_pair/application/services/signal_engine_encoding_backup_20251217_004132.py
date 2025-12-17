# core/signal_engine.py

import pandas as pd
import numpy as np
import logging
import os
import joblib
import torch
import csv
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
from statsmodels.tsa.stattools import coint

# PROJE MODÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œLLERÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°
from config.settings import get_settings
from strategies.pairs_trading.kalman_filter import HybridKalmanFilter
from strategies.pairs_trading.lstm_predictor import AIEngine, HybridLSTM
from strategies.pairs_trading.symbol_pair_generator import HybridPairFinder

# --- KARAR LOGLAMA MEKANÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°ZMASI ---
class DecisionLogger:
    def __init__(self):
        # Log dosyasÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± proje kÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¶k dizininde oluÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸turulacak
        self.log_file = f"GMN_V27_DECISION_LOG_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        # BaÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸lÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±klar
        self.headers = [
            'Time', 'Pair', 'P1_Price', 'P2_Price', 
            'Beta', 'Mean', 'Std', 'Coint_PVal', 
            'Current_Z', 'AI_Pred_Z', 'Hybrid_Z', 
            'Decision', 'Reason'
        ]
        
        # DosyayÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± oluÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸tur ve baÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸lÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±klarÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± yaz
        with open(self.log_file, 'w', newline='') as f:
            writer = csv.writer(f, delimiter=';')
            writer.writerow(self.headers)
            
    def log_decision(self, data: Dict):
        """Tek bir satÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±r log ekler."""
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.writer(f, delimiter=';')
            row = [
                data.get('Time'), data.get('Pair'), 
                f"{data.get('P1_Price', 0):.2f}", f"{data.get('P2_Price', 0):.2f}",
                f"{data.get('Beta', 0):.4f}", f"{data.get('Mean', 0):.4f}", f"{data.get('Std', 0):.4f}",
                f"{data.get('Coint_PVal', 1.0):.4f}", 
                f"{data.get('Current_Z', 0):.2f}", f"{data.get('AI_Pred_Z', 0):.2f}", f"{data.get('Hybrid_Z', 0):.2f}",
                data.get('Decision'), data.get('Reason')
            ]
            writer.writerow(row)

class SignalEngine:
    """
    GMN_V27 Ana Sinyal Motoru:
    - Dinamik ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¡ift Tarama (Pair Finder)
    - Kalman Filtresi (Beta)
    - EÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸bÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼tÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼nleÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸me Testi (Coint)
    - Yapay Zeka Tahmini (LSTM AI)
    - Karar Destek LoglamasÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± (Decision Audit)
    """
    def __init__(self, config=None):
        # Ensure config is a dictionary
        if config is None:
            from config.settings import get_settings
            config = get_settings()
        
        # Convert to dict if it's not already
        if not isinstance(config, dict):
            if hasattr(config, "__dict__"):
                config = config.__dict__
            elif hasattr(config, "to_dict"):
                config = config.to_dict()
            else:
                config = {}
        
        self.config = config
        self.logger = logging.getLogger("SignalEngine")

        # Dependency Injection
        self.data_feeder = None

        self.pair_finder = HybridPairFinder(config)
        self.kalman_filters: Dict[str, HybridKalmanFilter] = {}
    def _load_ai_models(self):
        """EÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸itilmiÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸ modelleri yÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼kler."""
        pair_name = "THYAO_PGSUS"
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_path = os.path.join(base_dir, "models", "saved_models", f"lstm_{pair_name}.pth")
        scaler_path = os.path.join(base_dir, "models", "saved_models", f"scaler_{pair_name}.pkl")
        
        if os.path.exists(model_path) and os.path.exists(scaler_path):
            try:
                self.scalers[pair_name] = joblib.load(scaler_path)
                ai_engine = AIEngine(model_path=model_path)
                checkpoint = torch.load(model_path)
                ai_engine.model.load_state_dict(checkpoint)
                ai_engine.model.eval() 
                self.ai_engines[pair_name] = ai_engine
                self.logger.info(f"ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¦ AI Modeli YÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼klendi: {pair_name}")
            except Exception as e:
                self.logger.error(f"ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€Â¢ Model yÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼kleme hatasÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± ({pair_name}): {e}")
        else:
            self.logger.warning(f"ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¢ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â ÃƒÆ’Ã†â€™Ãƒâ€šÃ‚Â¯ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¸ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â Model dosyalarÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± bulunamadÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±: {model_path}")
            self.ai_engines[pair_name] = None

    def calculate_metrics(self, p1_data: pd.Series, p2_data: pd.Series, pair_key: str):
        """Kalman ile Beta ve Z-Score hesaplar."""
        if len(p1_data) < self.lookback_window or len(p2_data) < self.lookback_window:
            return 0.0, 0.0, 0.0, 0.0, 1.0

        if pair_key not in self.kalman_filters:
             self.kalman_filters[pair_key] = HybridKalmanFilter()
        
        current_beta = self.kalman_filters[pair_key].update(p1_data.iloc[-1], p2_data.iloc[-1])

        p1_log = np.log(p1_data.values)
        p2_log = np.log(p2_data.values)
        spread = p1_log - current_beta * p2_log
        
        spread_series = pd.Series(spread)
        rolling_mean = spread_series.rolling(self.lookback_window).mean().iloc[-1]
        rolling_std = spread_series.rolling(self.lookback_window).std().iloc[-1]
        
        if rolling_std == 0: return 0.0, current_beta, 0.0, 0.0, 1.0
        
        current_spread = spread[-1]
        current_z = (current_spread - rolling_mean) / rolling_std
        
        try:
            _, pval, _ = coint(p1_data, p2_data)
        except:
            pval = 1.0
            
        return current_z, current_beta, rolling_mean, rolling_std, pval

    def get_ai_prediction(self, pair_name: str, z_score_series: pd.Series) -> float:
        if pair_name not in self.ai_engines or self.ai_engines[pair_name] is None:
            return 0.0 
            
        try:
            if len(z_score_series) < 60: return 0.0
            
            raw_data = z_score_series.values[-60:].reshape(-1, 1)
            scaled_data = self.scalers[pair_name].transform(raw_data)
            seq_tensor = torch.FloatTensor(scaled_data).unsqueeze(0) 
            
            with torch.no_grad():
                prediction_scaled = self.ai_engines[pair_name].model(seq_tensor).item()
                
            prediction = self.scalers[pair_name].inverse_transform([[prediction_scaled]])[0][0]
            return prediction
            
        except Exception as e:
            return 0.0

    def scan_for_signals(self, current_time: datetime) -> List[Dict]:
        """TÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼m aday ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â§iftleri tarar, kararlarÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± loglar ve sinyal ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼retir."""
        if current_time.minute % 15 != 0: return [] 

        candidates = []
        
        if self.data_feeder and hasattr(self.data_feeder, 'symbols'):
            available_symbols = self.data_feeder.symbols
        else:
            return []

        target_pairs = self.pair_finder.get_potential_pairs(available_symbols)
        # ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã‚Â¢ÃƒÂ¢Ã¢â‚¬Å¡Ã‚Â¬Ãƒâ€šÃ‚Â¡ok fazla log basmamasÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± iÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â§in sadece ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¶rneklem veya tÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼mÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼nÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼ seÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â§in
        # ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Âu an tÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼mÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼nÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼ tarÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±yoruz.

        for s1_root, s2_root, expiry in target_pairs:
            pair_key = f"{s1_root}_{s2_root}_{expiry}" 
            model_pair_name = f"{s1_root}_{s2_root}" 
            
            # Log Verisi HazÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±rlÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±
            log_data = {
                'Time': current_time.strftime('%Y-%m-%d %H:%M'),
                'Pair': pair_key,
                'Decision': 'SKIP',
                'Reason': 'UNKNOWN'
            }

            # 1. Veri KontrolÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼
            p1_df = self.data_feeder.get_resampled_data(s1_root, current_time, self.config.get("get")("get")("get")("S")IGNAL_TIMEFRAME)
            p2_df = self.data_feeder.get_resampled_data(s2_root, current_time, self.config.get("get")("get")("get")("S")IGNAL_TIMEFRAME)
            
            if p1_df.empty or p2_df.empty:
                log_data['Reason'] = 'NO_DATA'
                self.decision_logger.log_decision(log_data)
                continue
            
            log_data['P1_Price'] = p1_df['Close'].iloc[-1]
            log_data['P2_Price'] = p2_df['Close'].iloc[-1]

            # 2. Analitik Hesaplamalar
            current_z, beta, mean, std, pval = self.calculate_metrics(p1_df['Close'], p2_df['Close'], pair_key)
            
            log_data['Beta'] = beta
            log_data['Mean'] = mean
            log_data['Std'] = std
            log_data['Coint_PVal'] = pval
            log_data['Current_Z'] = current_z

            # 3. Filtreler
            if pval > 0.05: 
                log_data['Reason'] = f'NOT_COINT (P={pval:.3f} > 0.05)'
                self.decision_logger.log_decision(log_data)
                continue 
            
            if abs(current_z) < self.config.get("get")("get")("get")("Z_ENTRY"): 
                log_data['Reason'] = f'LOW_Z_SCORE ({current_z:.2f} < {self.config.get("get")("get")("get")("Z_ENTRY")})'
                self.decision_logger.log_decision(log_data)
                continue 

            # 4. AI Tahmini
            p1_log = np.log(p1_df['Close'].values)
            p2_log = np.log(p2_df['Close'].values)
            spread_hist = p1_log - beta * p2_log
            
            if std == 0: z_series = pd.Series(np.zeros(len(spread_hist)))
            else: z_series = pd.Series((spread_hist - mean) / std)
            
            predicted_z = self.get_ai_prediction(model_pair_name, z_series)
            log_data['AI_Pred_Z'] = predicted_z
            
            # 5. Hibrit Karar
            final_z_hybrid = (current_z * 0.5) + (predicted_z * 0.5)
            log_data['Hybrid_Z'] = final_z_hybrid
            
            # 6. Sinyal ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â¦ÃƒÂ¢Ã¢â€šÂ¬Ã…â€œretimi
            # EÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Â¦Ãƒâ€šÃ‚Â¸ik kontrolÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¼ (Hybrid Z de anlamlÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â± olmalÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â±)
            if abs(final_z_hybrid) < self.config.get("get")("get")("get")("Z_ENTRY") * 0.8: # Biraz tolerans
                 log_data['Reason'] = f'WEAK_HYBRID_Z ({final_z_hybrid:.2f})'
                 self.decision_logger.log_decision(log_data)
                 continue

            # BAÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚ÂARILI SÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚ÂÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â°NYAL!
            log_data['Decision'] = 'TRADE'
            log_data['Reason'] = 'SIGNAL_GENERATED'
            self.decision_logger.log_decision(log_data)

            candidates.append({
                'pair': pair_key,
                's1_root': s1_root, 's2_root': s2_root,
                'entry_z': current_z,
                'predicted_z': predicted_z,
                'final_z': final_z_hybrid,
                'beta': beta,
                'direction': 1 if current_z < 0 else -1, 
                'coint_pval': pval,
            })
            
        candidates.sort(key=lambda x: abs(x['final_z']), reverse=True)
        return candidates






