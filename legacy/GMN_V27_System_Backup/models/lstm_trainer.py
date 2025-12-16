# models/lstm_trainer.py

import sys
import os
import logging
import pandas as pd
import numpy as np
import pyodbc
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from datetime import datetime
from sklearn.preprocessing import MinMaxScaler
import joblib

# Yol Düzeltmesi (Config erişimi için)
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import GMNConfig
from models.kalman import HybridKalmanFilter

# --- LOG AYARLARI ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("AI_TRAINER")

# --- MODEL MİMARİSİ (Canlıda kullanılacak yapı) ---
class HybridLSTM(nn.Module):
    def __init__(self, input_size=1, hidden_size=64, num_layers=2, output_size=1, dropout=0.2):
        super(HybridLSTM, self).__init__()
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        # LSTM Katmanı: Zaman serisindeki desenleri yakalar
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True, dropout=dropout)
        
        # Tam Bağlantılı Katman: Sonucu Z-Score tahminine çevirir
        # NOT: 'fc' ismi, Engine tarafındaki 'linear' ile uyuşmazlık yaratmıştı.
        # Şimdi her iki tarafta da (Trainer ve Engine) 'fc' kullanıyoruz.
        self.fc = nn.Linear(hidden_size, output_size)

    def forward(self, x):
        # x shape: (batch_size, seq_len, input_size)
        h0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        c0 = torch.zeros(self.num_layers, x.size(0), self.hidden_size).to(x.device)
        
        out, _ = self.lstm(x, (h0, c0))
        
        # Sadece son zaman adımının çıktısını al
        out = self.fc(out[:, -1, :])
        return out

class SpreadDataset(Dataset):
    def __init__(self, sequences, targets):
        self.sequences = torch.FloatTensor(sequences)
        self.targets = torch.FloatTensor(targets)
        
    def __len__(self):
        return len(self.sequences)
        
    def __getitem__(self, idx):
        return self.sequences[idx], self.targets[idx]

