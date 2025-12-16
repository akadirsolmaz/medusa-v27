import sys
from pathlib import Path

# Add paths
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

try:
    from medusa.config.settings import settings
    import pyodbc
    
    print("DATABASE CONNECTION TEST")
    print("=" * 50)
    print(f"Database: {settings.HOT_DB_NAME}")
    print(f"Server: {settings.DB_SERVER}")
    
    # Build connection string
    conn_str = (
        f"DRIVER={{{settings.DB_DRIVER}}};"
        f"SERVER={settings.DB_SERVER};"
        f"DATABASE={settings.HOT_DB_NAME};"
        "Trusted_Connection=yes;"
    )
    
    print(f"Connection string: {conn_str}")
    
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        cursor.execute("SELECT DB_NAME()")
        db_name = cursor.fetchone()[0]
        
        print(f"✅ Connected to database: {db_name}")
        conn.close()
        
    except pyodbc.Error as e:
        print(f"❌ Connection failed: {e}")
        
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
