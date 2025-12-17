# signal.py - MEDUSA V2.7 Platinum
# Sinyal Entity - Veritabanından bağımsız temel iş varlığı
# Doküman Referansı: Bölüm 2.5.1 - Sinyal Kayıt Tablosu

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import uuid
from enum import Enum

class SignalType(Enum):
    """Sinyal tipleri."""
    LONG = "LONG"      # Alım signal (A al, B sat)
    SHORT = "SHORT"    # Satım signal (A sat, B al)
    EXIT = "EXIT"  # Exit signal

class SignalStatus(Enum):
    """Sinyal durumları."""
    NEW = 0        # Yeni oluşturuldu
    PROCESSED = 1  # İşlendi
    CANCELLED = 2  # İptal edildi

@dataclass
class Signal:
    """
    Algoritma tarafından üretilen sinyal entity'si.
    Veritabanından bağımsız, saf iş mantığı içerir.
    """
    
    # Zorunlu alanlar
    symbol: str                    # İlgili sembol veya çift (örn: "AKBNK-GARAN")
    signal_type: SignalType        # Sinyal tipi
    score: float                   # Z-Score veya AI Güven Skoru
    
    # Opsiyonel/Otomatik alanlar
    signal_id: uuid.UUID = field(default_factory=uuid.uuid4)
    generated_time: datetime = field(default_factory=datetime.now)
    status: SignalStatus = SignalStatus.NEW
    metadata: Optional[Dict[str, Any]] = field(default=None)
    
    # Hesaplanan özellikler
    @property
    def is_valid(self) -> bool:
        """signaln geçerli olup olmadığını kontrol eder."""
        return (
            self.status != SignalStatus.CANCELLED
            and abs(self.score) > 0  # Score 0 olamaz
            and len(self.symbol) > 0
        )
    
    @property
    def is_entry_signal(self) -> bool:
        """Giriş signal olup olmadığını kontrol eder."""
        return self.signal_type in [SignalType.LONG, SignalType.SHORT]
    
    @property
    def is_exit_signal(self) -> bool:
        """Çıkış signal olup olmadığını kontrol eder."""
        return self.signal_type == SignalType.EXIT
    
    def to_dict(self) -> Dict[str, Any]:
        """signal dictionary formatına dönüştürür."""
        return {
            "signal_id": str(self.signal_id),
            "generated_time": self.generated_time.isoformat(),
            "symbol": self.symbol,
            "signal_type": self.signal_type.value,
            "score": self.score,
            "status": self.status.value,
            "metadata": self.metadata or {},
            "is_valid": self.is_valid,
            "is_entry": self.is_entry_signal,
            "is_exit": self.is_exit_signal,
        }
    
    def mark_processed(self) -> None:
        """signal işlendi olarak işaretler."""
        self.status = SignalStatus.PROCESSED
    
    def mark_cancelled(self) -> None:
        """signal iptal edildi olarak işaretler."""
        self.status = SignalStatus.CANCELLED
    
    @classmethod
    def create_long_signal(cls, symbol: str, score: float, 
                          metadata: Optional[Dict] = None) -> 'Signal':
        """LONG signal oluşturur."""
        return cls(
            symbol=symbol,
            signal_type=SignalType.LONG,
            score=score,
            metadata=metadata
        )
    
    @classmethod
    def create_short_signal(cls, symbol: str, score: float,
                           metadata: Optional[Dict] = None) -> 'Signal':
        """SHORT signal oluşturur."""
        return cls(
            symbol=symbol,
            signal_type=SignalType.SHORT,
            score=score,
            metadata=metadata
        )
    
    @classmethod
    def create_exit_signal(cls, symbol: str, score: float = 0.0,
                          metadata: Optional[Dict] = None) -> 'Signal':
        """EXIT signal oluşturur."""
        return cls(
            symbol=symbol,
            signal_type=SignalType.EXIT,
            score=score,
            metadata=metadata
        )
    
    def __str__(self) -> str:
        """signaln string gösterimi."""
        return (f"Signal({self.symbol}, {self.signal_type.value}, "
                f"score={self.score:.2f}, status={self.status.name})")

if __name__ == "__main__":
    # Test
    long_signal = Signal.create_long_signal("AKBNK-GARAN", 2.5, {"z_score": 2.5})
    short_signal = Signal.create_short_signal("THYAO-PGSUS", -2.1, {"confidence": 0.8})
    exit_signal = Signal.create_exit_signal("AKBNK-GARAN")
    
    print("Signal Entity Test:")
    print(f"Long Signal: {long_signal}")
    print(f"Short Signal: {short_signal}")
    print(f"Exit Signal: {exit_signal}")
    print(f"Long Signal is_valid: {long_signal.is_valid}")
    print(f"Long Signal is_entry: {long_signal.is_entry_signal}")
    
    long_signal.mark_processed()
    print(f"After process: {long_signal.status}")

