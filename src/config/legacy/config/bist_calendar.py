# config/bist_calendar.py
# BIST 2020-2025 Resmi Tatil ve Yarım Gün Takvimi
# Kaynak: Resmi Gazete ve BIST Verileri

from datetime import date

class BISTCalendar:
    """
    Borsa İstanbul (BIST) işlem günleri, tatiller ve yarım günler.
    Kapsam: 2020 - 2025 (Backtest ve Canlı İşlem için)
    """
    
    # --- YARIM GÜNLER (Seans 12:40'ta Biter) ---
    # Arefe Günleri ve 28 Ekim'ler
    HALF_DAYS = {
        # 2020
        date(2020, 4, 23): "KAPALI", # 23 Nisan (Tam Tatil) - Düzeltme
        date(2020, 5, 23): "12:40",  # Ramazan Arefesi (Cumartesi)
        date(2020, 7, 30): "12:40",  # Kurban Arefesi
        date(2020, 10, 28): "12:40", # Cumhuriyet Bayramı Arefesi
        # 2021
        date(2021, 5, 12): "12:40",  # Ramazan Arefesi
        date(2021, 7, 19): "12:40",  # Kurban Arefesi
        date(2021, 10, 28): "12:40", 
        # 2022
        date(2022, 5, 1): "KAPALI",  # 1 Mayıs (Pazar)
        date(2022, 7, 8): "12:40",   # Kurban Arefesi
        date(2022, 10, 28): "12:40",
        # 2023
        date(2023, 4, 20): "12:40",  # Ramazan Arefesi
        date(2023, 6, 27): "12:40",  # Kurban Arefesi
        date(2023, 10, 28): "KAPALI", # Cumartesiye denk geldiği için işlem yok
        # 2024
        date(2024, 4, 9): "12:40",   # Ramazan Arefesi
        date(2024, 6, 15): "12:40",  # Kurban Arefesi (Cumartesi)
        date(2024, 10, 28): "12:40", 
        # 2025
        date(2025, 3, 29): "12:40",  # Ramazan Arefesi (Cumartesi)
        date(2025, 6, 5): "12:40",   # Kurban Arefesi
        date(2025, 10, 28): "12:40",
    }

    # --- TAM GÜN TATİLLER (Borsa Kapalı) ---
    HOLIDAYS = {
        # SABİT RESMİ TATİLLER (Her Yıl)
        # 1 Ocak, 23 Nisan, 1 Mayıs, 19 Mayıs, 15 Temmuz, 30 Ağustos, 29 Ekim
        
        # 2020 Dini Bayramlar
        date(2020, 5, 24), date(2020, 5, 25), date(2020, 5, 26), # Ramazan
        date(2020, 7, 31), date(2020, 8, 1), date(2020, 8, 2), date(2020, 8, 3), # Kurban
        
        # 2021 Dini Bayramlar
        date(2021, 5, 13), date(2021, 5, 14), date(2021, 5, 15),
        date(2021, 7, 20), date(2021, 7, 21), date(2021, 7, 22), date(2021, 7, 23),
        
        # 2022 Dini Bayramlar
        date(2022, 5, 2), date(2022, 5, 3), date(2022, 5, 4),
        date(2022, 7, 9), date(2022, 7, 10), date(2022, 7, 11), date(2022, 7, 12),
        
        # 2023 Dini Bayramlar
        date(2023, 4, 21), date(2023, 4, 22), date(2023, 4, 23),
        date(2023, 6, 28), date(2023, 6, 29), date(2023, 6, 30), date(2023, 7, 1),
        
        # 2024 Dini Bayramlar
        date(2024, 4, 10), date(2024, 4, 11), date(2024, 4, 12),
        date(2024, 6, 16), date(2024, 6, 17), date(2024, 6, 18), date(2024, 6, 19),
        
        # 2025 Dini Bayramlar
        date(2025, 3, 30), date(2025, 3, 31), date(2025, 4, 1),
        date(2025, 6, 6), date(2025, 6, 7), date(2025, 6, 8), date(2025, 6, 9),
    }

    @staticmethod
    def _add_fixed_holidays(year_start, year_end):
        """Sabit resmi tatilleri set'e ekler."""
        fixed_dates = [
            (1, 1), (4, 23), (5, 1), (5, 19), (7, 15), (8, 30), (10, 29)
        ]
        for year in range(year_start, year_end + 1):
            for m, d in fixed_dates:
                BISTCalendar.HOLIDAYS.add(date(year, m, d))

    @staticmethod
    def is_trading_day(check_date: date) -> bool:
        """Bugün işlem var mı?"""
        # İlk çalıştırmada sabit tatilleri doldur (Lazy Load)
        if len(BISTCalendar.HOLIDAYS) < 100: 
            BISTCalendar._add_fixed_holidays(2020, 2025)
            
        if check_date.weekday() >= 5: return False # Hafta sonu
        if check_date in BISTCalendar.HOLIDAYS: return False
        
        # Yarım gün kontrolü (Eğer yarım günse işlem var, ama saat kısıtlı)
        # Yarım gün "KAPALI" olarak işaretlendiyse (Cumartesiye denk gelme vb.)
        if check_date in BISTCalendar.HALF_DAYS:
            if BISTCalendar.HALF_DAYS[check_date] == "KAPALI":
                return False
                
        return True

    @staticmethod
    def get_market_close_time(check_date: date):
        """Kapanış saati nedir? (Normalde 18:15, Yarım günde 12:40)"""
        if check_date in BISTCalendar.HALF_DAYS:
            # Yarım gün ise 12:40
            return 12, 40 
        return 18, 15

# Modül yüklenince sabit tatilleri ekle
BISTCalendar._add_fixed_holidays(2020, 2025)