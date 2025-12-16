# =============================================================================
# MEDUSA V2.7 ARCHITECTURE SCAFFOLDER
# -----------------------------------------------------------------------------
# Dosya: setup_architecture.py
# Açıklama: Proje mimarisini ve gerekli dosyaları standartlara uygun şekilde
#           otomatik olarak oluşturur.
# =============================================================================

import os
from pathlib import Path

# Proje Kök Dizini (Scriptin çalıştığı yer)
BASE_DIR = Path.cwd() / "src"

# Klasör Yapısı ve Dosyalar
STRUCTURE = {
    "config": {
        "files": ["settings.py"],
        "step": 1,
        "desc": "Legacy Config Wrapper"
    },
    "core/entities": {
        "files": ["position.py", "portfolio.py"],
        "step": 2,
        "desc": "Domain Entities & Data Schemas"
    },
    "infrastructure/market_data": {
        "files": ["hot_db_provider.py"],
        "step": 3,
        "desc": "SQL Market Data Provider"
    },
    "infrastructure/execution": {
        "files": ["mt5_gateway.py"],
        "step": 4,
        "desc": "MT5 Order Execution Gateway"
    },
    "strategies/pairs_trading": {
        "files": ["signals.py", "engine.py"],
        "step": 5,
        "desc": "Pairs Trading Strategy Logic"
    },
    "risk_management": {
        "files": ["risk_engine.py"],
        "step": 6,
        "desc": "Risk Management Module"
    },
    "": { # Root of src
        "files": ["main.py"],
        "step": 7,
        "desc": "Application Entry Point"
    }
}

def get_header(filename, step, desc):
    """Standart FAANG Başlık Formatı Oluşturur"""
    return f'''# =============================================================================
# MEDUSA V2.7 HYBRID TRADING SYSTEM
# -----------------------------------------------------------------------------
# Dosya: src/{filename}
# Mimari Adım: {step}
# Versiyon: 1.0.0
# Açıklama: {desc}
# =============================================================================

'''

def create_structure():
    print(f"🚀 MEDUSA Mimarisi Kuruluyor: {BASE_DIR}")
    
    # Src klasörünü oluştur
    if not BASE_DIR.exists():
        BASE_DIR.mkdir()
        print(f"📁 Oluşturuldu: src/")

    # Her modül için döngü
    for folder, info in STRUCTURE.items():
        # Klasör yolunu belirle
        target_dir = BASE_DIR / folder
        
        # Klasörü oluştur
        if not target_dir.exists():
            target_dir.mkdir(parents=True, exist_ok=True)
            print(f"📁 Klasör: src/{folder}")
            
        # __init__.py ekle (Python paketi olması için)
        init_file = target_dir / "__init__.py"
        if not init_file.exists():
            init_file.touch()

        # Dosyaları oluştur
        for file_name in info["files"]:
            file_path = target_dir / file_name
            
            # Eğer dosya zaten varsa ve içi doluysa dokunma (Override koruması)
            if file_path.exists() and file_path.stat().st_size > 0:
                print(f"   ⚠️ Atlandı (Zaten var): {file_name}")
                continue
                
            # Dosyayı oluştur ve başlığı yaz
            with open(file_path, "w", encoding="utf-8") as f:
                header = get_header(
                    f"{folder}/{file_name}" if folder else file_name,
                    info["step"],
                    info["desc"]
                )
                f.write(header)
                # Placeholder kod
                f.write("import logging\n\nlogger = logging.getLogger(__name__)\n")
                
            print(f"   ✅ Oluşturuldu: {file_name}")

    print("\n✨ MİMARİ KURULUMU TAMAMLANDI.")

if __name__ == "__main__":
    create_structure()