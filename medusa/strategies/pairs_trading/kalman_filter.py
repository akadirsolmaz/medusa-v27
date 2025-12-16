# =============================================================================
# MEDUSA V2.7 - KALMAN FILTER MODULE
# -----------------------------------------------------------------------------
# Dosya: src/strategies/pairs_trading/kalman_filter.py
# Doküman Referans: 4.2.1 (Kalman Filtresi ile Dinamik Beta)
# Versiyon: 1.0.0
# =============================================================================

import numpy as np
import pandas as pd
from typing import Tuple, Optional, List
from dataclasses import dataclass
import warnings
warnings.filterwarnings('ignore')


@dataclass
class KalmanState:
    """Kalman filtresi durum vektörü"""
    beta: float  # Hedge ratio (beta)
    alpha: float  # Intercept
    spread: float  # Güncel spread değeri
    timestamp: pd.Timestamp
    covariance: np.ndarray  # Durum kovaryans matrisi


class KalmanFilterPairs:
    """
    Kalman Filtresi ile dinamik beta ve spread hesaplama.
    Doküman 4.2.1: OLS'in aksine anlık güncellenen adaptif filtre.
    """
    
    def __init__(
        self,
        initial_beta: float = 1.0,
        initial_alpha: float = 0.0,
        process_noise: float = 1e-5,
        measurement_noise: float = 1e-4
    ):
        """
        Args:
            initial_beta: Başlangıç hedge oranı
            initial_alpha: Başlangıç intercept
            process_noise: Proses gürültü kovaryansı (Q)
            measurement_noise: Ölçüm gürültü kovaryansı (R)
        """
        # Durum vektörü: [alpha, beta]^T
        self.state = np.array([[initial_alpha], [initial_beta]])
        
        # Durum kovaryans matrisi (P)
        self.covariance = np.eye(2) * 0.1
        
        # Proses gürültü kovaryansı (Q) - Doküman 4.6'da yapılandırılabilir
        self.Q = np.eye(2) * process_noise
        
        # Ölçüm gürültü kovaryansı (R)
        self.R = measurement_noise
        
        # Durum geçiş matrisi (F) - Basit model: state_{t} = state_{t-1}
        self.F = np.eye(2)
        
        # Ölçüm matrisi (H) - H = [1, log(price_b)]
        self.H = None
        
        # Tarihçe
        self.history: List[KalmanState] = []
        
    def update(self, price_a: float, price_b: float, timestamp: pd.Timestamp) -> KalmanState:
        """
        Yeni fiyat verisi ile Kalman filtresini güncelle.
        
        Args:
            price_a: A varlığının fiyatı
            price_b: B varlığının fiyatı
            timestamp: İşlem zamanı
            
        Returns:
            KalmanState: Güncel durum
        """
        # Log fiyatları (Doküman 4.2.1: spread = log(P_a) - beta * log(P_b))
        log_price_a = np.log(price_a)
        log_price_b = np.log(price_b)
        
        # Ölçüm vektörü: z = log(price_a)
        z = np.array([[log_price_a]])
        
        # Ölçüm matrisini güncelle: H = [1, log(price_b)]
        self.H = np.array([[1, log_price_b]])
        
        # === PREDICT (Öngörü) Aşaması ===
        # state_priori = F * state_posteriori
        state_priori = self.F @ self.state
        
        # P_priori = F * P_posteriori * F^T + Q
        covariance_priori = self.F @ self.covariance @ self.F.T + self.Q
        
        # === UPDATE (Güncelleme) Aşaması ===
        # Yenilik (Innovation): y = z - H * state_priori
        innovation = z - self.H @ state_priori
        
        # Innovation kovaryansı: S = H * P_priori * H^T + R
        innovation_cov = self.H @ covariance_priori @ self.H.T + self.R
        
        # Kalman kazancı: K = P_priori * H^T * S^-1
        kalman_gain = covariance_priori @ self.H.T @ np.linalg.inv(innovation_cov)
        
        # Durum güncelleme: state_posteriori = state_priori + K * y
        self.state = state_priori + kalman_gain @ innovation
        
        # Kovaryans güncelleme: P_posteriori = (I - K * H) * P_priori
        I = np.eye(2)
        self.covariance = (I - kalman_gain @ self.H) @ covariance_priori
        
        # Spread hesapla (Doküman 4.2.1 formülü)
        current_alpha = self.state[0, 0]
        current_beta = self.state[1, 0]
        current_spread = log_price_a - current_beta * log_price_b - current_alpha
        
        # Durumu kaydet
        state = KalmanState(
            beta=current_beta,
            alpha=current_alpha,
            spread=current_spread,
            timestamp=timestamp,
            covariance=self.covariance.copy()
        )
        
        self.history.append(state)
        return state
    
    def batch_update(self, prices_a: pd.Series, prices_b: pd.Series) -> List[KalmanState]:
        """
        Toplu fiyat verisi ile filtreyi güncelle.
        
        Args:
            prices_a: A varlığı fiyat serisi
            prices_b: B varlığı fiyat serisi
            
        Returns:
            List[KalmanState]: Tüm durumların listesi
        """
        if len(prices_a) != len(prices_b):
            raise ValueError("Price series must have same length")
        
        states = []
        for i in range(len(prices_a)):
            state = self.update(
                price_a=prices_a.iloc[i],
                price_b=prices_b.iloc[i],
                timestamp=prices_a.index[i] if hasattr(prices_a.index, '__getitem__') else pd.Timestamp.now()
            )
            states.append(state)
        
        return states
    
    def get_current_state(self) -> Optional[KalmanState]:
        """Mevcut durumu getir"""
        if not self.history:
            return None
        return self.history[-1]
    
    def get_beta_history(self) -> pd.Series:
        """Beta geçmişini getir"""
        if not self.history:
            return pd.Series()
        
        betas = [state.beta for state in self.history]
        timestamps = [state.timestamp for state in self.history]
        return pd.Series(betas, index=timestamps, name='beta')
    
    def get_spread_history(self) -> pd.Series:
        """Spread geçmişini getir"""
        if not self.history:
            return pd.Series()
        
        spreads = [state.spread for state in self.history]
        timestamps = [state.timestamp for state in self.history]
        return pd.Series(spreads, index=timestamps, name='spread')
    
    def calculate_zscore(self, lookback: int = 20) -> Optional[float]:
        """
        Mevcut spread'in Z-Score'unu hesapla.
        
        Args:
            lookback: Z-Score hesaplama için geriye bakma penceresi
            
        Returns:
            float: Z-Score değeri (None yeterli veri yoksa)
        """
        if len(self.history) < lookback:
            return None
        
        recent_spreads = [state.spread for state in self.history[-lookback:]]
        mean_spread = np.mean(recent_spreads)
        std_spread = np.std(recent_spreads)
        
        if std_spread == 0:
            return 0.0
        
        current_spread = self.history[-1].spread
        zscore = (current_spread - mean_spread) / std_spread
        return zscore


