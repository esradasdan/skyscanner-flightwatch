"""
MCP Server - AI Assistant Interface for Flight Tracker

This module provides the FastMCP server with tools and resources
for AI assistants to interact with the flight tracker.

Tools:
- add_flight_watch: Add a new flight price watch
- list_watches: List all watches with prices
- scan_prices: Check prices for all watches
- delete_watch: Remove a watch

Resources:
- flight://updates: Latest price notifications
"""

import json
from datetime import datetime
from pathlib import Path

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    print("ERROR: 'mcp' package not installed.")
    print("This requires Python 3.10+ and the mcp package.")
    print("")
    print("Install with:")
    print("  pip install mcp")
    print("")
    print("Or use the demo version instead:")
    print("  python3 run_demo.py")
    exit(1)

from .database import (
    init_db, add_alert, get_all_alerts, delete_alert,
    update_alert_price, FlightAlert
)
from .scanner import MockSkyscannerAPI, FlightScanner


# Initialize FastMCP server
mcp = FastMCP("Skyscanner Flight Tracker")

# Configuration
DATA_DIR = Path(__file__).parent.parent / "data"
UPDATES_LOG = DATA_DIR / "updates.log"
CURRENCY_SYMBOL = "₺"
BASE_PRICE = 4500.0

# Airport names for display
AIRPORTS = {
    "IST": "Istanbul Airport", "SAW": "Istanbul Sabiha Gökçen",
    "ESB": "Ankara", "ADB": "İzmir", "AYT": "Antalya",
    "BEG": "Belgrade", "SOF": "Sofia", "OTP": "Bucharest",
    "ATH": "Athens", "SJJ": "Sarajevo", "ZAG": "Zagreb",
    "LHR": "London Heathrow", "CDG": "Paris", "AMS": "Amsterdam",
    "FRA": "Frankfurt", "BCN": "Barcelona", "FCO": "Rome",
    "VIE": "Vienna", "PRG": "Prague", "BUD": "Budapest",
    "DXB": "Dubai", "DOH": "Doha", "JFK": "New York",
}


def format_price(amount: float) -> str:
    return f"{CURRENCY_SYMBOL}{amount:,.2f}"


def generate_skyscanner_link(origin: str, dest: str, depart: str, ret: str) -> str:
    d = depart.replace("-", "")[2:]
    r = ret.replace("-", "")[2:]
    return f"https://www.skyscanner.com/transport/flights/{origin.lower()}/{dest.lower()}/{d}/{r}/"


def generate_google_flights_link(origin: str, dest: str, depart: str, ret: str) -> str:
    return f"https://www.google.com/travel/flights?q=Flights%20from%20{origin}%20to%20{dest}%20on%20{depart}%20return%20{ret}"


def format_alert(alert: FlightAlert) -> dict:
    """Format a FlightAlert for JSON output."""
    result = {
        "id": alert.id,
        "route": f"{alert.origin} → {alert.destination}",
        "origin": {"code": alert.origin, "name": AIRPORTS.get(alert.origin, alert.origin)},
        "destination": {"code": alert.destination, "name": AIRPORTS.get(alert.destination, alert.destination)},
        "target_month": alert.target_date,
        "trip_duration_days": alert.trip_duration_days,
        "status": alert.status,
    }
    
    if alert.current_lowest_price:
        result["price"] = {
            "total": format_price(alert.current_lowest_price),
            "total_raw": alert.current_lowest_price,
            "outbound": format_price(alert.outbound_price) if alert.outbound_price else None,
            "outbound_raw": alert.outbound_price,
            "return": format_price(alert.inbound_price) if alert.inbound_price else None,
            "return_raw": alert.inbound_price,
        }
        result["dates"] = {
            "departure": alert.best_departure_date,
            "return": alert.best_return_date,
        }
        result["booking_links"] = {
            "skyscanner": generate_skyscanner_link(
                alert.origin, alert.destination,
                alert.best_departure_date, alert.best_return_date
            ),
            "google_flights": generate_google_flights_link(
                alert.origin, alert.destination,
                alert.best_departure_date, alert.best_return_date
            ),
        }
    else:
        result["price"] = None
        result["dates"] = None
        result["booking_links"] = None
    
    return result


@mcp.tool()
async def add_flight_watch(
    origin: str,
    destination: str,
    year_month: str,
    duration_days: int = 7
) -> str:
    """
    Add a new flight price watch.
    
    The system will monitor prices for round-trip flights and find the
    cheapest dates. Currency is Turkish Lira (₺).
    
    Args:
        origin: Origin airport code (e.g., 'IST', 'SAW', 'ESB')
        destination: Destination airport code (e.g., 'BEG', 'LHR', 'CDG')
        year_month: Target month in YYYY-MM format (e.g., '2026-03')
        duration_days: Trip duration in days (default: 7)
        
    Returns:
        Confirmation with alert details
    """
    await init_db()
    
    # Validate
    origin = origin.upper().strip()
    destination = destination.upper().strip()
    
    if len(origin) < 2 or len(origin) > 4:
        return json.dumps({"error": "Invalid origin. Use 3-letter airport code like 'IST'."})
    
    if len(destination) < 2 or len(destination) > 4:
        return json.dumps({"error": "Invalid destination. Use 3-letter airport code like 'BEG'."})
    
    try:
        year, month = map(int, year_month.split('-'))
        if month < 1 or month > 12:
            raise ValueError()
    except:
        return json.dumps({"error": "Invalid date. Use YYYY-MM format like '2026-03'."})
    
    if duration_days < 1 or duration_days > 30:
        return json.dumps({"error": "Duration must be 1-30 days."})
    
    alert = await add_alert(origin, destination, year_month, duration_days)
    
    return json.dumps({
        "success": True,
        "message": f"Flight watch created: {origin} → {destination} in {year_month} ({duration_days} days)",
        "alert": format_alert(alert),
        "next_step": "Use scan_prices() to check current prices"
    }, indent=2)


