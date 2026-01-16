"""
Background Worker - Automated Flight Price Polling

This module provides the background worker that:
- Polls the Skyscanner API at dynamic intervals
- Updates prices in the database when better prices are found
- Sends desktop notifications for price drops
- Logs updates for the MCP resource
"""

import asyncio
import logging
import sys
from datetime import datetime, date
from pathlib import Path
from typing import Optional

from .database import (
    init_db,
    get_active_alerts,
    update_alert_price,
    update_last_checked,
    FlightAlert
)
from .scanner import FlightScanner, MockSkyscannerAPI, PriceResult


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Paths
DATA_DIR = Path(__file__).parent.parent / "data"
UPDATES_LOG = DATA_DIR / "updates.log"


def send_notification(title: str, message: str) -> None:
    """
    Send a desktop notification.
    
    Uses pync on macOS, falls back to console output on other platforms.
    
    Args:
        title: Notification title
        message: Notification body
    """
    try:
        # Try pync for macOS
        import pync
        pync.notify(
            message,
            title=title,
            sound="Glass",
            group="skyscanner-tracker"
        )
        logger.info(f"🔔 Notification sent: {title}")
    except ImportError:
        # Fallback: Print with ASCII art
        print("\n" + "=" * 60)
        print("🔔 " + "=" * 54 + " 🔔")
        print(f"   ✈️  {title}")
        print(f"   {message}")
        print("🔔 " + "=" * 54 + " 🔔")
        print("=" * 60 + "\n")
    except Exception as e:
        logger.warning(f"Failed to send notification: {e}")
        # Still print to console
        print(f"\n🔔 {title}: {message}\n")