class AITrainer:
    def __init__(self):
        self.config = GMNConfig()
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        logger.info(f"⚙️ Eğitim Cihazı: {self.device}")
        
        # Hiperparametreler
        self.SEQ_LENGTH = 60   # Geriye dönük 60 bar (15 saatlik hafıza)
        self.PREDICT_STEP = 1  # 1 adım sonrasını tahmin et
        self.EPOCHS = 20
        self.BATCH_SIZE = 32
        self.LEARNING_RATE = 0.001

    def fetch_training_data(self, symbol1, symbol2, start_date, end_date):
        """Cold DB'den iki sembolün verisini çeker ve birleştirir."""
        logger.info(f"📥 Veri Çekiliyor: {symbol1} vs {symbol2}")
        conn = pyodbc.connect(self.config.DB_CONN_COLD)
        
        def get_df(sym):
            # Vade tarihli ve tarihsiz sembolleri kapsa
            query = f"""
                SELECT BarTime, [Close] 
                FROM [dbo].[MarketData] 
                WHERE (Symbol = 'F_{sym}' OR Symbol LIKE 'F_{sym}%')
                AND BarTime BETWEEN '{start_date}' AND '{end_date}'
                ORDER BY BarTime ASC
            """
            df = pd.read_sql(query, conn)
            if df.empty: return df
            
            df['BarTime'] = pd.to_datetime(df['BarTime'])
            # Duble kayıtları temizle
            df = df.drop_duplicates(subset=['BarTime'], keep='last')
            
            df.set_index('BarTime', inplace=True)
            # Dakikalık veriyi 15 dakikalığa çevir (Gürültü azaltma)
            df = df.resample(self.config.SIGNAL_TIMEFRAME).agg({'Close': 'last'}).dropna()
            return df

        df1 = get_df(symbol1)
        df2 = get_df(symbol2)
        conn.close()

        if df1.empty or df2.empty:
            return pd.DataFrame()

        # Birleştir (Inner Join - Sadece ortak zamanlar)
        data = pd.merge(df1, df2, left_index=True, right_index=True, suffixes=('_1', '_2'))
        return data

    def prepare_features(self, df):
        """Kalman Filtresi ile Spread ve Z-Score üretir."""
        logger.info("🧮 Özellik Mühendisliği (Feature Engineering)...")
        
        kf = HybridKalmanFilter()
        spreads = []
        
        # Kalman ile dinamik spread hesapla
        for i in range(len(df)):
            p1 = df.iloc[i]['Close_1']
            p2 = df.iloc[i]['Close_2']
            beta = kf.update(p1, p2)
            spread = np.log(p1) - beta * np.log(p2)
            spreads.append(spread)
            
        df['Spread'] = spreads
        
        # Rolling Z-Score
        window = self.config.COINT_WINDOW
        df['Mean'] = df['Spread'].rolling(window=window).mean()
        df['Std'] = df['Spread'].rolling(window=window).std()
        
        # Std 0 olursa bölme hatasını önle
        df['Z_Score'] = np.where(df['Std'] != 0, (df['Spread'] - df['Mean']) / df['Std'], 0)
        
        df.dropna(inplace=True)
        return df[['Z_Score']] # Sadece Z-Score üzerinden eğitim yapacağız

    def create_sequences(self, data):
        """LSTM için kayan pencere (Sliding Window) dizileri oluşturur."""
        sequences = []
        targets = []
        
        # Veri tipini kontrol et ve numpy array'e çevir
        if isinstance(data, pd.DataFrame):
            data_array = data.values
        else:
            data_array = data
            
        for i in range(len(data_array) - self.SEQ_LENGTH - self.PREDICT_STEP):
            seq = data_array[i : i + self.SEQ_LENGTH]
            target = data_array[i + self.SEQ_LENGTH + self.PREDICT_STEP - 1] # Gelecekteki Z-Score
            sequences.append(seq)
            targets.append(target)
            
        return np.array(sequences), np.array(targets)

    def train(self, pair_name, s1, s2):
        # 1. Veri Hazırlığı
        # Son 2 yılın verisini al
        start_date = "2023-01-01"
        end_date = datetime.now().strftime('%Y-%m-%d')
        
        df = self.fetch_training_data(s1, s2, start_date, end_date)
        if len(df) < 500:
            logger.error(f"❌ Yetersiz veri ({len(df)} bar). Eğitim iptal.")
            return

        df_features = self.prepare_features(df)
        
        # Normalizasyon (-1 ile 1 arası, Z-Score için uygun)
        scaler = MinMaxScaler(feature_range=(-1, 1))
        # fit_transform numpy array döndürür
        data_scaled = scaler.fit_transform(df_features)
        
        # Scaler'ı kaydet (Canlıda kullanmak için)
        scaler_path = f"models/saved_models/scaler_{pair_name}.pkl"
        os.makedirs(os.path.dirname(scaler_path), exist_ok=True)
        joblib.dump(scaler, scaler_path)

        # Dataset oluştur (Artık numpy array kabul ediyor)
        X, y = self.create_sequences(data_scaled)
        
        if len(X) == 0:
            logger.error("❌ Dizi oluşturulamadı (Veri yetersiz).")
            return

        # Train/Test Split (%80 Eğitim)
        train_size = int(len(X) * 0.8)
        X_train, X_test = X[:train_size], X[train_size:]
        y_train, y_test = y[:train_size], y[train_size:]
        
        # Veriyi Tensor'a çevir
        train_dataset = SpreadDataset(X_train, y_train)
        train_loader = DataLoader(train_dataset, batch_size=self.BATCH_SIZE, shuffle=True)
        
        # 2. Model Kurulumu
        model = HybridLSTM(input_size=1).to(self.device)
        criterion = nn.MSELoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=self.LEARNING_RATE)
        
        # 3. Eğitim Döngüsü
        logger.info(f"🏋️ Eğitim Başlıyor: {pair_name} ({self.EPOCHS} Epoch)")
        model.train()
        
        for epoch in range(self.EPOCHS):
            total_loss = 0
            for seqs, labels in train_loader:
                seqs, labels = seqs.to(self.device), labels.to(self.device)
                
                optimizer.zero_grad()
                outputs = model(seqs)
                loss = criterion(outputs, labels)
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
            
            if (epoch+1) % 5 == 0:
                logger.info(f"   Epoch [{epoch+1}/{self.EPOCHS}], Loss: {total_loss/len(train_loader):.6f}")

        # 4. Modeli Kaydet
        model_path = f"models/saved_models/lstm_{pair_name}.pth"
        torch.save(model.state_dict(), model_path)
        logger.info(f"✅ Model Kaydedildi: {model_path}")
        logger.info("-" * 40)

if __name__ == "__main__":
    # Test Eğitimi
    trainer = AITrainer()
    
    # THYAO ve PGSUS için eğitim başlat
    trainer.train("THYAO_PGSUS", "THYAO", "PGSUS")