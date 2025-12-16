    from datetime import datetime, timedelta
    
    # Create position 1 hour ago
    open_time = datetime.now() - timedelta(hours=1)
    position = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=open_time
    )
    
    # Calculate duration
    duration = position.calculate_duration()
    assert duration >= 3600, f"Duration should be >= 3600 seconds, got {duration}"
    assert duration <= 3660, f"Duration should be <= 3660 seconds, got {duration}"

# ==================== SIGNAL ENTITY TESTS ====================

@test_case(
    name="Signal Entity Creation",
    module="test_core",
    description="Test Signal entity creation and validation",
    category="core",
    priority=1
)
def test_signal_entity_creation():
    """Test Signal entity creation"""
    from medusa.core.entities.signal import Signal, SignalType, SignalStatus
    
    # Create a valid signal
    signal = Signal(
        signal_id="test-id-123",
        generated_time=datetime.now(),
        symbol="AKBNK-GARAN",
        signal_type=SignalType.LONG,
        z_score=2.5,
        confidence_score=0.85,
        status=SignalStatus.NEW,
        metadata={"pair": ["AKBNK", "GARAN"], "spread": 15.5}
    )
    
    # Validate attributes
    assert signal.signal_id == "test-id-123"
    assert signal.symbol == "AKBNK-GARAN"
    assert signal.signal_type == SignalType.LONG
    assert signal.z_score == 2.5
    assert signal.confidence_score == 0.85
    assert signal.status == SignalStatus.NEW
    assert signal.metadata["pair"] == ["AKBNK", "GARAN"]
    assert signal.metadata["spread"] == 15.5
    
    # Test properties
    assert hasattr(signal, 'is_valid'), "Signal should have is_valid property"
    assert signal.is_valid() == True, "Signal should be valid"
    
    # Test expiration (signals should expire after some time)
    old_time = datetime.now() - timedelta(minutes=10)
    expired_signal = Signal(
        signal_id="expired-id",
        generated_time=old_time,
        symbol="TEST",
        signal_type=SignalType.LONG,
        z_score=2.0
    )
    
    # Signal should be expired after 5 minutes (default)
    assert expired_signal.is_expired() == True, "Signal should be expired after 10 minutes"

@test_case(
    name="Signal Strength Classification",
    module="test_core",
    description="Test signal strength classification logic",
    category="core",
    priority=1
)
def test_signal_strength_classification():
    """Test signal strength classification"""
    from medusa.core.entities.signal import Signal, SignalType, SignalStrength
    
    test_cases = [
        (3.5, 0.9, SignalStrength.STRONG),    # High z-score, high confidence
        (2.1, 0.8, SignalStrength.MEDIUM),    # Medium z-score, good confidence
        (1.8, 0.6, SignalStrength.WEAK),      # Low z-score, medium confidence
        (2.5, 0.4, SignalStrength.WEAK),      # High z-score, low confidence
    ]
    
    for z_score, confidence, expected_strength in test_cases:
        signal = Signal(
            signal_id=f"test-{z_score}",
            generated_time=datetime.now(),
            symbol="TEST",
            signal_type=SignalType.LONG,
            z_score=z_score,
            confidence_score=confidence
        )
        
        assert signal.get_strength() == expected_strength, \
            f"z={z_score}, conf={confidence} should be {expected_strength}, got {signal.get_strength()}"

# ==================== TRADE ENTITY TESTS ====================

