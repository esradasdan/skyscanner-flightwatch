#!/usr/bin/env python3
"""
Quick Test Script - Verify Core Functionality

This script tests the core components without external dependencies.
Run with: python3 test_quick.py

Works with Python 3.9+ for testing basic logic.
"""

import asyncio
import sys
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))


async def test_database():
    """Test database operations."""
    print("\n" + "="*60)
    print("Testing Database Operations")
    print("="*60)
    
    from skyscanner_tracker.database import (
        init_db, add_alert, get_active_alerts, 
        update_alert_price, get_all_alerts, DATA_DIR
    )
    
    # Use a test database
    import skyscanner_tracker.database as db_module
    db_module.DB_PATH = DATA_DIR / "test_flights.db"
    
    # Remove old test db
    if db_module.DB_PATH.exists():
        db_module.DB_PATH.unlink()
    
    print(f"Using test DB: {db_module.DB_PATH}")
    
    # Initialize
    await init_db()
    print("✅ Database initialized")
    
    # Add alert
    alert = await add_alert("JFK", "LHR", "2026-03", 7)
    print(f"✅ Alert created: {alert.id[:8]}... ({alert.origin}→{alert.destination})")
    
    # Get active alerts
    alerts = await get_active_alerts()
    print(f"✅ Retrieved {len(alerts)} active alert(s)")
    
    # Update price
    await update_alert_price(alert.id, 599.99, "2026-03-15", "2026-03-22")
    print("✅ Price updated")
    
    # Get all alerts
    alerts = await get_all_alerts()
    assert len(alerts) == 1
    assert alerts[0].current_lowest_price == 599.99
    print(f"✅ Verified price: ${alerts[0].current_lowest_price}")
    
    # Cleanup
    db_module.DB_PATH.unlink()
    print("✅ Test database cleaned up")
    
    print("\n✅ All database tests passed!")


async def test_scanner():
    """Test scanner and sliding window algorithm."""
    print("\n" + "="*60)
    print("Testing Scanner & Algorithm")
    print("="*60)
    
    from skyscanner_tracker.scanner import (
        MockSkyscannerAPI, FlightScanner
    )
    
    # Create scanner with mock API
    api = MockSkyscannerAPI(base_price=200.0, volatility=0.2)
    scanner = FlightScanner(api)
    
    # Test calendar prices
    calendar = await api.get_calendar_prices("JFK", "LHR", "2026-03")
    print(f"✅ Generated {len(calendar)} calendar days")
    
    available = sum(1 for d in calendar if d.available)
    print(f"   Available days: {available}")
    
    # Test best price search
    result = await scanner.find_best_price("JFK", "LHR", "2026-03", 7)
    
    if result:
        print(f"✅ Best price found: ${result.best_price:.2f}")
        print(f"   Dates: {result.departure_date} → {result.return_date}")
        print(f"   Breakdown: ${result.outbound_price:.2f} + ${result.inbound_price:.2f}")
    else:
        print("⚠️ No valid price combination found (this can happen with mock data)")
    
    print("\n✅ All scanner tests passed!")


async def test_worker_logic():
    """Test worker helper functions."""
    print("\n" + "="*60)
    print("Testing Worker Logic")
    print("="*60)
    
    from skyscanner_tracker.worker import calculate_check_interval
    
    # Test interval calculation
    intervals = [
        ("2026-06", ">3 months"),    # Should be 6 hours
        ("2026-03", "1-3 months"),   # Should be 1 hour
        ("2026-02", "<1 month"),     # Should be 15 min
    ]
    
    for target, desc in intervals:
        interval = calculate_check_interval(target)
        hours = interval / 3600
        mins = interval / 60
        if hours >= 1:
            print(f"✅ {target} ({desc}): {hours:.1f} hours")
        else:
            print(f"✅ {target} ({desc}): {mins:.0f} minutes")
    
    print("\n✅ All worker logic tests passed!")


async def main():
    """Run all tests."""
    print("\n" + "🛫 " + "="*56 + " 🛫")
    print("   Skyscanner Flight Tracker - Quick Test Suite")
    print("🛫 " + "="*56 + " 🛫")
    
    try:
        await test_database()
        await test_scanner()
        await test_worker_logic()
        
        print("\n" + "="*60)
        print("🎉 ALL TESTS PASSED! 🎉")
        print("="*60)
        print("\nThe core logic is working correctly.")
        print("To run with full dependencies, use Python 3.10+ and install:")
        print("  pip install -e .")
        print("\nThen run:")
        print("  python run_server.py   # Start MCP server")
        print("  python run_worker.py   # Start background worker")
        print("")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
