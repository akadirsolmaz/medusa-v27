# models/lstm_engine.py

import torch
import torch.nn as nn
import pandas as pd

class HybridLSTM(nn.Module):
    """
    V27 için temel LSTM Mimarisi.
    NOT: Bu yapı, lstm_trainer.py içindeki eğitim mimarisiyle (fc katmanı) BİREBİR aynı olmalıdır.
    """
    def __init__(self, input_size=1, hidden_layer_size=64, num_layers=2, output_size=1):
        super().__init__()
        self.hidden_layer_size = hidden_layer_size
        self.num_layers = num_layers
        
        # LSTM Katmanı
        self.lstm = nn.LSTM(input_size, hidden_layer_size, num_layers, 
                           batch_first=True, dropout=0.2)
        
        # DÜZELTME: Katman adı 'linear' DEĞİL 'fc' olmalıdır (Trainer ile uyum için)
        self.fc = nn.Linear(hidden_layer_size, output_size)

    def forward(self, input_seq):
        # Başlangıç gizli durumlarını oluşturma
        h0 = torch.zeros(self.num_layers, input_seq.size(0), self.hidden_layer_size).to(input_seq.device)
        c0 = torch.zeros(self.num_layers, input_seq.size(0), self.hidden_layer_size).to(input_seq.device)
        
        # LSTM ileri besleme
        lstm_out, (h_n, c_n) = self.lstm(input_seq, (h0, c0))
        
        # Son gizli durumu (h_n) al ve FC katmana gönder
        prediction = self.fc(h_n[-1])
        return prediction

class AIEngine:
    def __init__(self, model_path="models/lstm_weights.pth"):
        self.model = HybridLSTM()
        self.model_path = model_path
        
    def predict_next_z(self, pair_key: str, z_score_series: pd.Series) -> float:
        # Bu metot artık SignalEngine içinde yönetiliyor, 
        # ancak yapısal bütünlük için burada bir şablon olarak kalabilir.
        if len(z_score_series) == 0:
            return 0.0
        return 0.0