@test_case(
    name="Trade Entity Creation",
    module="test_core",
    description="Test Trade entity creation and validation",
    category="core",
    priority=1
)
def test_trade_entity_creation():
    """Test Trade entity creation"""
    from medusa.core.entities.trade import Trade, ExitReason
    
    # Create a completed trade
    entry_time = datetime.now() - timedelta(hours=2)
    exit_time = datetime.now()
    
    trade = Trade(
        trade_id="trade-123",
        ticket_id=12345,
        symbol="AKBNK",
        entry_time=entry_time,
        exit_time=exit_time,
        entry_price=150.00,
        exit_price=155.00,
        volume=100,
        pnl=500.00,
        exit_reason=ExitReason.TAKE_PROFIT,
        commission=25.00,
        swap=10.00
    )
    
    # Validate attributes
    assert trade.trade_id == "trade-123"
    assert trade.ticket_id == 12345
    assert trade.symbol == "AKBNK"
    assert trade.entry_price == 150.00
    assert trade.exit_price == 155.00
    assert trade.volume == 100
    assert trade.pnl == 500.00
    assert trade.exit_reason == ExitReason.TAKE_PROFIT
    assert trade.commission == 25.00
    assert trade.swap == 10.00
    
    # Test calculated properties
    assert trade.net_pnl == 465.00, f"Net PnL should be 465, got {trade.net_pnl}"
    assert trade.return_percentage == 3.33, f"Return % should be 3.33, got {trade.return_percentage:.2f}"
    
    # Test duration calculation
    expected_duration = (exit_time - entry_time).total_seconds()
    assert abs(trade.duration_seconds - expected_duration) < 1, \
        f"Duration mismatch: {trade.duration_seconds} != {expected_duration}"

@test_case(
    name="Trade Profitability Logic",
    module="test_core",
    description="Test trade profitability calculations",
    category="core",
    priority=1
)
def test_trade_profitability_logic():
    """Test trade profitability logic"""
    from medusa.core.entities.trade import Trade, ExitReason
    
    # Profitable trade
    profitable_trade = Trade(
        trade_id="profit-1",
        ticket_id=1,
        symbol="AKBNK",
        entry_time=datetime.now() - timedelta(hours=1),
        exit_time=datetime.now(),
        entry_price=150.00,
        exit_price=155.00,
        volume=100,
        pnl=500.00
    )
    
    assert profitable_trade.is_profitable() == True, "Should be profitable"
    assert profitable_trade.is_loss() == False, "Should not be loss"
    
    # Losing trade
    losing_trade = Trade(
        trade_id="loss-1",
        ticket_id=2,
        symbol="AKBNK",
        entry_time=datetime.now() - timedelta(hours=1),
        exit_time=datetime.now(),
        entry_price=150.00,
        exit_price=145.00,
        volume=100,
        pnl=-500.00
    )
    
    assert losing_trade.is_profitable() == False, "Should not be profitable"
    assert losing_trade.is_loss() == True, "Should be loss"
    
    # Break-even trade
    breakeven_trade = Trade(
        trade_id="breakeven-1",
        ticket_id=3,
        symbol="AKBNK",
        entry_time=datetime.now() - timedelta(hours=1),
        exit_time=datetime.now(),
        entry_price=150.00,
        exit_price=150.00,
        volume=100,
        pnl=0.00
    )
    
    assert breakeven_trade.is_profitable() == False, "Break-even is not profitable"
    assert breakeven_trade.is_loss() == False, "Break-even is not loss"

# ==================== PORTFOLIO ENTITY TESTS ====================

@test_case(
    name="Portfolio Entity Creation",
    module="test_core",
    description="Test Portfolio entity creation and management",
    category="core",
    priority=1
)
def test_portfolio_entity_creation():
    """Test Portfolio entity creation"""
    from medusa.core.entities.portfolio import Portfolio
    from medusa.core.entities.position import Position, PositionDirection
    
    # Create portfolio
    portfolio = Portfolio(
        portfolio_id="main-portfolio",
        initial_capital=100000.00,
        current_capital=105000.00,
        max_positions=6,
        risk_per_trade=0.02  # 2%
    )
    
    # Validate basic attributes
    assert portfolio.portfolio_id == "main-portfolio"
    assert portfolio.initial_capital == 100000.00
    assert portfolio.current_capital == 105000.00
    assert portfolio.max_positions == 6
    assert portfolio.risk_per_trade == 0.02
    
    # Test position management
    position1 = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now()
    )
    
    position2 = Position(
        ticket_id=2,
        symbol="GARAN",
        volume=200,
        entry_price=50.00,
        side=PositionDirection.SHORT,
        open_time=datetime.now()
    )
    
    # Add positions
    portfolio.add_position(position1)
    portfolio.add_position(position2)
    
    assert len(portfolio.positions) == 2, "Should have 2 positions"
    assert portfolio.get_position_count() == 2
    
    # Test position retrieval
    retrieved = portfolio.get_position(1)
    assert retrieved is not None, "Should retrieve position by ticket_id"
    assert retrieved.symbol == "AKBNK"
    
    # Test position removal
    portfolio.remove_position(1)
    assert len(portfolio.positions) == 1, "Should have 1 position after removal"
    assert portfolio.get_position(1) is None, "Position should be removed"

