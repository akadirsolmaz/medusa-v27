import sys
from pathlib import Path

# Add paths
project_root = Path(__file__).parent.parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

print("DATABASE CONNECTION TEST")
print("=" * 50)

try:
    from medusa.config.settings import settings
    
    print(f"Database: {settings.HOT_DB_NAME}")
    print(f"Server: {settings.DB_SERVER}")
    print(f"Driver: {settings.DB_DRIVER}")
    print()
    
    # Test connection
    import pyodbc
    
    conn_str = (
        f"DRIVER={{{settings.DB_DRIVER}}};"
        f"SERVER={settings.DB_SERVER};"
        f"DATABASE={settings.HOT_DB_NAME};"
        "Trusted_Connection=yes;"
    )
    
    print("Attempting connection...")
    
    try:
        conn = pyodbc.connect(conn_str)
        cursor = conn.cursor()
        
        # Get database info
        cursor.execute("SELECT DB_NAME() as db_name")
        db_name = cursor.fetchone()[0]
        
        print(f"✅ SUCCESS! Connected to: {db_name}")
        
        # Check tables
        cursor.execute("""
            SELECT TABLE_NAME 
            FROM INFORMATION_SCHEMA.TABLES 
            WHERE TABLE_TYPE = 'BASE TABLE'
            ORDER BY TABLE_NAME
        """)
        
        tables = cursor.fetchall()
        print(f"   Tables found: {len(tables)}")
        
        # Show first 5 tables
        for i, table in enumerate(tables[:5]):
            print(f"   - {table.TABLE_NAME}")
        
        if len(tables) > 5:
            print(f"   ... and {len(tables) - 5} more")
        
        conn.close()
        
    except pyodbc.Error as e:
        print(f"❌ Connection failed: {e}")
        print()
        print("Troubleshooting:")
        print("1. Is SQL Server running?")
        print("2. Does database 'VIOP_HOT_DB' exist?")
        print("3. Check ODBC Driver 17 installation")
        
except ImportError as e:
    print(f"❌ Import error: {e}")
except Exception as e:
    print(f"❌ Unexpected error: {e}")
