# =============================================================================
# MEDUSA V2.7 - COINTEGRATION MODULE
# -----------------------------------------------------------------------------
# Dosya: src/strategies/pairs_trading/cointegration.py
# Doküman Referans: 4.1.1 (Dinamik Eşbütünleşme Testi)
# Versiyon: 1.0.0
# =============================================================================

import numpy as np
import pandas as pd
from typing import Tuple, Dict, Optional
from statsmodels.tsa.stattools import coint
from dataclasses import dataclass


@dataclass
class CointegrationResult:
    """Eşbütünleşme test sonucu"""
    is_cointegrated: bool
    p_value: float
    test_statistic: float
    hedge_ratio: float
    spread_series: pd.Series
    lookback_window: int


class CointegrationTester:
    """Dinamik eşbütünleşme testi (Doküman 4.1.1)"""
    
    def __init__(self, default_lookback: int = 90):
        """
        Args:
            default_lookback: Varsayılan geriye bakma penceresi (gün)
        """
        self.default_lookback = default_lookback
        
    def test_pair(
        self,
        series_a: pd.Series,
        series_b: pd.Series,
        lookback: Optional[int] = None,
        significance_level: float = 0.05
    ) -> CointegrationResult:
        """
        İki zaman serisi arasında eşbütünleşme testi yapar.
        
        Args:
            series_a: Birinci varlık fiyat serisi
            series_b: İkinci varlık fiyat serisi  
            lookback: Test penceresi (None ise default)
            significance_level: Anlamlılık düzeyi (p < significance_level)
            
        Returns:
            CointegrationResult: Test sonucu
        """
        # Dinamik pencere (Doküman 4.1.1: piyasa oynaklığına göre)
        if lookback is None:
            lookback = self._calculate_dynamic_lookback(series_a, series_b)
        
        # Son 'lookback' veriyi al
        if len(series_a) < lookback or len(series_b) < lookback:
            raise ValueError(f"Insufficient data: need {lookback} points, got {len(series_a)} and {len(series_b)}")
        
        data_a = series_a.iloc[-lookback:]
        data_b = series_b.iloc[-lookback:]
        
        # 1. Engle-Granger eşbütünleşme testi
        test_stat, p_value, crit_values = coint(data_a, data_b)
        
        # 2. Hedge oranı (beta) hesapla (OLS)
        hedge_ratio = self._calculate_hedge_ratio(data_a, data_b)
        
        # 3. Spread serisini hesapla
        spread_series = data_a - hedge_ratio * data_b
        
        # 4. Dinamik eşik kontrolü (basitleştirilmiş)
        dynamic_threshold = self._get_dynamic_threshold()
        is_cointegrated = p_value < min(significance_level, dynamic_threshold)
        
        return CointegrationResult(
            is_cointegrated=is_cointegrated,
            p_value=p_value,
            test_statistic=test_stat,
            hedge_ratio=hedge_ratio,
            spread_series=spread_series,
            lookback_window=lookback
        )
    
    def _calculate_dynamic_lookback(self, series_a: pd.Series, series_b: pd.Series) -> int:
        """
        Piyasa oynaklığına göre dinamik pencere hesapla.
        Basitleştirilmiş versiyon.
        """
        # Gerçek uygulamada piyasa volatilitesi hesaplanır
        volatility_a = series_a.pct_change().std()
        volatility_b = series_b.pct_change().std()
        avg_volatility = (volatility_a + volatility_b) / 2
        
        # Yüksek oynaklıkta kısa pencere, düşük oynaklıkta uzun pencere
        if avg_volatility > 0.02:  # %2'den yüksek oynaklık
            return 60  # 60 gün
        elif avg_volatility < 0.01:  # %1'den düşük oynaklık
            return 120  # 120 gün
        else:
            return self.default_lookback  # 90 gün
    
    def _calculate_hedge_ratio(self, series_a: pd.Series, series_b: pd.Series) -> float:
        """OLS ile hedge oranı hesapla"""
        # Basit OLS: series_a = beta * series_b
        X = np.array(series_b).reshape(-1, 1)
        y = np.array(series_a)
        
        # Normal equation: beta = (X'X)^-1 X'y
        beta = np.linalg.inv(X.T @ X) @ X.T @ y
        return beta[0]
    
    def _get_dynamic_threshold(self) -> float:
        """
        Dinamik eşik değeri (Doküman 4.1.1: risk-on dönemde daha sıkı)
        Basitleştirilmiş versiyon.
        """
        # Gerçek uygulamada piyasa rejimi tespiti yapılır
        return 0.05  # Varsayılan %5
    
    def find_cointegrated_pairs(
        self,
        price_matrix: pd.DataFrame,
        min_p_value: float = 0.05
    ) -> Dict[Tuple[str, str], CointegrationResult]:
        """
        Tüm olası çiftler arasında eşbütünleşme testi yapar.
        
        Args:
            price_matrix: Sütunları sembol fiyatları olan DataFrame
            min_p_value: Maksimum kabul edilebilir p-değeri
            
        Returns:
            Dict: (symbol1, symbol2) -> CointegrationResult
        """
        symbols = price_matrix.columns.tolist()
        results = {}
        
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                sym_a, sym_b = symbols[i], symbols[j]
                
                try:
                    result = self.test_pair(
                        price_matrix[sym_a],
                        price_matrix[sym_b],
                        significance_level=min_p_value
                    )
                    
                    if result.is_cointegrated:
                        results[(sym_a, sym_b)] = result
                        
                except Exception as e:
                    print(f"Error testing pair ({sym_a}, {sym_b}): {e}")
        
        return results


# Test fonksiyonu
if __name__ == "__main__":
    print("🧪 Cointegration Module Test")
    print("=" * 50)
    
    # Test verisi oluştur
    np.random.seed(42)
    n_points = 100
    
    # İki eşbütünleşik seri oluştur
    common_trend = np.cumsum(np.random.randn(n_points)) * 0.1
    series_a = 2.0 * common_trend + np.random.randn(n_points) * 0.05
    series_b = common_trend + np.random.randn(n_points) * 0.05
    
    # Pandas Series'e çevir
    dates = pd.date_range(start='2024-01-01', periods=n_points, freq='D')
    series_a = pd.Series(series_a, index=dates, name='ASSET_A')
    series_b = pd.Series(series_b, index=dates, name='ASSET_B')
    
    # Test et
    tester = CointegrationTester(default_lookback=90)
    result = tester.test_pair(series_a, series_b)
    
    print(f"✅ Test Completed:")
    print(f"   Cointegrated: {result.is_cointegrated}")
    print(f"   P-value: {result.p_value:.6f}")
    print(f"   Test Statistic: {result.test_statistic:.4f}")
    print(f"   Hedge Ratio: {result.hedge_ratio:.4f}")
    print(f"   Lookback Window: {result.lookback_window} days")
    print(f"   Spread Mean: {result.spread_series.mean():.4f}")
    print(f"   Spread Std: {result.spread_series.std():.4f}")
    
    print("\n" + "=" * 50)
    print("✅ cointegration.py - READY (Doküman 4.1.1)")
