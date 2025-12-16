from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

class SignalType(Enum):
    """Sinyal tipi enum'ı"""
    LONG = "LONG"
    SHORT = "SHORT"
    EXIT = "EXIT"

class SignalStatus(Enum):
    """Sinyal durumu enum'ı"""
    NEW = "NEW"
    PROCESSED = "PROCESSED"
    CANCELLED = "CANCELLED"

class SignalStrength(Enum):
    """Sinyal gücü enum'ı (Document 4.4.1)"""
    WEAK = "WEAK"
    MEDIUM = "MEDIUM"
    STRONG = "STRONG"

@dataclass
class Signal:
    """FAANG Standartlarında Signal Entity"""
    
    # Primary fields
    signal_id: str
    generated_time: datetime
    symbol: str
    signal_type: SignalType
    z_score: float
    
    # Optional fields
    confidence_score: Optional[float] = None
    status: SignalStatus = SignalStatus.NEW
    metadata: Optional[Dict[str, Any]] = None
    
    # Calculated properties
    @property
    def is_valid(self) -> bool:
        """Sinyal geçerli mi?"""
        # Document 4.3.1'deki Z-Score eşikleri
        min_z_threshold = 0.5  # Minimum Z-Score eşiği
        return abs(self.z_score) >= min_z_threshold
    
    def is_expired(self, expiry_minutes: int = 5) -> bool:
        """
        Sinyal süresi doldu mu?
        Varsayılan: 5 dakika
        """
        age_minutes = (datetime.now() - self.generated_time).total_seconds() / 60
        return age_minutes > expiry_minutes
    
    def get_strength(self) -> SignalStrength:
        """
        Sinyal gücünü belirle
        Document 4.4.1'deki hibrit ağırlıklandırma mantığı
        """
        z_abs = abs(self.z_score)
        confidence = self.confidence_score or 0.5  # Default confidence
        
        # Document 4.4.1'deki kurallara göre
        if z_abs >= 2.5 and confidence >= 0.7:
            return SignalStrength.STRONG
        elif z_abs >= 2.0 and confidence >= 0.5:
            return SignalStrength.MEDIUM
        else:
            return SignalStrength.WEAK
    
    def get_final_score(self) -> float:
        """
        Hibrit sinyal skoru hesapla (Document 4.4.1)
        Z_final = Z_stat * (1 - α) + Z_ai * α
        """
        alpha = self.confidence_score or 0.6  # Default alpha weight
        # Burada Z_ai yerine Z_score kullanıyoruz (basitleştirilmiş)
        z_final = self.z_score * (1 - alpha) + (self.z_score * 0.8) * alpha
        return z_final
