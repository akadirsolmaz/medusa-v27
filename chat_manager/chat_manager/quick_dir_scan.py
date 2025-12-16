# C:\Projects\MEDUSA\chat_manager\quick_dir_scan.py
import os
import json
import re

EXCLUDE_PATTERNS = [
    r'venv.*',
    r'__pycache__.*',
    r'\.git.*',
    r'\.vscode.*',
    r'\.idea.*',
    r'.*\.pyc',
    r'.*\.pyo',
    r'.*\.pyd'
]

EXCLUDE_DIRS = {
    'venv',
    '__pycache__',
    '.git',
    '.vscode',
    '.idea',
    'node_modules',
    '.pytest_cache',
    '.coverage'
}

def should_exclude(path):
    """Check if path should be excluded from scanning"""
    for pattern in EXCLUDE_PATTERNS:
        if re.search(pattern, path, re.IGNORECASE):
            return True
    return False

def scan_directory(root_path="C:\\Projects\\MEDUSA"):
    """Scan directory and return results excluding venv and cache"""
    results = {}
    
    for project_dir in os.listdir(root_path):
        project_path = os.path.join(root_path, project_dir)
        
        if not os.path.isdir(project_path) or should_exclude(project_path):
            continue
            
        python_files = []
        cache_dirs = []
        file_count = 0
        dir_count = 0
        
        for root, dirs, files in os.walk(project_path):
            # Exclude directories
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not should_exclude(d)]
            
            # Count directories
            dir_count += len(dirs)
            
            # Process Python files
            for file in files:
                if file.endswith('.py') and not should_exclude(file):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, project_path)
                    python_files.append(rel_path.replace('\\', '\\\\'))
                    file_count += 1
        
        results[project_dir] = {
            "path": project_path,
            "python_files": sorted(python_files),
            "cache_dirs": [],
            "duplicates": [],
            "file_count": file_count,
            "dir_count": dir_count
        }
    
    return results

def save_results(results, output_path="C:\\Projects\\MEDUSA\\scan_results_clean.json"):
    """Save scan results to JSON file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Clean scan saved to: {output_path}")
    return output_path

def main():
    # Clean previous cache
    print("🧹 Cleaning cache directories...")
    for root, dirs, files in os.walk("C:\\Projects\\MEDUSA"):
        if '__pycache__' in dirs:
            cache_path = os.path.join(root, '__pycache__')
            try:
                import shutil
                shutil.rmtree(cache_path)
                print(f"  Removed: {cache_path}")
            except:
                pass
    
    # Scan
    print("🔍 Scanning without venv and cache...")
    results = scan_directory()
    
    # Save
    output_path = save_results(results)
    
    # Summary
    total_files = sum(proj["file_count"] for proj in results.values())
    print(f"\n📊 SUMMARY:")
    print(f"  Projects scanned: {len(results)}")
    print(f"  Total Python files: {total_files}")
    for project, data in results.items():
        print(f"  {project}: {data['file_count']} files")

if __name__ == "__main__":
    main()