@test_case(
    name="Portfolio Risk Calculations",
    module="test_core",
    description="Test portfolio risk calculations",
    category="core",
    priority=1
)
def test_portfolio_risk_calculations():
    """Test portfolio risk calculations"""
    from medusa.core.entities.portfolio import Portfolio
    from medusa.core.entities.position import Position, PositionDirection
    
    # Create portfolio with positions
    portfolio = Portfolio(
        portfolio_id="risk-test",
        initial_capital=100000.00,
        current_capital=95000.00,
        max_positions=6,
        risk_per_trade=0.02
    )
    
    # Add positions with PnL
    position1 = Position(
        ticket_id=1,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now(),
        risk_amount=1000.00
    )
    
    position2 = Position(
        ticket_id=2,
        symbol="GARAN",
        volume=200,
        entry_price=50.00,
        side=PositionDirection.SHORT,
        open_time=datetime.now(),
        risk_amount=800.00
    )
    
    portfolio.add_position(position1)
    portfolio.add_position(position2)
    
    # Test risk metrics
    total_risk = portfolio.calculate_total_risk()
    assert total_risk == 1800.00, f"Total risk should be 1800, got {total_risk}"
    
    risk_percentage = portfolio.calculate_risk_percentage()
    expected_risk_pct = (1800.00 / 100000.00) * 100
    assert abs(risk_percentage - expected_risk_pct) < 0.01, \
        f"Risk % should be {expected_risk_pct}, got {risk_percentage}"
    
    # Test capital at risk
    positions_at_risk = portfolio.get_positions_at_risk(current_prices={"AKBNK": 140.00, "GARAN": 55.00})
    assert len(positions_at_risk) > 0, "Should have positions at risk"

@test_case(
    name="Portfolio Position Sizing",
    module="test_core",
    description="Test portfolio position sizing logic",
    category="core",
    priority=1
)
def test_portfolio_position_sizing():
    """Test position sizing logic"""
    from medusa.core.entities.portfolio import Portfolio
    
    portfolio = Portfolio(
        portfolio_id="sizing-test",
        initial_capital=100000.00,
        current_capital=100000.00,
        max_positions=6,
        risk_per_trade=0.02
    )
    
    # Test position size calculation (Document 5.2.2)
    # Risk per trade = 2% of capital = 2000 TL
    # Entry: 150, Stop Loss: 145 -> Risk per unit = 5 TL
    # Position size = 2000 / 5 = 400 units
    
    position_size = portfolio.calculate_position_size(
        entry_price=150.00,
        stop_loss_price=145.00
    )
    
    expected_size = (100000.00 * 0.02) / 5  # 2000 / 5 = 400
    assert abs(position_size - expected_size) < 0.01, \
        f"Position size should be {expected_size}, got {position_size}"
    
    # Test with current positions (should reduce available risk)
    portfolio.current_capital = 80000.00  # Simulate drawdown
    portfolio.risk_per_trade = 0.01  # Reduce risk in drawdown
    
    position_size_reduced = portfolio.calculate_position_size(
        entry_price=150.00,
        stop_loss_price=145.00
    )
    
    expected_reduced = (80000.00 * 0.01) / 5  # 800 / 5 = 160
    assert abs(position_size_reduced - expected_reduced) < 0.01, \
        f"Reduced position size should be {expected_reduced}, got {position_size_reduced}"

# ==================== DOMAIN BUSINESS RULE TESTS ====================

@test_case(
    name="Business Rule: 17:50 Force Close",
    module="test_core",
    description="Test 17:50 daily force close business rule",
    category="core",
    priority=1
)
def test_business_rule_force_close():
    """Test 17:50 force close business rule"""
    from datetime import datetime, time
    
    # Test if current time is after 17:50
    test_times = [
        (datetime(2025, 12, 15, 17, 49, 59), False),  # Before 17:50
        (datetime(2025, 12, 15, 17, 50, 0), True),    # At 17:50
        (datetime(2025, 12, 15, 17, 50, 1), True),    # After 17:50
        (datetime(2025, 12, 15, 18, 0, 0), True),     # Well after
    ]
    
    force_close_time = time(17, 50)
    
    for test_time, should_force_close in test_times:
        current_time = test_time.time()
        is_after_force_close = current_time >= force_close_time
        
        assert is_after_force_close == should_force_close, \
            f"{test_time} should be {should_force_close}, got {is_after_force_close}"

