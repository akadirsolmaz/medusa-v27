yes# rename_dbs_fixed.py
import os
import shutil
from datetime import datetime
from pathlib import Path
import json

class DatabaseRenamer:
    def __init__(self, root_path):
        self.root_path = Path(root_path)
        
        # Değiştirilecek database isimleri
        self.replacements = {
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_COLD_DB": "VIOP_COLD_DB",
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_HOT_DB": "VIOP_HOT_DB",
            "VIOP_COLD_DB": "VIOP_COLD_DB",
            "VIOP_COLD_DB": "VIOP_COLD_DB",
            "VIOP_COLD_DB": "VIOP_COLD_DB",
            "VIOP_COLD_DB": "VIOP_COLD_DB",
        }
        
        # Yedek klasörü
        self.backup_dir = self.root_path / f"backup_rename_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # İstatistikler
        self.modified_files = []
        self.modified_file_names = []
        self.stats = {
            "files_processed": 0,
            "files_modified": 0,
            "files_renamed": 0,
            "total_replacements": 0,
            "errors": []
        }
    
    def create_backup(self, file_path):
        """Dosyanın yedeğini al"""
        try:
            if not self.backup_dir.exists():
                self.backup_dir.mkdir(parents=True, exist_ok=True)
            
            rel_path = file_path.relative_to(self.root_path)
            backup_path = self.backup_dir / rel_path
            backup_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file_path, backup_path)
            return True
        except Exception as e:
            self.stats["errors"].append(f"Backup failed for {file_path}: {e}")
            return False
    
    def rename_file_if_needed(self, file_path):
        """Dosya adında database isimleri varsa değiştir"""
        old_filename = file_path.name
        new_filename = old_filename
        
        for old_name, new_name in self.replacements.items():
            old_name_in_filename = old_name.replace(" ", "_")
            new_name_in_filename = new_name.replace(" ", "_")
            
            if old_name_in_filename in old_filename:
                new_filename = new_filename.replace(old_name_in_filename, new_name_in_filename)
        
        if new_filename != old_filename:
            try:
                new_file_path = file_path.parent / new_filename
                
                # Yedek al
                self.create_backup(file_path)
                
                # Yeniden adlandır
                file_path.rename(new_file_path)
                
                self.stats["files_renamed"] += 1
                self.modified_file_names.append({
                    "old": str(file_path.relative_to(self.root_path)),
                    "new": str(new_file_path.relative_to(self.root_path))
                })
                
                print(f"[RENAMED] {old_filename} -> {new_filename}")
                return new_file_path
                
            except Exception as e:
                self.stats["errors"].append(f"File rename failed for {file_path}: {e}")
        
        return file_path
    
    def process_file(self, file_path):
        """Tek bir dosyayı işle"""
        try:
            # İzin verilen dosya uzantıları
            allowed_extensions = {
                '.py', '.txt', '.md', '.json', '.yaml', '.yml', 
                '.sql', '.config', '.ini', '.cfg', '.env',
                '.xml', '.html', '.js', '.ts', '.jsx', '.tsx',
                '.bat', '.sh', '.ps1', '.csv', '.tsv', '.xml'
            }
            
            if '.git' in file_path.parts or 'backup_' in file_path.name:
                return False
            
            if file_path.suffix.lower() not in allowed_extensions:
                return False
            
            # Önce dosya adını kontrol et
            file_path = self.rename_file_if_needed(file_path)
            
            # Dosyayı oku
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
            except (UnicodeDecodeError, PermissionError):
                return False
            
            self.stats["files_processed"] += 1
            
            # İçerikte değişiklik yap
            modified = False
            new_content = content
            
            for old_name, new_name in self.replacements.items():
                if old_name in content:
                    count = content.count(old_name)
                    new_content = new_content.replace(old_name, new_name)
                    if count > 0:
                        modified = True
                        self.stats["total_replacements"] += count
            
            # Değişiklik varsa kaydet
            if modified:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                self.stats["files_modified"] += 1
                relative_path = file_path.relative_to(self.root_path)
                
                # Hangi değişiklikler yapıldı
                changes = []
                for old_name, new_name in self.replacements.items():
                    if old_name in content:
                        changes.append(f"{old_name}->{new_name}")
                
                self.modified_files.append({
                    "file": str(relative_path),
                    "changes": changes,
                    "replacements": sum(1 for old_name in self.replacements if old_name in content)
                })
                
                print(f"[MODIFIED] {relative_path}")
                return True
            
            return False
            
        except Exception as e:
            self.stats["errors"].append(f"Error processing {file_path}: {e}")
            return False
    
    def find_all_files(self):
        """Tüm işlenecek dosyaları bul"""
        patterns = [
            '**/*.py', '**/*.txt', '**/*.md', '**/*.json', '**/*.yaml', '**/*.yml',
            '**/*.sql', '**/*.config', '**/*.ini', '**/*.cfg', '**/*.env',
            '**/*.xml', '**/*.html', '**/*.js', '**/*.ts', '**/*.jsx', '**/*.tsx',
            '**/*.bat', '**/*.sh', '**/*.ps1', '**/*.csv', '**/*.tsv'
        ]
        
        all_files = []
        for pattern in patterns:
            try:
                files = list(self.root_path.rglob(pattern))
                all_files.extend(files)
            except:
                continue
        
        # Filtrele
        filtered = []
        for file_path in all_files:
            if file_path.is_file():
                if '.git' in file_path.parts:
                    continue
                if any('backup_' in str(part) for part in file_path.parts):
                    continue
                filtered.append(file_path)
        
        return filtered
    
    def run_renaming(self):
        """Ana işlemi çalıştır"""
        print(f"\n📁 Scanning: {self.root_path}")
        
        files = self.find_all_files()
        print(f"📄 Found {len(files)} files to process")
        
        # Dosyaları işle
        for i, file_path in enumerate(files, 1):
            if i % 1000 == 0:
                print(f"\r🔄 Processing: {i}/{len(files)}", end="", flush=True)
            self.process_file(file_path)
        
        print(f"\r🔄 Processing: {len(files)}/{len(files)}")
        print("\n✅ Processing completed!")
    
    def show_summary(self):
        """Özet raporu göster"""
        print("\n" + "="*60)
        print("RENAMING SUMMARY")
        print("="*60)
        
        print(f"\n📊 Statistics:")
        print(f"  • Files processed:    {self.stats['files_processed']}")
        print(f"  • Files modified:     {self.stats['files_modified']}")
        print(f"  • Files renamed:      {self.stats['files_renamed']}")
        print(f"  • Total replacements: {self.stats['total_replacements']}")
        print(f"  • Errors:             {len(self.stats['errors'])}")
        
        if self.modified_file_names:
            print(f"\n📁 Renamed files ({len(self.modified_file_names)}):")
            for rename in self.modified_file_names:
                print(f"  • {rename['old']}")
                print(f"    -> {rename['new']}")
        
        if self.modified_files:
            print(f"\n✏️  Modified files ({len(self.modified_files)}):")
            for file_info in self.modified_files[:15]:  # İlk 15'i göster
                print(f"  • {file_info['file']}")
        
        if self.stats['errors']:
            print(f"\n❌ Errors ({len(self.stats['errors'])}):")
            for error in self.stats['errors'][:5]:
                print(f"  • {error}")
    
    def save_reports(self):
        """Raporları kaydet"""
        try:
            # Yedek klasörü yoksa oluştur
            if not self.backup_dir.exists():
                self.backup_dir.mkdir(parents=True, exist_ok=True)
                print(f"📁 Created backup directory: {self.backup_dir}")
            
            # Text raporu
            report = []
            report.append("="*80)
            report.append("DATABASE RENAMING REPORT")
            report.append("="*80)
            report.append(f"Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            report.append(f"Root: {self.root_path}")
            report.append(f"Backup: {self.backup_dir}")
            report.append("")
            
            report.append("Replacements made:")
            for old, new in self.replacements.items():
                report.append(f"  {old} -> {new}")
            report.append("")
            
            report.append(f"Files processed:    {self.stats['files_processed']}")
            report.append(f"Files modified:     {self.stats['files_modified']}")
            report.append(f"Files renamed:      {self.stats['files_renamed']}")
            report.append(f"Total replacements: {self.stats['total_replacements']}")
            report.append("")
            
            if self.modified_file_names:
                report.append("RENAMED FILES:")
                for rename in self.modified_file_names:
                    report.append(f"  {rename['old']} -> {rename['new']}")
                report.append("")
            
            if self.modified_files:
                report.append("MODIFIED FILES:")
                for file_info in self.modified_files:
                    report.append(f"  • {file_info['file']}")
                report.append("")
            
            report_path = self.backup_dir / "rename_report.txt"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write("\n".join(report))
            
            # JSON raporu
            json_data = {
                "timestamp": datetime.now().isoformat(),
                "root": str(self.root_path),
                "backup": str(self.backup_dir),
                "stats": self.stats,
                "renamed_files": self.modified_file_names,
                "modified_files": [
                    {
                        "file": f["file"],
                        "replacements": f["replacements"],
                        "changes": f["changes"][:5]  # İlk 5 değişikliği göster
                    }
                    for f in self.modified_files[:100]  # İlk 100 dosya
                ]
            }
            
            json_path = self.backup_dir / "rename_report.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False)
            
            print(f"\n📄 Reports saved to:")
            print(f"  • {report_path}")
            print(f"  • {json_path}")
            
            return report_path, json_path
            
        except Exception as e:
            print(f"\n❌ Error saving reports: {e}")
            # Konsola basit rapor yaz
            print("\n" + "="*60)
            print("QUICK SUMMARY (Report save failed)")
            print("="*60)
            print(f"Modified files: {self.stats['files_modified']}")
            print(f"Renamed files: {self.stats['files_renamed']}")
            if self.modified_files:
                print("\nSome modified files:")
                for f in self.modified_files[:10]:
                    print(f"  • {f['file']}")
            return None, None

def main():
    # Kök dizin
    root_path = r"C:\Projects\MEDUSA"
    
    # Kontrol et
    if not os.path.exists(root_path):
        print(f"❌ Error: Directory not found: {root_path}")
        print("Please check the path.")
        return
    
    print("🔧 DATABASE RENAMING TOOL")
    print("=" * 40)
    print(f"Working on: {root_path}")
    
    # Yapılacak değişiklikleri göster
    print("\nWill replace:")
    print("  'VIOP_HOT_DB'  -> 'VIOP_HOT_DB'")
    print("  'VIOP_COLD_DB'   -> 'VIOP_COLD_DB'")
    print("\nAnd all variations (with/without spaces, cases)")
    
    # Onay
    print("\n⚠️  WARNING: This will modify files!")
    print("    A backup will be created automatically.")
    answer = input("\nContinue? (yes/no): ").strip().lower()
    
    if answer != 'yes':
        print("❌ Cancelled.")
        return
    
    # Çalıştır
    renamer = DatabaseRenamer(root_path)
    
    print("\n" + "="*40)
    print("STARTING...")
    print("="*40)
    
    renamer.run_renaming()
    
    # Raporları kaydet ve göster
    renamer.save_reports()
    renamer.show_summary()
    
    # SQL Server hatırlatması
    print("\n" + "!"*60)
    print("NEXT STEPS FOR SQL SERVER:")
    print("!"*60)
    print("\n1. In SQL Server Management Studio, run:")
    print("""
   -- Check databases
   SELECT name FROM sys.databases WHERE name LIKE '%VIOP%';
   
   -- Rename VIOP_HOT_DB (with space)
   IF EXISTS(SELECT * FROM sys.databases WHERE name = 'VIOP_HOT_DB')
   BEGIN
       ALTER DATABASE [VIOP_HOT_DB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
       ALTER DATABASE [VIOP_HOT_DB] MODIFY NAME = [VIOP_HOT_DB];
       ALTER DATABASE [VIOP_HOT_DB] SET MULTI_USER;
       PRINT 'VIOP_HOT_DB renamed to VIOP_HOT_DB';
   END
   
   -- Rename VIOP_COLD_DB
   IF EXISTS(SELECT * FROM sys.databases WHERE name = 'VIOP_COLD_DB')
   BEGIN
       ALTER DATABASE [VIOP_COLD_DB] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
       ALTER DATABASE [VIOP_COLD_DB] MODIFY NAME = [VIOP_COLD_DB];
       ALTER DATABASE [VIOP_COLD_DB] SET MULTI_USER;
       PRINT 'VIOP_COLD_DB renamed to VIOP_COLD_DB';
   END
   
   -- Verify
   SELECT name, create_date FROM sys.databases WHERE name LIKE 'VIOP_%' ORDER BY name;
    """)
    print("\n2. Update connection strings in your app")
    print("3. Restart MEDUSA application")
    print("!"*60)

if __name__ == "__main__":
    main()