@mcp.tool()
async def list_watches() -> str:
    """
    List all flight watches with current prices.
    
    Shows:
    - Route and airports
    - Best price found (outbound + return = total)
    - Best travel dates
    - Booking links (Skyscanner, Google Flights)
    
    Returns:
        JSON list of all flight watches
    """
    await init_db()
    alerts = await get_all_alerts()
    
    if not alerts:
        return json.dumps({
            "message": "No flight watches. Use add_flight_watch() to create one.",
            "watches": []
        })
    
    formatted = [format_alert(a) for a in alerts]
    
    return json.dumps({
        "count": len(alerts),
        "currency": "TRY (₺)",
        "watches": formatted
    }, indent=2)


@mcp.tool()
async def scan_prices() -> str:
    """
    Scan current prices for all flight watches.
    
    Checks each watch and finds the cheapest round-trip combination.
    Updates prices in database if a better deal is found.
    
    Returns:
        JSON with scan results including best prices and booking links
    """
    await init_db()
    alerts = await get_all_alerts()
    
    if not alerts:
        return json.dumps({"message": "No watches to scan. Add one first."})
    
    api = MockSkyscannerAPI(base_price=BASE_PRICE, volatility=0.25)
    scanner = FlightScanner(api)
    
    results = []
    
    for alert in alerts:
        result = await scanner.find_best_price(
            alert.origin, alert.destination,
            alert.target_date, alert.trip_duration_days
        )
        
        if result:
            current = alert.current_lowest_price
            is_new = current is None
            is_better = current is not None and result.best_price < current
            
            if is_new or is_better:
                await update_alert_price(
                    alert.id, result.best_price,
                    result.departure_date, result.return_date,
                    result.outbound_price, result.inbound_price
                )
            
            scan_result = {
                "route": f"{alert.origin} → {alert.destination}",
                "found_price": {
                    "total": format_price(result.best_price),
                    "outbound": format_price(result.outbound_price),
                    "return": format_price(result.inbound_price),
                },
                "dates": {
                    "departure": result.departure_date,
                    "return": result.return_date,
                },
                "booking_links": {
                    "skyscanner": generate_skyscanner_link(
                        alert.origin, alert.destination,
                        result.departure_date, result.return_date
                    ),
                    "google": generate_google_flights_link(
                        alert.origin, alert.destination,
                        result.departure_date, result.return_date
                    ),
                },
            }
            
            if is_new:
                scan_result["status"] = "NEW - First price recorded"
            elif is_better:
                savings = current - result.best_price
                pct = (savings / current) * 100
                scan_result["status"] = f"PRICE DROP! Save {format_price(savings)} ({pct:.1f}%)"
                scan_result["previous_price"] = format_price(current)
            else:
                scan_result["status"] = "No change"
                scan_result["current_best"] = format_price(current)
            
            results.append(scan_result)
        else:
            results.append({
                "route": f"{alert.origin} → {alert.destination}",
                "status": "No prices found"
            })
    
    return json.dumps({
        "scanned": len(results),
        "results": results
    }, indent=2)


@mcp.tool()
async def delete_watch(watch_id: str) -> str:
    """
    Delete a flight watch by ID.
    
    Args:
        watch_id: The watch ID (first 8 characters are enough)
        
    Returns:
        Confirmation message
    """
    await init_db()
    alerts = await get_all_alerts()
    
    # Find matching alert
    for alert in alerts:
        if alert.id.startswith(watch_id):
            await delete_alert(alert.id)
            return json.dumps({
                "success": True,
                "message": f"Deleted: {alert.origin} → {alert.destination}"
            })
    
    return json.dumps({
        "error": f"Watch not found: {watch_id}",
        "hint": "Use list_watches() to see all watch IDs"
    })


@mcp.resource("flight://updates")
async def get_flight_updates() -> str:
    """
    Get latest flight price notifications.
    
    Returns recent price drops and updates logged by the system.
    """
    if not UPDATES_LOG.exists():
        return json.dumps({
            "message": "No updates yet. Run scan_prices() to check prices.",
            "updates": []
        })
    
    try:
        with open(UPDATES_LOG, 'r') as f:
            lines = f.readlines()[-20:]
        return json.dumps({
            "count": len(lines),
            "updates": [l.strip() for l in lines if l.strip()]
        }, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)})


def run_server():
    """Run the MCP server."""
    mcp.run()


if __name__ == "__main__":
    run_server()