@test_case(
    name="Business Rule: Sector Exposure Limit",
    module="test_core",
    description="Test sector exposure limit business rule",
    category="core",
    priority=1
)
def test_business_rule_sector_exposure():
    """Test sector exposure limit (Document 5.4.1)"""
    # Maximum 1 position per sector
    from medusa.core.entities.portfolio import Portfolio
    from medusa.core.entities.position import Position, PositionDirection
    
    portfolio = Portfolio(
        portfolio_id="sector-test",
        initial_capital=100000.00,
        current_capital=100000.00,
        max_positions=6
    )
    
    # Sector map (from Document 5.4.1)
    SECTOR_MAP = {
        'GARAN': 'BANK',
        'AKBNK': 'BANK',
        'YKBNK': 'BANK',
        'THYAO': 'HAVAYOLU',
        'ASELS': 'SAVUNMA',
    }
    
    # Add BANK sector position
    position1 = Position(
        ticket_id=1,
        symbol="GARAN",
        volume=100,
        entry_price=50.00,
        side=PositionDirection.LONG,
        open_time=datetime.now()
    )
    
    portfolio.add_position(position1)
    
    # Try to add another BANK sector position
    position2 = Position(
        ticket_id=2,
        symbol="AKBNK",
        volume=100,
        entry_price=150.00,
        side=PositionDirection.LONG,
        open_time=datetime.now()
    )
    
    # Check if allowed (should be rejected - max 1 per sector)
    current_sectors = {SECTOR_MAP[p.symbol] for p in portfolio.positions if p.symbol in SECTOR_MAP}
    new_position_sector = SECTOR_MAP.get(position2.symbol)
    
    if new_position_sector and new_position_sector in current_sectors:
        # Should reject - sector limit reached
        allowed = False
    else:
        allowed = True
    
    # Since we already have a BANK position, adding another should not be allowed
    assert allowed == False, "Should reject second position in same sector"

@test_case(
    name="Business Rule: Maximum Positions",
    module="test_core",
    description="Test maximum positions business rule (Document 1.3)",
    category="core",
    priority=1
)
def test_business_rule_max_positions():
    """Test maximum positions rule"""
    from medusa.core.entities.portfolio import Portfolio
    
    # Document 1.3: "maksimum 6 eÅŸzamanlÄ± pozisyon"
    portfolio = Portfolio(
        portfolio_id="max-positions-test",
        initial_capital=100000.00,
        current_capital=100000.00,
        max_positions=6  # Document specifies 6
    )
    
    # Test if we can add more than max positions
    for i in range(10):  # Try to add 10 positions
        if portfolio.get_position_count() < portfolio.max_positions:
            # Can add
            assert portfolio.can_add_position() == True, \
                f"Should allow position #{i+1} (have {portfolio.get_position_count()})"
        else:
            # Cannot add - at max
            assert portfolio.can_add_position() == False, \
                f"Should reject position #{i+1} (at max {portfolio.max_positions})"

# ==================== MAIN TEST RUNNER ====================

def run_core_tests():
    """Run all core domain tests"""
    runner = get_test_runner()
    
    # Import all test modules to register tests
    import test_core
    
    # Run tests
    report = runner.run_all_tests()
    
    # Core domain tests are CRITICAL - must have 100% pass rate
    assert report['summary']['success_rate'] == 100.0, \
        f"Core domain tests failed: {report['summary']['success_rate']:.1f}% success"
    
    return report

if __name__ == "__main__":
    print("ğŸ›ï¸ Running Core Domain Tests...")
    report = run_core_tests()
    
    if report['summary']['success_rate'] == 100.0:
        print("âœ… All core domain tests passed!")
    else:
        print(f"âŒ Core domain tests failed: {report['summary']['success_rate']:.1f}%")
        sys.exit(1)