# smart_import_updater_fixed.py
import os
import re
import shutil
from pathlib import Path
import ast
import json
from datetime import datetime

class ImportUpdater:
    def __init__(self, root_path):
        self.root = Path(root_path)
        self.backup_dir = self.root / f"import_update_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Import mapping
        self.import_map = {
            # GMN_V27_System -> yeni yapı
            "GMN_V27_System.database": "src.infrastructure.database.legacy",
            "GMN_V27_System.config": "src.config.legacy",
            "GMN_V27_System.scripts": "src.scripts",
            "GMN_V27_System": "src",
            
            # Özel dosyalar
            "GMN_V27_System.medusa_ayar": "src.config.legacy.medusa_ayar",
            "GMN_V27_System.scripts.db_schema_analyzer": "src.scripts.database.db_schema_analyzer",
            "GMN_V27_System.scripts.db_migration": "src.scripts.database.db_migration",
            
            # GMN_27 (alternatif yazım)
            "GMN_27.medusa_ayar": "src.config.legacy.medusa_ayar",
            "GMN_27.config": "src.config.legacy",
        }
        
        self.stats = {
            "files_processed": 0,
            "files_updated": 0,
            "imports_updated": 0,
            "errors": []
        }
    
    def create_backup(self, file_path):
        """Dosyanın yedeğini al"""
        try:
            # Backup klasörünü oluştur
            if not self.backup_dir.exists():
                self.backup_dir.mkdir(parents=True, exist_ok=True)
                print(f"Created backup directory: {self.backup_dir}")
            
            rel_path = file_path.relative_to(self.root)
            backup_path = self.backup_dir / rel_path
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            
            shutil.copy2(file_path, backup_path)
            return True
        except Exception as e:
            self.stats["errors"].append(f"Backup failed for {file_path}: {e}")
            return False
    
    def parse_imports(self, content):
        """Python dosyasındaki import'ları parse et"""
        try:
            tree = ast.parse(content)
            imports = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append({
                            "type": "import",
                            "module": alias.name,
                            "alias": alias.asname,
                            "lineno": node.lineno
                        })
                elif isinstance(node, ast.ImportFrom):
                    imports.append({
                        "type": "from_import",
                        "module": node.module or "",
                        "names": [{"name": alias.name, "alias": alias.asname} for alias in node.names],
                        "level": node.level,
                        "lineno": node.lineno
                    })
            
            return imports
        except:
            return []
    
    def update_import_in_line(self, line, imports_in_line):
        """Bir satırdaki import'ları güncelle"""
        updated_line = line
        
        for imp in imports_in_line:
            old_module = imp["module"]
            
            # En spesifik eşleşmeyi bul
            best_match = None
            for old_pattern in self.import_map:
                if old_module.startswith(old_pattern):
                    if not best_match or len(old_pattern) > len(best_match):
                        best_match = old_pattern
            
            if best_match:
                new_module = old_module.replace(best_match, self.import_map[best_match])
                
                if imp["type"] == "import":
                    # import GMN_V27_System.database as db
                    pattern = rf'import\s+{re.escape(old_module)}'
                    replacement = f'import {new_module}'
                    updated_line = re.sub(pattern, replacement, updated_line)
                    
                elif imp["type"] == "from_import":
                    # from GMN_V27_System.database import db_manager
                    if imp["level"] > 0:
                        # Relative import
                        dots = "." * imp["level"]
                        pattern = rf'from\s+{dots}{re.escape(old_module)}'
                        replacement = f'from {dots}{new_module}'
                    else:
                        pattern = rf'from\s+{re.escape(old_module)}'
                        replacement = f'from {new_module}'
                    updated_line = re.sub(pattern, replacement, updated_line)
                
                self.stats["imports_updated"] += 1
        
        return updated_line
    
    def update_file(self, file_path):
        """Bir dosyadaki import'ları güncelle"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.stats["files_processed"] += 1
            
            # Import'ları parse et
            imports = self.parse_imports(content)
            
            if not imports:
                return False
            
            # Hangi satırlarda güncelleme gerekli?
            lines = content.split('\n')
            updated_lines = []
            modified = False
            
            for i, line in enumerate(lines, 1):
                # Bu satırdaki import'ları bul
                imports_in_line = [imp for imp in imports if imp["lineno"] == i]
                
                if imports_in_line:
                    updated_line = self.update_import_in_line(line, imports_in_line)
                    if updated_line != line:
                        modified = True
                        print(f"  Line {i}: {line.strip()} -> {updated_line.strip()}")
                    updated_lines.append(updated_line)
                else:
                    updated_lines.append(line)
            
            if modified:
                # Backup al
                if self.create_backup(file_path):
                    # Dosyayı güncelle
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write('\n'.join(updated_lines))
                    
                    self.stats["files_updated"] += 1
                    return True
            
            return False
            
        except Exception as e:
            self.stats["errors"].append(f"Error updating {file_path}: {e}")
            return False
    
    def find_python_files(self):
        """Tüm Python dosyalarını bul"""
        python_files = []
        
        for py_file in self.root.rglob("*.py"):
            # Özel dizinleri atla
            if any(x in str(py_file) for x in ['.git', 'venv', '__pycache__', 'backup_']):
                continue
            
            # Yedek dosyalarını atla
            if py_file.name.endswith('.backup'):
                continue
            
            python_files.append(py_file)
        
        return python_files
    
    def run(self, dry_run=False):
        """Ana güncelleme işlemini çalıştır"""
        print("🔍 Scanning for Python files...")
        
        python_files = self.find_python_files()
        print(f"Found {len(python_files)} Python files")
        
        # Önce hangi dosyalarda eski import'lar var kontrol et
        print("\n🔎 Checking for old imports...")
        
        files_to_update = []
        for file_path in python_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Eski import'lar var mı?
                has_old_imports = any(old in content for old in self.import_map)
                if has_old_imports:
                    files_to_update.append(file_path)
                    
            except:
                continue
        
        print(f"Found {len(files_to_update)} files with old imports")
        
        if not files_to_update:
            print("✅ No files need updating!")
            return
        
        # Önizleme
        print("\n📋 Files to update:")
        for file_path in files_to_update:
            rel_path = file_path.relative_to(self.root)
            print(f"  {rel_path}")
        
        if dry_run:
            print("\n⚠️  DRY RUN - No files will be modified")
            return
        
        # Onay
        print(f"\n⚠️  Will update {len(files_to_update)} files")
        answer = input("Continue? (yes/no): ").strip().lower()
        
        if answer != 'yes':
            print("Operation cancelled.")
            return
        
        # Güncelle
        print("\n🔄 Updating imports...")
        
        for i, file_path in enumerate(files_to_update, 1):
            rel_path = file_path.relative_to(self.root)
            print(f"\n[{i}/{len(files_to_update)}] {rel_path}")
            
            success = self.update_file(file_path)
            if success:
                print(f"  ✅ Updated")
            else:
                print(f"  ⚠️  No changes needed")
        
        print("\n✅ Update complete!")
        
        # Rapor
        self.generate_report()
    
    def generate_report(self):
        """Rapor oluştur"""
        print("\n" + "="*60)
        print("IMPORT UPDATE REPORT")
        print("="*60)
        
        print(f"\n📊 Statistics:")
        print(f"  Files processed: {self.stats['files_processed']}")
        print(f"  Files updated: {self.stats['files_updated']}")
        print(f"  Imports updated: {self.stats['imports_updated']}")
        
        if self.stats['errors']:
            print(f"\n❌ Errors ({len(self.stats['errors'])}):")
            for error in self.stats['errors'][:5]:
                print(f"  {error}")
        
        # Backup klasörünü kontrol et
        if self.backup_dir.exists():
            backup_files = list(self.backup_dir.rglob("*"))
            print(f"\n💾 Backup location: {self.backup_dir}")
            print(f"  Backup files: {len(backup_files)}")
            
            # Raporu kaydet
            try:
                report_data = {
                    "timestamp": datetime.now().isoformat(),
                    "stats": self.stats,
                    "backup_dir": str(self.backup_dir),
                    "import_map": self.import_map
                }
                
                report_path = self.backup_dir / "import_update_report.json"
                with open(report_path, 'w', encoding='utf-8') as f:
                    json.dump(report_data, f, indent=2)
                
                print(f"\n📄 Full report: {report_path}")
            except Exception as e:
                print(f"\n⚠️  Could not save report: {e}")
        else:
            print("\n⚠️  Backup directory was not created")

def main():
    root = r"C:\Projects\MEDUSA"
    
    if not os.path.exists(root):
        print(f"Directory not found: {root}")
        return
    
    print("MEDUSA SMART IMPORT UPDATER (FIXED)")
    print("="*60)
    
    # Mod seç
    print("\nSelect mode:")
    print("1. Dry run (check only)")
    print("2. Update imports")
    
    mode = input("\nEnter choice (1 or 2): ").strip()
    dry_run = (mode == "1")
    
    updater = ImportUpdater(root)
    updater.run(dry_run=dry_run)
    
    if not dry_run and updater.stats["files_updated"] > 0:
        # Doğrulama script'i oluştur
        verify_script = '''
# Quick verification
import sys
import os

def test_imports():
    tests = [
        ("src.config.legacy.medusa_ayar", "Legacy config"),
        ("src.infrastructure.database.legacy", "Legacy database"),
        ("src.scripts.database.db_schema_analyzer", "DB analyzer"),
    ]
    
    print("Testing imports...")
    all_ok = True
    
    for module, desc in tests:
        try:
            __import__(module)
            print(f"✅ {desc}: OK")
        except ImportError as e:
            print(f"❌ {desc}: FAILED - {e}")
            all_ok = False
    
    return all_ok

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
'''
        
        verify_path = Path(root) / "test_imports.py"
        with open(verify_path, 'w', encoding='utf-8') as f:
            f.write(verify_script)
        
        print(f"\n🔧 Test script created: {verify_path}")
        print("Run: python test_imports.py")

if __name__ == "__main__":
    main()