class KalmanFilterManager:
    """Çoklu çift için Kalman filtresi yöneticisi"""
    
    def __init__(self):
        self.filters: Dict[Tuple[str, str], KalmanFilterPairs] = {}
    
    def get_or_create_filter(
        self,
        symbol_a: str,
        symbol_b: str,
        initial_beta: Optional[float] = None
    ) -> KalmanFilterPairs:
        """Sembol çifti için filtre getir veya oluştur"""
        pair_key = (symbol_a, symbol_b)
        
        if pair_key not in self.filters:
            if initial_beta is None:
                initial_beta = 1.0  # Varsayılan
            
            self.filters[pair_key] = KalmanFilterPairs(
                initial_beta=initial_beta,
                process_noise=1e-5,  # Doküman 4.6'da yapılandırılabilir
                measurement_noise=1e-4  # Doküman 4.6'da yapılandırılabilir
            )
        
        return self.filters[pair_key]
    
    def update_pair(
        self,
        symbol_a: str,
        symbol_b: str,
        price_a: float,
        price_b: float,
        timestamp: pd.Timestamp
    ) -> KalmanState:
        """Sembol çiftini güncelle"""
        kf = self.get_or_create_filter(symbol_a, symbol_b)
        return kf.update(price_a, price_b, timestamp)


