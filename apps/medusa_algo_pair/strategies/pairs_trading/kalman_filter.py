import numpy as np

class HybridKalmanFilter:
    """
    V27 için Dinamik Beta (Hedge Oranı) Hesaplayıcısı.
    
    Matematiksel Model:
    y(t) = beta(t) * x(t) + e(t)  (Gözlem Denklemi)
    beta(t) = beta(t-1) + w(t)    (Durum Denklemi)
    
    Burada:
    y = Bağımlı Değişken (Örn: AKBNK)
    x = Bağımsız Değişken (Örn: GARAN)
    beta = Hedge Oranı (Zamanla değişir)
    """
    
    def __init__(self, delta=1e-5, R=1e-3, initial_beta=1.0):
        """
        delta: Süreç gürültüsü (Process Noise Covariance) - Beta'nın ne kadar hızlı değişebileceği.
        R: Ölçüm gürültüsü (Measurement Noise Variance) - Piyasadaki gürültü seviyesi.
        """
        self.n_dim = 1 # Tek bir durumu (Beta) takip ediyoruz
        
        # Durum Değişkeni (Beta)
        self.state_mean = np.zeros(self.n_dim) + initial_beta 
        
        # Durum Kovaryansı (Hata Payımız)
        self.state_cov = np.ones((self.n_dim, self.n_dim)) 
        
        # Süreç Gürültüsü Kovaryansı (Q)
        self.process_noise_cov = np.eye(self.n_dim) * delta
        
        # Ölçüm Gürültüsü varyansı (R)
        self.measurement_noise_var = R

    def update(self, y: float, x: float) -> float:
        """
        Yeni fiyat verileriyle Beta'yı günceller.
        y: Bağımlı varlık fiyatı (Price 1)
        x: Bağımsız varlık fiyatı (Price 2)
        
        Dönüş: Güncellenmiş Beta
        """
        # 1. Tahmin Adımı (Prediction)
        # Beta'nın bir önceki adımla aynı olduğunu varsayıyoruz (Random Walk)
        # state_mean = state_mean_prev
        # Kovaryansa belirsizlik ekle
        self.state_cov = self.state_cov + self.process_noise_cov

        # 2. Güncelleme Adımı (Correction)
        # Gözlem matrisi H = [x]
        H = np.array([[x]])
        
        # Beklenen fiyat hatası (Innovation)
        prediction_error = y - (H @ self.state_mean)[0]
        
        # Yenilik kovaryansı (S)
        S = (H @ self.state_cov @ H.T)[0, 0] + self.measurement_noise_var
        
        # Kalman Kazancı (K) - Hatayı ne kadar ciddiye alacağız?
        K = self.state_cov @ H.T / S
        
        # Durumu güncelle (Yeni Beta)
        self.state_mean = self.state_mean + K.flatten() * prediction_error
        
        # Kovaryansı güncelle (Belirsizliği azalt)
        I = np.eye(self.n_dim)
        self.state_cov = (I - K @ H) @ self.state_cov
        
        # Yeni Beta'yı döndür
        return float(self.state_mean[0])