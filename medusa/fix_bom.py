import os
import codecs

# Proje kök dizini (Scriptin çalıştığı yer)
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

def remove_bom(filepath):
    """Dosyadan BOM karakterini temizler"""
    try:
        with open(filepath, 'rb') as f:
            content = f.read()
            
        if content.startswith(codecs.BOM_UTF8):
            clean_content = content[3:]  # İlk 3 byte'ı (BOM) at
            with open(filepath, 'wb') as f:
                f.write(clean_content)
            print(f"✅ BOM Temizlendi: {filepath}")
            return True
    except Exception as e:
        print(f"❌ Hata ({filepath}): {e}")
    return False

def scan_and_fix(directory):
    """Klasörü tarar ve temizler"""
    count = 0
    print(f"🔍 Tarama Başlatıldı: {directory}")
    for root, _, files in os.walk(directory):
        if 'venv' in root or '.git' in root or '__pycache__' in root:
            continue
            
        for file in files:
            if file.endswith('.py'):
                path = os.path.join(root, file)
                if remove_bom(path):
                    count += 1
    print(f"✨ Toplam {count} dosya temizlendi.")

if __name__ == "__main__":
    scan_and_fix(ROOT_DIR)