# Test fonksiyonu
if __name__ == "__main__":
    print("🔮 Kalman Filter Module Test")
    print("=" * 50)
    
    # Test verisi oluştur
    np.random.seed(42)
    n_points = 50
    
    # Eşbütünleşik seriler oluştur (dinamik beta ile)
    dates = pd.date_range(start='2024-01-01', periods=n_points, freq='H')
    
    # Dinamik beta: zamanla değişsin
    time_index = np.arange(n_points)
    dynamic_beta = 1.5 + 0.5 * np.sin(time_index * 0.1)  # 1.0-2.0 arası salınım
    
    # Seri B (temel seri)
    base_series = np.cumsum(np.random.randn(n_points)) * 0.1
    
    # Seri A = dynamic_beta * Seri B + noise
    series_a = dynamic_beta * base_series + np.random.randn(n_points) * 0.05
    series_b = base_series + np.random.randn(n_points) * 0.05
    
    # Fiyatları pozitif yap (log için)
    price_a = np.exp(series_a) * 100
    price_b = np.exp(series_b) * 100
    
    price_series_a = pd.Series(price_a, index=dates, name='ASSET_A')
    price_series_b = pd.Series(price_b, index=dates, name='ASSET_B')
    
    # Kalman filtresi oluştur ve test et
    kf = KalmanFilterPairs(initial_beta=1.0)
    states = kf.batch_update(price_series_a, price_series_b)
    
    print(f"✅ Kalman Filter Test Completed:")
    print(f"   Processed {len(states)} data points")
    
    # Son durum
    final_state = states[-1]
    print(f"\n📊 Final State:")
    print(f"   Beta: {final_state.beta:.4f} (True: ~{dynamic_beta[-1]:.4f})")
    print(f"   Alpha: {final_state.alpha:.6f}")
    print(f"   Spread: {final_state.spread:.6f}")
    
    # Beta geçmişi
    beta_history = kf.get_beta_history()
    print(f"\n📈 Beta Statistics:")
    print(f"   Mean: {beta_history.mean():.4f}")
    print(f"   Std: {beta_history.std():.4f}")
    print(f"   Min: {beta_history.min():.4f}")
    print(f"   Max: {beta_history.max():.4f}")
    
    # Z-Score testi
    zscore = kf.calculate_zscore(lookback=20)
    if zscore is not None:
        print(f"\n🎯 Current Z-Score (20-period): {zscore:.4f}")
    
    # Kalman vs OLS karşılaştırması
    print(f"\n🔍 Kalman vs Static OLS Comparison:")
    
    # Static OLS beta (tüm veri ile)
    X = np.array(price_series_b.apply(np.log)).reshape(-1, 1)
    y = np.array(price_series_a.apply(np.log))
    ols_beta = np.linalg.inv(X.T @ X) @ X.T @ y
    print(f"   Static OLS Beta: {ols_beta[0]:.4f}")
    print(f"   Final Kalman Beta: {final_state.beta:.4f}")
    print(f"   True Final Beta: {dynamic_beta[-1]:.4f}")
    
    print("\n" + "=" * 50)
    print("✅ kalman_filter.py - READY (Doküman 4.2.1)")
    print("   ✓ Dinamik Beta Estimation")
    print("   ✓ Recursive Spread Calculation")
    print("   ✓ Z-Score Computation")
    print("=" * 50)
