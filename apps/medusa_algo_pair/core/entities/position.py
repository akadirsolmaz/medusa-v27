# position.py - MEDUSA V2.7 Platinum
# Pozisyon Entity - A??k pozisyon varl???
# Dok?man Referans?: B?l?m 2.5.2 - Aktif Pozisyonlar Tablosu

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Tuple
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)

class PositionStatus(Enum):
    """Pozisyon durum enum"""
    OPEN = 'OPEN'
    CLOSED = 'CLOSED'
    PENDING_CLOSE = 'PENDING_CLOSE'

@dataclass
class Position:
    """
    A??k pozisyon entity'si. Broker'daki pozisyon durumunu temsil eder.
    """

    # Broker taraf?ndan atanan benzersiz kimlik
    ticket_id: int

    # Zorunlu alanlar
    symbol: str           # ??lem g?ren sembol
    volume: float         # Pozisyon b?y?kl??? (lot/kontrat adedi)
    entry_price: float    # Giri? fiyat? (ortalama maliyet)
    open_time: datetime   # Pozisyonun a??ld??? zaman
    status: PositionStatus = PositionStatus.OPEN  # Pozisyon durumu

    # Opsiyonel/Risk y?netimi alanlar?
    sl_price: Optional[float] = None        # Stop-Loss seviyesi
    tp_price: Optional[float] = None        # Take-Profit seviyesi
    current_zscore: Optional[float] = None  # A??ld??? andaki Z-Score
    risk_amount: Decimal = field(default_factory=lambda: Decimal('0.00'))  # Risk tutar? (TL)

    # Hesaplanan ?zellikler
    @property
    def duration_seconds(self) -> float:
        """Pozisyonun a??k kalma s?resi (saniye)."""
        return (datetime.now() - self.open_time).total_seconds()

    @property
    def duration_minutes(self) -> float:
        """Pozisyonun a??k kalma s?resi (dakika)."""
        return self.duration_seconds / 60

    @property
    def duration_hours(self) -> float:
        """Pozisyonun a??k kalma s?resi (saat)."""
        return self.duration_seconds / 3600

    def calculate_pnl(self, current_price: float) -> float:
        """Mevcut PnL'yi hesaplar."""
        # Basit PnL hesaplama (long pozisyon i?in)
        price_diff = current_price - self.entry_price
        return price_diff * self.volume

    def calculate_pnl_percentage(self, current_price: float) -> float:
        """Mevcut PnL y?zdesini hesaplar."""
        if self.entry_price == 0:
            return 0.0
        pnl = self.calculate_pnl(current_price)
        invested = self.entry_price * self.volume
        return (pnl / invested) * 100 if invested != 0 else 0.0

    def is_stop_loss_hit(self, current_price: float) -> Tuple[bool, Optional[str]]:
        """Stop-Loss seviyesinin a??l?p a??lmad???n? kontrol eder."""
        if self.sl_price is None:
            return False, None

        # Long pozisyon i?in
        if current_price <= self.sl_price:
            return True, f"SL hit: {current_price} <= {self.sl_price}"

        # Short pozisyon i?in (ters y?n)
        if current_price >= self.sl_price:
            return True, f"SL hit: {current_price} >= {self.sl_price}"

        return False, None

    def is_take_profit_hit(self, current_price: float) -> Tuple[bool, Optional[str]]:
        """Take-Profit seviyesinin a??l?p a??lmad???n? kontrol eder."""
        if self.tp_price is None:
            return False, None

        # Long pozisyon i?in
        if current_price >= self.tp_price:
            return True, f"TP hit: {current_price} >= {self.tp_price}"

        # Short pozisyon i?in
        if current_price <= self.tp_price:
            return True, f"TP hit: {current_price} <= {self.tp_price}"

        return False, None

    def is_force_close_time(self, force_close_hour: int = 17,
                           force_close_minute: int = 50) -> bool:
        """17:50 zorunlu kapan?? zaman? olup olmad???n? kontrol eder."""
        now = datetime.now()
        return (now.hour == force_close_hour and
                now.minute >= force_close_minute)

    def update_stop_loss(self, new_sl: float, reason: str = "") -> None:
        """Stop-Loss seviyesini g?nceller."""
        old_sl = self.sl_price
        self.sl_price = new_sl
        logger.info(f"Position {self.ticket_id} SL updated: {old_sl} -> {new_sl} ({reason})")

    def update_take_profit(self, new_tp: float, reason: str = "") -> None:
        """Take-Profit seviyesini g?nceller."""
        old_tp = self.tp_price
        self.tp_price = new_tp
        logger.info(f"Position {self.ticket_id} TP updated: {old_tp} -> {new_tp} ({reason})")

    def to_dict(self) -> dict:
        """Pozisyonu dictionary format?na d?n??t?r?r."""
        return {
            "ticket_id": self.ticket_id,
            "symbol": self.symbol,
            "volume": self.volume,
            "entry_price": self.entry_price,
            "open_time": self.open_time.isoformat(),
            "status": self.status.value,
            "sl_price": self.sl_price,
            "tp_price": self.tp_price,
            "current_zscore": self.current_zscore,
            "risk_amount": float(self.risk_amount),
            "duration_seconds": self.duration_seconds,
            "duration_minutes": self.duration_minutes,
            "duration_hours": self.duration_hours,
        }

    @classmethod
    def from_broker_data(cls, broker_data: dict) -> 'Position':
        """Broker'dan gelen veriden Position entity olu?turur."""
        return cls(
            ticket_id=broker_data.get("ticket_id", 0),
            symbol=broker_data.get("symbol", ""),
            volume=broker_data.get("volume", 0.0),
            entry_price=broker_data.get("entry_price", 0.0),
            open_time=broker_data.get("open_time", datetime.now()),
            status=PositionStatus(broker_data.get("status", "OPEN")),
            sl_price=broker_data.get("sl_price"),
            tp_price=broker_data.get("tp_price"),
            current_zscore=broker_data.get("current_zscore"),
            risk_amount=Decimal(str(broker_data.get("risk_amount", 0.0)))
        )

    def __str__(self) -> str:
        """Pozisyonun string g?sterimi."""
        return (f"Position({self.symbol}, Ticket:{self.ticket_id}, "
                f"Volume:{self.volume}, Entry:{self.entry_price}, "
                f"Status:{self.status.value}, Duration:{self.duration_minutes:.1f}min)")

if __name__ == "__main__":
    # Test
    from datetime import datetime, timedelta

    test_position = Position(
        ticket_id=123456,
        symbol="F_AKBNK1224",
        volume=10.5,
        entry_price=150.25,
        open_time=datetime.now() - timedelta(hours=2),
        status=PositionStatus.OPEN,
        sl_price=145.50,
        tp_price=160.00,
        current_zscore=2.1,
        risk_amount=Decimal("3150.75")
    )

    print("Position Entity Test:")
    print(f"Position: {test_position}")
    print(f"Duration: {test_position.duration_hours:.2f} hours")

    current_price = 155.75
    pnl = test_position.calculate_pnl(current_price)
    pnl_percent = test_position.calculate_pnl_percentage(current_price)
    print(f"PnL at {current_price}: {pnl:.2f} TL ({pnl_percent:.2f}%)")

    sl_hit, sl_reason = test_position.is_stop_loss_hit(current_price)
    tp_hit, tp_reason = test_position.is_take_profit_hit(current_price)
    print(f"SL Hit: {sl_hit} ({sl_reason})")
    print(f"TP Hit: {tp_hit} ({tp_reason})")

    force_close = test_position.is_force_close_time()
    print(f"Force Close Time (17:50): {force_close}")
