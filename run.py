# C:\Projects\MEDUSA\run.py
# =============================================================================
# MEDUSA ALGORITHMIC TRADING SYSTEM v2.7
# Module: run.py (Smart System Launcher / Dispatcher)
# Author: GMN & Medusa AI
# Last Updated: 2025-12-17
# Version: 1.0.0 (Initial FAANG Architecture Release)
# -----------------------------------------------------------------------------
# GÖREVİ: 
# 'apps' klasörü altındaki projeleri tarar. Tek proje varsa direkt başlatır,
# birden fazla varsa menü sunar. Python yollarını (PATH) otomatik ayarlar.
#
# DEPENDENCIES:
# - os, sys, subprocess, time
# =============================================================================

import sys
import os
import subprocess
import time

# Renk kodları
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_available_apps(root_dir):
    """apps klasöründeki geçerli projeleri tarar"""
    apps_dir = os.path.join(root_dir, 'apps')
    if not os.path.exists(apps_dir):
        return []
    
    # Sadece içinde main.py olan klasörleri uygulama say
    valid_apps = []
    if os.path.exists(apps_dir):
        for item in os.listdir(apps_dir):
            item_path = os.path.join(apps_dir, item)
            if os.path.isdir(item_path) and os.path.exists(os.path.join(item_path, 'main.py')):
                valid_apps.append(item)
    return valid_apps

def launch_app(app_name, root_dir):
    """Seçilen uygulamayı başlatır"""
    app_dir = os.path.join(root_dir, 'apps', app_name)
    main_script = os.path.join(app_dir, 'main.py')
    
    # Python Path Ayarları (Kritik)
    env = os.environ.copy()
    existing_path = env.get('PYTHONPATH', '')
    # Root ve App dizinini ekle
    env['PYTHONPATH'] = f"{root_dir};{app_dir};{existing_path}"

    print(f"\n{Colors.GREEN}🚀 LAUNCHING: {app_name.upper()}{Colors.ENDC}")
    print(f"{Colors.BLUE}📂 Context: {app_dir}{Colors.ENDC}")
    print("-" * 60)
    
    try:
        # Alt işlem olarak çalıştır
        subprocess.run([sys.executable, main_script], env=env, check=True)
    except KeyboardInterrupt:
        print(f"\n{Colors.WARNING}🛑 Stopped by user.{Colors.ENDC}")
    except Exception as e:
        print(f"\n{Colors.FAIL}❌ Runtime Error: {e}{Colors.ENDC}")

def main():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    apps = get_available_apps(root_dir)

    if not apps:
        print(f"{Colors.FAIL}❌ Hiçbir uygulama bulunamadı! 'apps' klasörünü kontrol edin.{Colors.ENDC}")
        return

    # Tek uygulama varsa direkt başlat (Otomasyon)
    if len(apps) == 1:
        launch_app(apps[0], root_dir)
        return

    # Çoklu uygulama menüsü
    while True:
        clear_screen()
        print(f"{Colors.HEADER}╔══════════════════════════════════════════════════╗{Colors.ENDC}")
        print(f"{Colors.HEADER}║      MEDUSA SYSTEM LAUNCHER (DISPATCHER) 🦅      ║{Colors.ENDC}")
        print(f"{Colors.HEADER}╚══════════════════════════════════════════════════╝{Colors.ENDC}")
        print("\nMevcut Botlar:\n")
        
        for idx, app in enumerate(apps, 1):
            print(f"  {Colors.BOLD}[{idx}]{Colors.ENDC} {app}")
            
        print(f"\n  {Colors.BOLD}[Q]{Colors.ENDC} Çıkış")
        
        choice = input(f"\n{Colors.BLUE}Seçiminiz :{Colors.ENDC} ").strip().lower()
        
        if choice == 'q':
            print("Çıkış yapılıyor...")
            sys.exit(0)
            
        try:
            selection = int(choice)
            if 1 <= selection <= len(apps):
                launch_app(apps[selection-1], root_dir)
                break
            else:
                print("Geçersiz seçim.")
                time.sleep(1)
        except ValueError:
            print("Sayı giriniz.")
            time.sleep(1)

if __name__ == "__main__":
    main()