def log_update(message: str) -> None:
    """
    Append a message to the updates log file.
    
    This log is read by the MCP flight://updates resource.
    
    Args:
        message: Message to log
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.utcnow().isoformat()
    
    try:
        with open(UPDATES_LOG, 'a') as f:
            f.write(f"[{timestamp}] {message}\n")
    except Exception as e:
        logger.error(f"Failed to write to updates log: {e}")


def calculate_check_interval(target_date: str) -> int:
    """
    Calculate the check interval based on how far away the flight is.
    
    - >3 months away: check every 6 hours
    - 1-3 months away: check every 1 hour
    - <1 month away: check every 15 minutes
    
    Args:
        target_date: Target month in YYYY-MM format
        
    Returns:
        Interval in seconds
    """
    try:
        year, month = map(int, target_date.split('-'))
        # Use the first day of the target month
        target = date(year, month, 1)
        today = date.today()
        
        days_until = (target - today).days
        months_until = days_until / 30.0  # Approximate
        
        if months_until > 3:
            return 6 * 60 * 60  # 6 hours
        elif months_until > 1:
            return 1 * 60 * 60  # 1 hour
        else:
            return 15 * 60  # 15 minutes
            
    except (ValueError, AttributeError):
        # Default to 1 hour if parsing fails
        return 1 * 60 * 60


async def check_alert(
    alert: FlightAlert,
    scanner: FlightScanner
) -> Optional[PriceResult]:
    """
    Check prices for a single alert.
    
    Args:
        alert: The flight alert to check
        scanner: FlightScanner instance
        
    Returns:
        PriceResult if found, None otherwise
    """
    try:
        result = await scanner.find_best_price(
            origin=alert.origin,
            destination=alert.destination,
            year_month=alert.target_date,
            duration_days=alert.trip_duration_days
        )
        return result
        
    except Exception as e:
        logger.error(
            f"Error checking {alert.origin}→{alert.destination}: {e}"
        )
        return None


async def process_alert(
    alert: FlightAlert,
    scanner: FlightScanner
) -> None:
    """
    Process a single alert: check price and update if better.
    
    Args:
        alert: The flight alert to process
        scanner: FlightScanner instance
    """
    route = f"{alert.origin}→{alert.destination}"
    logger.info(f"Checking {route} for {alert.target_date}...")
    
    result = await check_alert(alert, scanner)
    
    if result is None:
        logger.warning(f"No prices found for {route}")
        await update_last_checked(alert.id)
        return
    
    logger.info(
        f"  Found: ${result.best_price:.2f} "
        f"({result.departure_date} → {result.return_date})"
    )
    
    # Check if this is a new best price
    current_price = alert.current_lowest_price
    
    if current_price is None:
        # First price found
        await update_alert_price(
            alert.id,
            result.best_price,
            result.departure_date,
            result.return_date
        )
        
        message = (
            f"Initial price found: ${result.best_price:.2f} "
            f"for {result.departure_date} → {result.return_date}"
        )
        log_update(f"[{route}] {message}")
        logger.info(f"  ✅ {message}")
        
    elif result.best_price < current_price:
        # Price dropped!
        savings = current_price - result.best_price
        percent = (savings / current_price) * 100
        
        await update_alert_price(
            alert.id,
            result.best_price,
            result.departure_date,
            result.return_date
        )
        
        title = f"✈️ Price Drop: {route}"
        message = (
            f"${current_price:.2f} → ${result.best_price:.2f} "
            f"(Save ${savings:.2f}, {percent:.1f}% off!)\n"
            f"Dates: {result.departure_date} → {result.return_date}"
        )
        
        # Send notification
        send_notification(title, message)
        
        # Log for MCP resource
        log_update(f"[{route}] 🎉 PRICE DROP! {message}")
        logger.info(f"  🎉 PRICE DROP! {message}")
        
    else:
        # Price is same or higher
        await update_last_checked(alert.id)
        logger.info(f"  No improvement (current best: ${current_price:.2f})")


async def worker_loop() -> None:
    """
    Main worker loop that continuously checks prices.
    
    Uses dynamic intervals based on how far away each flight is.
    """
    logger.info("=" * 60)
    logger.info("🛫 Skyscanner Flight Tracker - Background Worker Started")
    logger.info("=" * 60)
    
    # Initialize database
    await init_db()
    log_update("Worker started")
    
    # Create scanner with mock API
    # TODO: Replace MockSkyscannerAPI with RealSkyscannerAPI when ready
    api = MockSkyscannerAPI()
    scanner = FlightScanner(api)
    
    # Track last check times per alert
    last_checked: dict[str, datetime] = {}
    
    while True:
        try:
            # Get active alerts
            alerts = await get_active_alerts()
            
            if not alerts:
                logger.info("No active alerts. Waiting for new watches...")
                await asyncio.sleep(60)  # Check for new alerts every minute
                continue
            
            logger.info(f"Processing {len(alerts)} active alert(s)...")
            
            for alert in alerts:
                # Calculate check interval for this alert
                interval = calculate_check_interval(alert.target_date)
                
                # Check if enough time has passed since last check
                now = datetime.utcnow()
                last_time = last_checked.get(alert.id)
                
                if last_time is not None:
                    elapsed = (now - last_time).total_seconds()
                    if elapsed < interval:
                        remaining = interval - elapsed
                        logger.debug(
                            f"Skipping {alert.origin}→{alert.destination} "
                            f"(next check in {remaining/60:.1f} min)"
                        )
                        continue
                
                # Process the alert
                await process_alert(alert, scanner)
                last_checked[alert.id] = now
                
                # Small delay between alerts to avoid rate limiting
                await asyncio.sleep(1)
            
            # Wait before next round
            # Use the shortest interval among all alerts
            if alerts:
                min_interval = min(
                    calculate_check_interval(a.target_date) for a in alerts
                )
                wait_time = min(min_interval, 300)  # Cap at 5 minutes for responsiveness
                logger.info(f"Sleeping for {wait_time/60:.1f} minutes...")
                await asyncio.sleep(wait_time)
            else:
                await asyncio.sleep(60)
                
        except asyncio.CancelledError:
            logger.info("Worker shutdown requested...")
            break
        except Exception as e:
            logger.error(f"Worker error: {e}", exc_info=True)
            # Don't crash - wait and retry
            await asyncio.sleep(30)
    
    log_update("Worker stopped")
    logger.info("Worker stopped.")


def run_worker() -> None:
    """Entry point for running the worker."""
    try:
        asyncio.run(worker_loop())
    except KeyboardInterrupt:
        logger.info("\n👋 Shutdown by user (Ctrl+C)")
        sys.exit(0)


if __name__ == "__main__":
    run_worker()
