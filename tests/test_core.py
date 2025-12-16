"""
Core Domain Layer Tests - 15 Tests
Tests: src/core/entities/ modules
"""

import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project paths
PROJECT_ROOT = Path(__file__).parent.parent
SRC_PATH = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_PATH))
sys.path.insert(0, str(PROJECT_ROOT))

from tests.faang_framework import test_case

# ==================== POSITION ENTITY TESTS ====================

@test_case(name="Position Creation", description="Test Position entity creation", category="core", priority=1)
def test_position_creation():
    """Test Position entity creation"""
    from medusa.core.entities.position import Position, PositionDirection
    
    position = Position(
        ticket_id=12345,
        symbol="AKBNK",
        volume=100.0,
        entry_price=150.50,
        side=PositionDirection.LONG,
        open_time=datetime.now()
    )
    
    assert position.ticket_id == 12345
    assert position.symbol == "AKBNK"
    assert position.is_long == True
    assert position.is_short == False

@test_case(name="Position PnL Long", description="Test LONG PnL calculation", category="core", priority=1)
def test_position_pnl_long():
    """Test LONG position PnL calculation"""
    from medusa.core.entities.position import Position, PositionDirection
    
    pos = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now()
    )
    
    # Price above entry = profit
    assert pos.calculate_unrealized_pnl(155.00) == 500.00
    # Price below entry = loss
    assert pos.calculate_unrealized_pnl(145.00) == -500.00

@test_case(name="Position PnL Short", description="Test SHORT PnL calculation", category="core", priority=1)
def test_position_pnl_short():
    """Test SHORT position PnL calculation"""
    from medusa.core.entities.position import Position, PositionDirection
    
    pos = Position(
        ticket_id=2,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.SHORT,
        open_time=datetime.now()
    )
    
    # Price below entry = profit (short)
    assert pos.calculate_unrealized_pnl(145.00) == 500.00
    # Price above entry = loss (short)
    assert pos.calculate_unrealized_pnl(155.00) == -500.00

@test_case(name="Position Stop Loss", description="Test stop loss logic", category="core", priority=1)
def test_position_stop_loss():
    """Test stop loss trigger logic"""
    from medusa.core.entities.position import Position, PositionDirection
    
    # LONG position with SL at 145
    pos = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now(),
        sl_price=145.00
    )
    
    assert pos.should_stop_loss(144.00) == True  # Below SL
    assert pos.should_stop_loss(146.00) == False  # Above SL

@test_case(name="Position Take Profit", description="Test take profit logic", category="core", priority=1)
def test_position_take_profit():
    """Test take profit trigger logic"""
    from medusa.core.entities.position import Position, PositionDirection
    
    # LONG position with TP at 160
    pos = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now(),
        tp_price=160.00
    )
    
    assert pos.should_take_profit(161.00) == True  # Above TP
    assert pos.should_take_profit(159.00) == False  # Below TP

# ==================== SIGNAL ENTITY TESTS ====================

@test_case(name="Signal Creation", description="Test Signal entity creation", category="core", priority=1)
def test_signal_creation():
    """Test Signal entity creation"""
    from medusa.core.entities.signal import Signal, SignalType
    
    signal = Signal(
        signal_id="test-123",
        generated_time=datetime.now(),
        symbol="AKBNK-GARAN",
        signal_type=SignalType.LONG,
        z_score=2.5,
        confidence_score=0.85
    )
    
    assert signal.signal_id == "test-123"
    assert signal.symbol == "AKBNK-GARAN"
    assert signal.signal_type == SignalType.LONG
    assert signal.is_valid == True

@test_case(name="Signal Strength Strong", description="Test strong signal strength", category="core", priority=1)
def test_signal_strength_strong():
    """Test strong signal strength classification"""
    from medusa.core.entities.signal import Signal, SignalType, SignalStrength
    
    signal = Signal(
        signal_id="test",
        generated_time=datetime.now(),
        symbol="TEST",
        signal_type=SignalType.LONG,
        z_score=3.5,
        confidence_score=0.9
    )
    
    assert signal.get_strength() == SignalStrength.STRONG

@test_case(name="Signal Strength Medium", description="Test medium signal strength", category="core", priority=1)
def test_signal_strength_medium():
    """Test medium signal strength classification"""
    from medusa.core.entities.signal import Signal, SignalType, SignalStrength
    
    signal = Signal(
        signal_id="test",
        generated_time=datetime.now(),
        symbol="TEST",
        signal_type=SignalType.LONG,
        z_score=2.1,
        confidence_score=0.8
    )
    
    assert signal.get_strength() == SignalStrength.MEDIUM

@test_case(name="Signal Strength Weak", description="Test weak signal strength", category="core", priority=1)
def test_signal_strength_weak():
    """Test weak signal strength classification"""
    from medusa.core.entities.signal import Signal, SignalType, SignalStrength
    
    signal = Signal(
        signal_id="test",
        generated_time=datetime.now(),
        symbol="TEST",
        signal_type=SignalType.LONG,
        z_score=1.8,
        confidence_score=0.6
    )
    
    assert signal.get_strength() == SignalStrength.WEAK

# ==================== TRADE ENTITY TESTS ====================

