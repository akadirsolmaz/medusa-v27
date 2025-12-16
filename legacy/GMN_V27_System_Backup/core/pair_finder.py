# core/pair_finder.py (FULL SCAN VERSION)

from typing import List, Tuple
import itertools

class HybridPairFinder:
    """
    Verilen sembol listesinden olası tüm Pair (Çift) kombinasyonlarını üretir.
    """
    def __init__(self, config=None):
        self.config = config
        
        # Sektör Tanımları (Aynı sektörden eşleşmeleri önceliklendirmek için - Opsiyonel)
        self.SECTORS = {
            "BANK": ["AKBNK", "GARAN", "HALKB", "ISCTR", "SKBNK", "TSKB", "VAKBN", "YKBNK"],
            "HOLD": ["SAHOL", "KCHOL", "DOHOL", "TKFEN"],
            "METAL": ["EREGL", "KRDMD"],
            "HAV": ["THYAO", "PGSUS", "TAVHL"],
            "PERA": ["BIMAS", "MGROS", "SOKM"],
            "TELE": ["TCELL", "TTKOM"],
            "ENER": ["TUPRS", "PETKM", "AKSEN", "ENJSA"]
        }

    def get_potential_pairs(self, symbol_list: List[str]) -> List[Tuple[str, str, str]]:
        """
        Gelen sembol listesindeki (Örn: ['AKBNK', 'GARAN', ...]) tüm ikili kombinasyonları döndürür.
        Dönüş Formatı: [('AKBNK', 'GARAN', 'CONT'), ...]
        """
        # XU030 bir hisse değildir, genelde sağ bacak (hedge) olarak kullanılır ama
        # şimdilik onu da normal bir varlık gibi kombinasyonlara katalım.
        
        # itertools.combinations ile sırasız ikililer (A-B ile B-A aynıdır)
        # Sadece likit olanları seçmek performansı artırır ama biz hepsine bakalım.
        
        all_pairs = []
        
        # Listeden boş veya None olanları temizle
        clean_list = [s for s in symbol_list if s]
        
        # Kombinasyonları üret
        combos = list(itertools.combinations(clean_list, 2))
        
        for s1, s2 in combos:
            # Filtre: Aynı sektördekileri veya Endeks bazlıları seçebiliriz.
            # Şimdilik "Herkes Herkesle" (All-to-All) mantığıyla gidelim.
            
            # Vade etiketi olarak 'CONT' (Continuous) kullanıyoruz.
            all_pairs.append((s1, s2, "CONT"))
            
        return all_pairs