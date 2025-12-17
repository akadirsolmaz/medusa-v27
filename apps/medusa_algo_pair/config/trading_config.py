# trading_config.py - MEDUSA V2.7 Platinum
# Ticaret sembolleri ve strateji parametreleri
# Dok?man Referans?: B?l?m 5.4.1 Sekt?r Maruziyet Limiti

from typing import Dict, List, Set, Any

# === B?ST Sembol Listesi ===
SYMBOLS = [
    # Bankac?l?k
    "AKBNK", "GARAN", "HALKB", "ISCTR", "TSKB", "VAKBN", "YKBNK",
    # Holding
    "SAHOL", "KCHOL", "DOHOL", "TKFEN",
    # Enerji
    "TUPRS", "PETKM", "AKSEN", "ENJSA",
    # End?stri
    "EREGL", "KRDMD", "CIMSA",
    # Havayolu
    "THYAO", "PGSUS", "TAVHL",
    # Perakende
    "BIMAS", "MGROS", "SOKM",
    # Telekom
    "TCELL", "TTKOM",
    # Di?er
    "ASELS", "FROTO", "TOASO", "ARCLK", "SISE"
]

# === Sekt?r Haritas? (SECTOR_MAP) ===
SECTOR_MAP: Dict[str, str] = {
    # Bankac?l?k
    "AKBNK": "BANK", "GARAN": "BANK", "HALKB": "BANK",
    "ISCTR": "BANK", "TSKB": "BANK", "VAKBN": "BANK", "YKBNK": "BANK",

    # Holding
    "SAHOL": "HOLD", "KCHOL": "HOLD", "DOHOL": "HOLD", "TKFEN": "HOLD",

    # Enerji
    "TUPRS": "ENERJI", "PETKM": "ENERJI", "AKSEN": "ENERJI", "ENJSA": "ENERJI",

    # End?stri/Metal
    "EREGL": "METAL", "KRDMD": "METAL", "CIMSA": "INSAAT",
    
    # Havayolu
    "THYAO": "HAVAYOLU", "PGSUS": "HAVAYOLU", "TAVHL": "HAVAYOLU",
    
    # Perakende
    "BIMAS": "PERAKENDE", "MGROS": "PERAKENDE", "SOKM": "PERAKENDE",
    
    # Telekom
    "TCELL": "TELEKOM", "TTKOM": "TELEKOM",
    
    # Di?er
    "ASELS": "SAVUNMA", "FROTO": "OTO", "TOASO": "OTO", 
    "ARCLK": "GIDA", "SISE": "CAM"
}

# === YARDIMCI FONKS?YONLAR ===
def get_sector(symbol: str) -> str:
    """Sembol?n sekt?r?n? d?nd?r?r."""
    return SECTOR_MAP.get(symbol, "UNKNOWN")

def get_symbols_by_sector(sector: str) -> List[str]:
    """Belirtilen sekt?rdeki sembolleri d?nd?r?r."""
    return [sym for sym, sec in SECTOR_MAP.items() if sec == sector]

def get_mt5_symbol(base_symbol: str, month_code: str = "12", year_code: str = "24") -> str:
    """MT5 sembol ad?n? olu?turur (?rn: F_AKBNK1224)."""
    return f"F_{base_symbol}{month_code}{year_code}"

def validate_symbol(symbol: str) -> bool:
    """Sembol?n ge?erli olup olmad???n? kontrol eder."""
    return symbol in SYMBOLS

# === ANA KONF?G?RASYON FONKS?YONU ===
def get_trading_config() -> Dict[str, Any]:
    """Ana ticaret konfig?rasyonunu d?nd?r?r."""
    config = {
        "symbols": SYMBOLS,
        "sector_map": SECTOR_MAP,
        "total_symbols": len(SYMBOLS),
        "total_sectors": len(set(SECTOR_MAP.values()))
    }
    return config

if __name__ == "__main__":
    print("Trading Config Test:")
    config = get_trading_config()
    print(f"Toplam sembol say?s?: {config['total_symbols']}")
    print(f"Sekt?r say?s?: {config['total_sectors']}")
    print(f"AKBNK sekt?r?: {get_sector('AKBNK')}")
    print(f"Bankac?l?k sembolleri: {get_symbols_by_sector('BANK')[:3]}...")
