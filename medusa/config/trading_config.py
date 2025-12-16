"""
Trading Configuration Module
"""

class TradingConfig:
    """Trading configuration"""
    
    def __init__(self):
        self.allowed_roots = {'AKBNK', 'GARAN', 'YKBNK', 'THYAO', 'ASELS', 'TCELL', 'ALARK'}
        self.max_positions = 6
        self.risk_per_trade = 0.02
        self.market_open = "09:30"
        self.market_close = "17:50"
        self.entry_threshold = 2.0
        self.exit_threshold = 0.5
        
        # Sector mapping (Document 5.4.1)
        self.SECTOR_MAP = {
            'GARAN': 'BANK',
            'AKBNK': 'BANK',
            'YKBNK': 'BANK',
            'THYAO': 'HAVAYOLU',
            'ASELS': 'SAVUNMA',
            'TCELL': 'TELEKOM',
            'ALARK': 'TEKNOLOJI'
        }
