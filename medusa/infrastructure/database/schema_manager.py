# =============================================================================
# MEDUSA V2.7 - SCHEMA MANAGER
# -----------------------------------------------------------------------------
# Dosya: src/infrastructure/database/schema_manager.py
# AmaÃ§: Operasyonel tablolarÄ± (SIGNALS, ACTIVE_POSITIONS vb.) oluÅŸturur.
# Ã‡alÄ±ÅŸtÄ±rma: python src/infrastructure/database/schema_manager.py
# =============================================================================

import pyodbc
import sys
import os

# -----------------------------------------------------------------------------
# PATH AYARLARI
# -----------------------------------------------------------------------------
# Bu dosya doÄŸrudan Ã§alÄ±ÅŸtÄ±rÄ±ldÄ±ÄŸÄ±nda projenin kÃ¶k dizinini bulabilmesi iÃ§in:
current_dir = os.path.dirname(os.path.abspath(__file__))
# src/infrastructure/database -> src/infrastructure -> src -> ROOT
project_root = os.path.abspath(os.path.join(current_dir, '../../..'))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

# AyarlarÄ± yÃ¼kle
try:
    from medusa.config.settings import settings
except ImportError as e:
    print(f"âŒ Kritik Hata: Ayarlar yÃ¼klenemedi! {e}")
    sys.exit(1)

# -----------------------------------------------------------------------------
# VERÄ°TABANI YÃ–NETÄ°CÄ°SÄ°
# -----------------------------------------------------------------------------

def get_connection():
    """Ayarlardan baÄŸlantÄ± dizesini alÄ±p SQL Server'a baÄŸlanÄ±r."""
    try:
        conn_str = settings.db_connection_string
        print(f"ğŸ”Œ BaÄŸlanÄ±lÄ±yor... (DB: {settings.hot_db_name})")
        return pyodbc.connect(conn_str, timeout=10)
    except Exception as e:
        print(f"âŒ BaÄŸlantÄ± HatasÄ±: {e}")
        return None

def create_operational_tables():
    """Eksik olan operasyonel tablolarÄ± oluÅŸturur."""
    conn = get_connection()
    if not conn:
        return

    cursor = conn.cursor()
    print("-" * 60)
    print("ğŸ› ï¸  MEDUSA V2.7 ÅEMA YÃ–NETÄ°CÄ°SÄ° BAÅLATILDI")
    print("-" * 60)

    try:
        # 1. SIGNALS TABLOSU
        # Sinyal motorunun Ã¼rettiÄŸi alÄ±m/satÄ±m sinyalleri
        print(">> Kontrol ediliyor: SIGNALS...")
        sql_signals = """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='SIGNALS' AND xtype='U')
        BEGIN
            CREATE TABLE SIGNALS (
                SignalID uniqueidentifier PRIMARY KEY DEFAULT NEWID(),
                GeneratedTime datetime2(3) NOT NULL,
                Symbol varchar(20) NOT NULL,
                Type varchar(10) NOT NULL, -- LONG, SHORT, EXIT
                Score float NOT NULL,      -- Z-Score
                Status tinyint NOT NULL DEFAULT 0, -- 0:New, 1:Processed, 2:Cancelled
                Metadata nvarchar(MAX) NULL,
                INDEX IX_SIGNALS_Time (GeneratedTime DESC)
            );
            PRINT '   âœ… SIGNALS tablosu oluÅŸturuldu.';
        END
        ELSE
            PRINT '   â„¹ï¸ SIGNALS tablosu zaten var.';
        """
        cursor.execute(sql_signals)

        # 2. ACTIVE_POSITIONS TABLOSU
        # Åu an aÃ§Ä±k olan canlÄ± pozisyonlar
        print(">> Kontrol ediliyor: ACTIVE_POSITIONS...")
        sql_positions = """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='ACTIVE_POSITIONS' AND xtype='U')
        BEGIN
            CREATE TABLE ACTIVE_POSITIONS (
                TicketID bigint PRIMARY KEY, -- MT5 Ticket ID
                Symbol varchar(20) NOT NULL,
                Volume float NOT NULL,
                EntryPrice float NOT NULL,
                SlPrice float NULL,
                TpPrice float NULL,
                OpenTime datetime NOT NULL,
                CurrentZScore float NULL,
                RiskAmount decimal(18,2) NULL
            );
            PRINT '   âœ… ACTIVE_POSITIONS tablosu oluÅŸturuldu.';
        END
        ELSE
            PRINT '   â„¹ï¸ ACTIVE_POSITIONS tablosu zaten var.';
        """
        cursor.execute(sql_positions)

        # 3. TRADE_LOGS TABLOSU
        # KapanmÄ±ÅŸ iÅŸlemlerin geÃ§miÅŸi
        print(">> Kontrol ediliyor: TRADE_LOGS...")
        sql_logs = """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='TRADE_LOGS' AND xtype='U')
        BEGIN
            CREATE TABLE TRADE_LOGS (
                LogID bigint IDENTITY(1,1) PRIMARY KEY,
                TicketID bigint NOT NULL,
                Symbol varchar(20) NOT NULL,
                EntryTime datetime NOT NULL,
                ExitTime datetime NOT NULL,
                EntryPrice float NOT NULL,
                ExitPrice float NULL,
                PnL float NULL,
                ExitReason varchar(50) NOT NULL, -- SIGNAL, STOP_LOSS, TAKE_PROFIT, FORCE_CLOSE
                Duration int NULL -- Saniye cinsinden
            );
            PRINT '   âœ… TRADE_LOGS tablosu oluÅŸturuldu.';
        END
        ELSE
            PRINT '   â„¹ï¸ TRADE_LOGS tablosu zaten var.';
        """
        cursor.execute(sql_logs)

        # 4. SYSTEM_PARAMS TABLOSU
        # Dinamik konfigÃ¼rasyon
        print(">> Kontrol ediliyor: SYSTEM_PARAMS...")
        sql_params = """
        IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='SYSTEM_PARAMS' AND xtype='U')
        BEGIN
            CREATE TABLE SYSTEM_PARAMS (
                ParamKey varchar(100) PRIMARY KEY,
                ParamValue nvarchar(MAX) NOT NULL,
                Description nvarchar(500) NULL,
                UpdatedTime datetime2(3) DEFAULT SYSDATETIME()
            );
            PRINT '   âœ… SYSTEM_PARAMS tablosu oluÅŸturuldu.';
            
            -- VarsayÄ±lan deÄŸerleri ekle
            INSERT INTO SYSTEM_PARAMS (ParamKey, ParamValue, Description)
            VALUES 
                ('MAX_POSITIONS', '6', 'Maksimum aÃ§Ä±k pozisyon sayÄ±sÄ±'),
                ('TRADING_ENABLED', '1', '1: AlÄ±m-satÄ±m aÃ§Ä±k, 0: KapalÄ± (Kill Switch)');
            PRINT '   âœ… VarsayÄ±lan parametreler eklendi.';
        END
        ELSE
            PRINT '   â„¹ï¸ SYSTEM_PARAMS tablosu zaten var.';
        """
        cursor.execute(sql_params)

        conn.commit()
        print("-" * 60)
        print("âœ¨ ÅEMA KURULUMU BAÅARIYLA TAMAMLANDI.")
        print("-" * 60)

    except Exception as e:
        conn.rollback()
        print(f"\nâŒ SQL Ã‡alÄ±ÅŸtÄ±rma HatasÄ±: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    create_operational_tables()