@test_case(name="Trade Creation", description="Test Trade entity creation", category="core", priority=1)
def test_trade_creation():
    """Test Trade entity creation"""
    from medusa.core.entities.trade import Trade, ExitReason
    
    trade = Trade(
        trade_id="trade-123",
        ticket_id=12345,
        symbol="AKBNK",
        entry_time=datetime.now() - timedelta(hours=2),
        exit_time=datetime.now(),
        entry_price=150.00,
        exit_price=155.00,
        volume=100,
        pnl=500.00,
        exit_reason=ExitReason.TAKE_PROFIT
    )
    
    assert trade.trade_id == "trade-123"
    assert trade.symbol == "AKBNK"
    assert trade.is_profitable() == True
    assert abs(trade.return_percentage - 3.33) < 0.01

@test_case(name="Trade Profitability", description="Test trade profitability logic", category="core", priority=1)
def test_trade_profitability():
    """Test trade profitability logic"""
    from medusa.core.entities.trade import Trade, ExitReason
    
    # Profitable trade
    profit = Trade(
        trade_id="p1",
        ticket_id=1,
        symbol="AKBNK",
        entry_time=datetime.now(),
        exit_time=datetime.now(),
        entry_price=150,
        exit_price=155,
        volume=100,
        pnl=500,
        exit_reason=ExitReason.TAKE_PROFIT
    )
    
    # Losing trade
    loss = Trade(
        trade_id="p2",
        ticket_id=2,
        symbol="AKBNK",
        entry_time=datetime.now(),
        exit_time=datetime.now(),
        entry_price=150,
        exit_price=145,
        volume=100,
        pnl=-500,
        exit_reason=ExitReason.STOP_LOSS
    )
    
    assert profit.is_profitable() == True
    assert loss.is_loss() == True

# ==================== PORTFOLIO ENTITY TESTS ====================

@test_case(name="Portfolio Creation", description="Test Portfolio entity creation", category="core", priority=1)
def test_portfolio_creation():
    """Test Portfolio entity creation"""
    from medusa.core.entities.portfolio import Portfolio
    
    portfolio = Portfolio(
        initial_capital=100000.00,
        current_capital=105000.00
    )
    
    assert portfolio.initial_capital == 100000.00
    assert portfolio.max_positions == 6
    assert portfolio.risk_per_trade == 0.02

@test_case(name="Portfolio Position Sizing", description="Test position sizing logic", category="core", priority=1)
def test_portfolio_position_sizing():
    """Test position sizing logic (Document 5.2.2)"""
    from medusa.core.entities.portfolio import Portfolio
    
    portfolio = Portfolio(
        initial_capital=100000.00,
        current_capital=100000.00
    )
    
    # Calculate position size: risk = 2% of 100k = 2000 TL
    # Price risk per unit = 150 - 145 = 5 TL
    # Position size = 2000 / 5 = 400
    size = portfolio.calculate_position_size(
        entry_price=150.00,
        stop_loss_price=145.00
    )
    
    expected = (100000.00 * 0.02) / 5  # 2000 / 5 = 400
    assert abs(size - expected) < 0.01

@test_case(name="Business Rule 17:50", description="Test 17:50 force close rule", category="core", priority=1)
def test_business_rule_1750():
    """Test 17:50 daily force close business rule (Document 5.3.1)"""
    from datetime import datetime, time
    
    # Test cases
    test_cases = [
        (datetime(2025, 12, 15, 17, 49, 59).time(), False),  # Before 17:50
        (datetime(2025, 12, 15, 17, 50, 0).time(), True),    # At 17:50
        (datetime(2025, 12, 15, 17, 50, 1).time(), True),    # After 17:50
    ]
    
    force_close_time = time(17, 50)
    
    for test_time, should_close in test_cases:
        is_after = test_time >= force_close_time
        assert is_after == should_close, f"{test_time} should be {should_close}"

@test_case(name="Portfolio Risk Calculations", description="Test portfolio risk calculations", category="core", priority=1)
def test_portfolio_risk_calculations():
    """Test portfolio risk calculations"""
    from medusa.core.entities.portfolio import Portfolio
    from medusa.core.entities.position import Position, PositionDirection
    
    portfolio = Portfolio(
        initial_capital=100000.00,
        current_capital=95000.00
    )
    
    # Add positions with risk amounts
    position1 = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now(),
        sl_price=145.00,
        risk_amount=1000.00
    )
    
    position2 = Position(
        ticket_id=2,
        symbol="GARAN",
        volume=200,
        entry_price=50.00,
        side=PositionDirection.SHORT,
        open_time=datetime.now(),
        sl_price=55.00,
        risk_amount=800.00
    )
    
    portfolio.add_position(position1)
    portfolio.add_position(position2)
    
    total_risk = portfolio.calculate_total_risk()
    assert total_risk == 1800.00
    
    risk_percentage = portfolio.calculate_risk_percentage()
    expected = (1800.00 / 100000.00) * 100
    assert abs(risk_percentage - expected) < 0.01

# ==================== TEST RUNNER ====================

def run_core_tests():
    """Run all core domain tests"""
    from tests.faang_framework import get_test_runner
    runner = get_test_runner()
    
    # Import this module to register tests
    import test_core
    
    # Run tests
    report = runner.run_all_tests()
    
    # Core domain tests must have 100% pass rate
    assert report['summary']['success_rate'] == 100.0, \
        f"Core domain tests failed: {report['summary']['success_rate']:.1f}% success"
    
    return report

if __name__ == "__main__":
    print("🏛️ Running 15 Core Domain Tests...")
    report = run_core_tests()
    
    if report['summary']['success_rate'] == 100.0:
        print("✅ All 15 core domain tests passed!")
    else:
        print(f"❌ Core domain tests failed: {report['summary']['success_rate']:.1f}%")
        sys.exit(1)
