-- SIGNALS: IX_SIGNALS_Symbol_Status
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_SIGNALS_Symbol_Status' AND object_id = OBJECT_ID('SIGNALS'))
BEGIN
    CREATE INDEX IX_SIGNALS_Symbol_Status ON SIGNALS (Symbol, Status);
    PRINT 'IX_SIGNALS_Symbol_Status oluşturuldu.';
END
ELSE
BEGIN
    PRINT 'IX_SIGNALS_Symbol_Status zaten mevcut.';
END
GO

-- ACTIVE_POSITIONS: IX_ACTIVE_POSITIONS_Symbol_OpenTime
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_ACTIVE_POSITIONS_Symbol_OpenTime' AND object_id = OBJECT_ID('ACTIVE_POSITIONS'))
BEGIN
    CREATE INDEX IX_ACTIVE_POSITIONS_Symbol_OpenTime ON ACTIVE_POSITIONS (Symbol, OpenTime DESC);
    PRINT 'IX_ACTIVE_POSITIONS_Symbol_OpenTime oluşturuldu.';
END
ELSE
BEGIN
    PRINT 'IX_ACTIVE_POSITIONS_Symbol_OpenTime zaten mevcut.';
END
GO

-- TRADE_LOGS: IX_TRADE_LOGS_ExitTime_Symbol
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_TRADE_LOGS_ExitTime_Symbol' AND object_id = OBJECT_ID('TRADE_LOGS'))
BEGIN
    CREATE INDEX IX_TRADE_LOGS_ExitTime_Symbol ON TRADE_LOGS (ExitTime DESC, Symbol);
    PRINT 'IX_TRADE_LOGS_ExitTime_Symbol oluşturuldu.';
END
ELSE
BEGIN
    PRINT 'IX_TRADE_LOGS_ExitTime_Symbol zaten mevcut.';
END
GO

-- TRADE_LOGS: IX_TRADE_LOGS_ExitReason_ExitTime
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_TRADE_LOGS_ExitReason_ExitTime' AND object_id = OBJECT_ID('TRADE_LOGS'))
BEGIN
    CREATE INDEX IX_TRADE_LOGS_ExitReason_ExitTime ON TRADE_LOGS (ExitReason, ExitTime DESC);
    PRINT 'IX_TRADE_LOGS_ExitReason_ExitTime oluşturuldu.';
END
ELSE
BEGIN
    PRINT 'IX_TRADE_LOGS_ExitReason_ExitTime zaten mevcut.';
END
GO

-- SYSTEM_PARAMS: IX_SYSTEM_PARAMS_UpdatedTime
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_SYSTEM_PARAMS_UpdatedTime' AND object_id = OBJECT_ID('SYSTEM_PARAMS'))
BEGIN
    CREATE INDEX IX_SYSTEM_PARAMS_UpdatedTime ON SYSTEM_PARAMS (UpdatedTime DESC);
    PRINT 'IX_SYSTEM_PARAMS_UpdatedTime oluşturuldu.';
END
ELSE
BEGIN
    PRINT 'IX_SYSTEM_PARAMS_UpdatedTime zaten mevcut.';
END
GO
