#!/usr/bin/env python3
"""
Skyscanner Flight Tracker - Menu Version

Interactive menu-based flight tracker.
Currency: Turkish Lira (₺ TRY)

Works with Python 3.9+
"""

import asyncio
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple, Dict

sys.path.insert(0, str(Path(__file__).parent))

from skyscanner_tracker.database import (
    init_db, add_alert, get_all_alerts, delete_alert, DATA_DIR, update_alert_price
)
from skyscanner_tracker.scanner import MockSkyscannerAPI, FlightScanner
from skyscanner_tracker.worker import send_notification


# ============================================================
# SETTINGS - Change these for your use case
# ============================================================
SETTINGS = {
    "currency_code": "TRY",
    "currency_symbol": "₺",
    "currency_name": "Turkish Lira",
    "base_price": 4500.0,       # Base price in TRY
    "price_volatility": 0.25,   # Price variation (0-1)
    "default_duration": 7,       # Default trip duration in days
}


# ============================================================
# AIRPORT CODES - Add your airports here
# ============================================================
AIRPORTS: Dict[str, str] = {
    # ═══════════════════════════════════════════════════════
    # TURKEY
    # ═══════════════════════════════════════════════════════
    "IST": "Istanbul Airport",
    "SAW": "Istanbul Sabiha Gökçen",
    "ESB": "Ankara Esenboğa",
    "ADB": "İzmir Adnan Menderes",
    "AYT": "Antalya",
    "DLM": "Dalaman",
    "BJV": "Bodrum Milas",
    "TZX": "Trabzon",
    "GZT": "Gaziantep",
    "ADA": "Adana",
    "VAN": "Van Ferit Melen",
    "ERZ": "Erzurum",
    "DIY": "Diyarbakır",
    "KYA": "Konya",
    "SZF": "Samsun",
    
    # ═══════════════════════════════════════════════════════
    # BALKANS
    # ═══════════════════════════════════════════════════════
    "BEG": "Belgrade (Belgrad)",
    "SOF": "Sofia (Sofya)",
    "OTP": "Bucharest (Bükreş)",
    "ATH": "Athens (Atina)",
    "SJJ": "Sarajevo (Saraybosna)",
    "ZAG": "Zagreb",
    "SKP": "Skopje (Üsküp)",
    "TGD": "Podgorica",
    "TIA": "Tirana",
    "PRN": "Pristina (Priştine)",
    "LJU": "Ljubljana",
    "DBV": "Dubrovnik",
    "SPU": "Split",
    
    # ═══════════════════════════════════════════════════════
    # WESTERN EUROPE
    # ═══════════════════════════════════════════════════════
    "LHR": "London Heathrow",
    "LGW": "London Gatwick",
    "STN": "London Stansted",
    "LTN": "London Luton",
    "CDG": "Paris Charles de Gaulle",
    "ORY": "Paris Orly",
    "AMS": "Amsterdam Schiphol",
    "FRA": "Frankfurt",
    "MUC": "Munich (Münih)",
    "BER": "Berlin",
    "DUS": "Düsseldorf",
    "HAM": "Hamburg",
    "FCO": "Rome Fiumicino",
    "MXP": "Milan Malpensa",
    "VCE": "Venice (Venedik)",
    "BCN": "Barcelona",
    "MAD": "Madrid",
    "AGP": "Malaga",
    "PMI": "Palma Mallorca",
    
    # ═══════════════════════════════════════════════════════
    # CENTRAL & EASTERN EUROPE
    # ═══════════════════════════════════════════════════════
    "VIE": "Vienna (Viyana)",
    "PRG": "Prague (Prag)",
    "BUD": "Budapest (Budapeşte)",
    "WAW": "Warsaw (Varşova)",
    "KRK": "Krakow",
    
    # ═══════════════════════════════════════════════════════
    # NORDIC
    # ═══════════════════════════════════════════════════════
    "CPH": "Copenhagen (Kopenhag)",
    "ARN": "Stockholm",
    "OSL": "Oslo",
    "HEL": "Helsinki",
    
    # ═══════════════════════════════════════════════════════
    # OTHER EUROPE
    # ═══════════════════════════════════════════════════════
    "ZRH": "Zurich (Zürih)",
    "GVA": "Geneva (Cenevre)",
    "BRU": "Brussels (Brüksel)",
    "LIS": "Lisbon (Lizbon)",
    "DUB": "Dublin",
    "EDI": "Edinburgh",
    "MAN": "Manchester",
    
    # ═══════════════════════════════════════════════════════
    # MIDDLE EAST
    # ═══════════════════════════════════════════════════════
    "DXB": "Dubai",
    "AUH": "Abu Dhabi",
    "DOH": "Doha",
    "KWI": "Kuwait (Kuveyt)",
    "BAH": "Bahrain",
    "MCT": "Muscat",
    "RUH": "Riyadh (Riyad)",
    "JED": "Jeddah (Cidde)",
    "TLV": "Tel Aviv",
    "AMM": "Amman",
    "BEY": "Beirut (Beyrut)",
    "CAI": "Cairo (Kahire)",
    "SSH": "Sharm El Sheikh",
    "HRG": "Hurghada",
    
    # ═══════════════════════════════════════════════════════
    # AMERICAS
    # ═══════════════════════════════════════════════════════
    "JFK": "New York JFK",
    "EWR": "Newark",
    "LAX": "Los Angeles",
    "ORD": "Chicago O'Hare",
    "MIA": "Miami",
    "SFO": "San Francisco",
    "BOS": "Boston",
    "IAD": "Washington Dulles",
    "ATL": "Atlanta",
    "DFW": "Dallas",
    "YYZ": "Toronto",
    "YVR": "Vancouver",
    "MEX": "Mexico City",
    "GRU": "São Paulo",
    "EZE": "Buenos Aires",
    
    # ═══════════════════════════════════════════════════════
    # ASIA
    # ═══════════════════════════════════════════════════════
    "BKK": "Bangkok",
    "SIN": "Singapore (Singapur)",
    "KUL": "Kuala Lumpur",
    "HKG": "Hong Kong",
    "NRT": "Tokyo Narita",
    "HND": "Tokyo Haneda",
    "ICN": "Seoul Incheon",
    "PEK": "Beijing (Pekin)",
    "PVG": "Shanghai",
    "DEL": "Delhi",
    "BOM": "Mumbai",
    "DPS": "Bali Denpasar",
    "CGK": "Jakarta",
    "MNL": "Manila",
    "HAN": "Hanoi",
    "SGN": "Ho Chi Minh City",
    
    # ═══════════════════════════════════════════════════════
    # AFRICA
    # ═══════════════════════════════════════════════════════
    "JNB": "Johannesburg",
    "CPT": "Cape Town",
    "NBO": "Nairobi",
    "ADD": "Addis Ababa",
    "CMN": "Casablanca",
    "TUN": "Tunis",
    "ALG": "Algiers (Cezayir)",
}


def format_price(amount: float) -> str:
    """Format price with currency symbol."""
    return f"{SETTINGS['currency_symbol']}{amount:,.2f}"


def generate_skyscanner_link(origin: str, dest: str, depart_date: str, return_date: str) -> str:
    """
    Generate Skyscanner booking link.
    
    Args:
        origin: Origin airport code (e.g., 'IST')
        dest: Destination airport code (e.g., 'BEG')  
        depart_date: Departure date YYYY-MM-DD
        return_date: Return date YYYY-MM-DD
    
    Returns:
        Skyscanner search URL
    """
    # Format dates as YYMMDD for Skyscanner
    depart = depart_date.replace("-", "")[2:]  # 2026-03-15 -> 260315
    ret = return_date.replace("-", "")[2:]
    
    return f"https://www.skyscanner.com/transport/flights/{origin.lower()}/{dest.lower()}/{depart}/{ret}/"


def generate_google_flights_link(origin: str, dest: str, depart_date: str, return_date: str) -> str:
    """
    Generate Google Flights booking link.
    
    Args:
        origin: Origin airport code
        dest: Destination airport code
        depart_date: Departure date YYYY-MM-DD
        return_date: Return date YYYY-MM-DD
    
    Returns:
        Google Flights search URL
    """
    return f"https://www.google.com/travel/flights?q=Flights%20from%20{origin}%20to%20{dest}%20on%20{depart_date}%20return%20{return_date}"


def generate_booking_links(origin: str, dest: str, depart_date: str, return_date: str) -> dict:
    """Generate all booking links for a flight."""
    return {
        "skyscanner": generate_skyscanner_link(origin, dest, depart_date, return_date),
        "google": generate_google_flights_link(origin, dest, depart_date, return_date),
    }


def print_header(text: str):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  ✈️  {text}")
    print("=" * 60)


def print_alert(alert, index: int = None, prefix: str = "", show_links: bool = True):
    """Pretty print an alert with outbound/return breakdown."""
    idx = f"[{index}] " if index else ""
    print(f"{prefix}{idx}📍 {alert.origin} → {alert.destination}")
    origin_name = AIRPORTS.get(alert.origin, "")
    dest_name = AIRPORTS.get(alert.destination, "")
    if origin_name or dest_name:
        print(f"{prefix}    ({origin_name} → {dest_name})")
    print(f"{prefix}    📅 Month: {alert.target_date} | Duration: {alert.trip_duration_days} days")
    
    if alert.current_lowest_price:
        # Show outbound and return breakdown
        print(f"{prefix}    ┌─────────────────────────────────────────")
        
        # Outbound (Direct / Gidiş)
        outbound_price = getattr(alert, 'outbound_price', None)
        if outbound_price:
            print(f"{prefix}    │ ✈️  Gidiş  ({alert.best_departure_date}): {format_price(outbound_price)}")
        else:
            print(f"{prefix}    │ ✈️  Gidiş  ({alert.best_departure_date})")
        
        # Return (Dönüş)
        inbound_price = getattr(alert, 'inbound_price', None)
        if inbound_price:
            print(f"{prefix}    │ ✈️  Dönüş  ({alert.best_return_date}): {format_price(inbound_price)}")
        else:
            print(f"{prefix}    │ ✈️  Dönüş  ({alert.best_return_date})")
        
        print(f"{prefix}    ├─────────────────────────────────────────")
        print(f"{prefix}    │ 💰 TOPLAM: {format_price(alert.current_lowest_price)}")
        print(f"{prefix}    └─────────────────────────────────────────")
        
        # Show booking links
        if show_links and alert.best_departure_date and alert.best_return_date:
            links = generate_booking_links(
                alert.origin, alert.destination,
                alert.best_departure_date, alert.best_return_date
            )
            print(f"{prefix}    🔗 Skyscanner: {links['skyscanner']}")
            print(f"{prefix}    🔗 Google: {links['google']}")
    else:
        print(f"{prefix}    ⏳ No price data yet (run scan to check prices)")
    print(f"{prefix}    ID: {alert.id[:8]}...")


def show_airports():
    """Display all available airport codes."""
    print_header("Airport Codes")
    
    # Group airports by region
    current_region = ""
    for code, name in AIRPORTS.items():
        # Print region headers based on order in dict
        if code in ["IST"]:
            print("\n  🇹🇷 TURKEY:")
        elif code in ["BEG"]:
            print("\n  🌍 BALKANS:")
        elif code in ["LHR"]:
            print("\n  🌍 WESTERN EUROPE:")
        elif code in ["VIE"]:
            print("\n  🌍 CENTRAL EUROPE:")
        elif code in ["CPH"]:
            print("\n  🌍 NORDIC:")
        elif code in ["ZRH"]:
            print("\n  🌍 OTHER EUROPE:")
        elif code in ["DXB"]:
            print("\n  🌍 MIDDLE EAST:")
        elif code in ["JFK"]:
            print("\n  🌎 AMERICAS:")
        elif code in ["BKK"]:
            print("\n  🌏 ASIA:")
        elif code in ["JNB"]:
            print("\n  🌍 AFRICA:")
        
        print(f"     {code}: {name}")
    
    input("\n  Press Enter to continue...")


def get_airport_input(prompt: str) -> str:
    """Get and validate airport code input."""
    while True:
        code = input(prompt).strip().upper()
        
        if code == "?":
            show_airports()
            continue
        
        if code in AIRPORTS:
            print(f"   → {AIRPORTS[code]}")
            return code
        
        if 2 <= len(code) <= 4 and code.isalpha():
            confirm = input(f"   '{code}' not in list. Use anyway? (y/n): ").strip().lower()
            if confirm == 'y':
                return code
        
        print("   ❌ Enter a valid airport code (type '?' to see list)")


def get_month_input() -> str:
    """Get and validate month input."""
    current_year = datetime.now().year
    current_month = datetime.now().month
    
    print(f"   (Format: YYYY-MM, e.g., {current_year}-06)")
    
    while True:
        date_str = input("📅 Target month: ").strip()
        
        try:
            # Handle short format like "6" or "06"
            if date_str.isdigit() and 1 <= int(date_str) <= 12:
                month = int(date_str)
                year = current_year if month >= current_month else current_year + 1
                return f"{year}-{month:02d}"
            
            # Handle YYYY-MM format
            if "-" in date_str:
                year, month = map(int, date_str.split('-'))
                if 2024 <= year <= 2030 and 1 <= month <= 12:
                    return f"{year}-{month:02d}"
        except:
            pass
        
        print("   ❌ Enter month as YYYY-MM (e.g., 2026-06) or just month number (e.g., 6)")


def get_duration_input() -> int:
    """Get and validate duration input."""
    default = SETTINGS["default_duration"]
    
    while True:
        duration_str = input(f"⏱️  Trip duration in days [{default}]: ").strip()
        
        if not duration_str:
            return default
        
        try:
            duration = int(duration_str)
            if 1 <= duration <= 30:
                return duration
        except:
            pass
        
        print("   ❌ Enter a number between 1 and 30")


async def add_flight_watch():
    """Add a new flight watch."""
    print_header("Add Flight Watch")
    print("\n  Type '?' to see airport codes\n")
    
    origin = get_airport_input("📍 Origin airport code: ")
    destination = get_airport_input("📍 Destination airport code: ")
    year_month = get_month_input()
    duration = get_duration_input()
    
    print(f"\n🔄 Creating flight watch...")
    
    await init_db()
    alert = await add_alert(origin, destination, year_month, duration)
    
    print(f"\n✅ Flight watch created!")
    print_alert(alert, prefix="   ")


async def list_watches():
    """List all flight watches."""
    print_header("Your Flight Watches")
    
    alerts = await get_all_alerts()
    
    if not alerts:
        print("\n  📋 No flight watches yet. Add one to start!")
        return
    
    print(f"\n  📋 {len(alerts)} flight watch(es):\n")
    for i, alert in enumerate(alerts, 1):
        print_alert(alert, index=i, prefix="  ")
        print()


async def scan_prices():
    """Scan prices for all watches."""
    print_header("Scanning Prices")
    
    alerts = await get_all_alerts()
    
    if not alerts:
        print("\n  ⚠️ No flight watches. Add one first!")
        return
    
    api = MockSkyscannerAPI(
        base_price=SETTINGS["base_price"],
        volatility=SETTINGS["price_volatility"]
    )
    scanner = FlightScanner(api)
    
    for alert in alerts:
        print(f"\n  🔍 {alert.origin} → {alert.destination} ({alert.target_date})...")
        
        result = await scanner.find_best_price(
            alert.origin, alert.destination,
            alert.target_date, alert.trip_duration_days
        )
        
        if result:
            # Show round-trip breakdown
            print(f"\n     ╔═══════════════════════════════════════════════════╗")
            print(f"     ║  🎯 BEST ROUND-TRIP DEAL                          ║")
            print(f"     ╠═══════════════════════════════════════════════════╣")
            print(f"     ║  ✈️  {alert.origin} → {alert.destination} ({result.departure_date}):  {format_price(result.outbound_price):>12} ║")
            print(f"     ║  ✈️  {alert.destination} → {alert.origin} ({result.return_date}):  {format_price(result.inbound_price):>12} ║")
            print(f"     ╠═══════════════════════════════════════════════════╣")
            print(f"     ║  � TOTAL ROUND-TRIP:            {format_price(result.best_price):>15} ║")
            print(f"     ╚═══════════════════════════════════════════════════╝")
            
            # Generate and show booking links
            links = generate_booking_links(
                alert.origin, alert.destination,
                result.departure_date, result.return_date
            )
            print(f"\n     📌 BOOK NOW:")
            print(f"     • Skyscanner: {links['skyscanner']}")
            print(f"     • Google Flights: {links['google']}")
            
            current = alert.current_lowest_price
            
            if current is None:
                await update_alert_price(
                    alert.id, result.best_price,
                    result.departure_date, result.return_date,
                    result.outbound_price, result.inbound_price
                )
                print(f"\n     📝 First price recorded!")
                
            elif result.best_price < current:
                savings = current - result.best_price
                pct = (savings / current) * 100
                await update_alert_price(
                    alert.id, result.best_price,
                    result.departure_date, result.return_date,
                    result.outbound_price, result.inbound_price
                )
                print(f"\n     🎉 PRICE DROP! Was {format_price(current)} → Now {format_price(result.best_price)}")
                print(f"     💵 You save: {format_price(savings)} ({pct:.1f}% off!)")
                send_notification(
                    f"✈️ {alert.origin}→{alert.destination}",
                    f"{format_price(current)} → {format_price(result.best_price)}"
                )
            else:
                print(f"\n     📊 No improvement (current best: {format_price(current)})")
        else:
            print(f"     ⚠️ No prices found")


async def delete_watch():
    """Delete a flight watch."""
    print_header("Delete Flight Watch")
    
    alerts = await get_all_alerts()
    
    if not alerts:
        print("\n  📋 No watches to delete.")
        return
    
    print(f"\n  📋 {len(alerts)} flight watch(es):\n")
    for i, alert in enumerate(alerts, 1):
        print_alert(alert, index=i, prefix="  ")
        print()
    
    print("  [0] Cancel\n")
    
    try:
        choice = int(input("  Select to delete (0 to cancel): ").strip())
        if choice == 0:
            print("  Cancelled.")
            return
        if 1 <= choice <= len(alerts):
            alert = alerts[choice - 1]
            confirm = input(f"  Delete {alert.origin}→{alert.destination}? (y/n): ").strip().lower()
            if confirm == 'y':
                await delete_alert(alert.id)
                print(f"  ✅ Deleted!")
    except (ValueError, IndexError):
        print("  ❌ Invalid selection")


async def reset_all():
    """Delete all watches."""
    print_header("Reset All Watches")
    
    alerts = await get_all_alerts()
    
    if not alerts:
        print("\n  📋 No watches to reset.")
        return
    
    print(f"\n  ⚠️ This will DELETE all {len(alerts)} flight watch(es)!")
    confirm = input("  Type 'RESET' to confirm: ").strip()
    
    if confirm == "RESET":
        for alert in alerts:
            await delete_alert(alert.id)
        print(f"  ✅ Deleted {len(alerts)} watch(es)!")
    else:
        print("  Cancelled.")


def show_settings():
    """Show and modify settings."""
    print_header("Settings")
    
    while True:
        print(f"""
  Current Settings:
  
  1) Currency: {SETTINGS['currency_name']} ({SETTINGS['currency_symbol']})
  2) Base Price: {format_price(SETTINGS['base_price'])}
  3) Default Duration: {SETTINGS['default_duration']} days
  4) Price Volatility: {int(SETTINGS['price_volatility']*100)}%
  
  0) Back to main menu
""")
        choice = input("  Select (0-4): ").strip()
        
        if choice == "0":
            break
        elif choice == "1":
            print("\n  Currencies:")
            print("    1) TRY - Turkish Lira (₺)")
            print("    2) USD - US Dollar ($)")
            print("    3) EUR - Euro (€)")
            curr = input("  Choose (1-3): ").strip()
            if curr == "1":
                SETTINGS.update({"currency_code": "TRY", "currency_symbol": "₺", 
                               "currency_name": "Turkish Lira", "base_price": 4500.0})
            elif curr == "2":
                SETTINGS.update({"currency_code": "USD", "currency_symbol": "$",
                               "currency_name": "US Dollar", "base_price": 150.0})
            elif curr == "3":
                SETTINGS.update({"currency_code": "EUR", "currency_symbol": "€",
                               "currency_name": "Euro", "base_price": 140.0})
            print(f"  ✅ Changed to {SETTINGS['currency_name']}")
        elif choice == "2":
            try:
                price = float(input(f"  New base price: ").strip())
                if price > 0:
                    SETTINGS["base_price"] = price
                    print(f"  ✅ Base price: {format_price(price)}")
            except:
                print("  ❌ Invalid number")
        elif choice == "3":
            try:
                days = int(input("  New default duration (days): ").strip())
                if 1 <= days <= 30:
                    SETTINGS["default_duration"] = days
                    print(f"  ✅ Default duration: {days} days")
            except:
                print("  ❌ Invalid number")
        elif choice == "4":
            try:
                vol = int(input("  Volatility % (0-100): ").strip())
                if 0 <= vol <= 100:
                    SETTINGS["price_volatility"] = vol / 100
                    print(f"  ✅ Volatility: {vol}%")
            except:
                print("  ❌ Invalid number")


async def show_menu():
    """Show main menu."""
    print(f"""
╔════════════════════════════════════════════════════════╗
║  SKYSCANNER FLIGHT TRACKER                             ║
║  Currency: {SETTINGS['currency_symbol']} {SETTINGS['currency_code']:<44}║
╚════════════════════════════════════════════════════════╝

  1) ➕ Add flight watch
  2) 🔍 Scan prices  
  3) 📋 List watches
  4) 🗑️  Delete watch
  5) 🔄 Reset all
  6) ⚙️  Settings
  7) 📖 Airport codes
  0) 🚪 Exit
""")
    return input("  Choose (0-7): ").strip()


async def main():
    print("\n" + "🛫 " + "=" * 54 + " 🛫")
    print("      SKYSCANNER FLIGHT TRACKER")
    print(f"      {SETTINGS['currency_name']} ({SETTINGS['currency_symbol']})")
    print("🛫 " + "=" * 54 + " 🛫")
    
    await init_db()
    
    while True:
        try:
            choice = await show_menu()
            
            if choice == "1":
                await add_flight_watch()
            elif choice == "2":
                await scan_prices()
            elif choice == "3":
                await list_watches()
            elif choice == "4":
                await delete_watch()
            elif choice == "5":
                await reset_all()
            elif choice == "6":
                show_settings()
            elif choice == "7":
                show_airports()
            elif choice == "0":
                print("\n  👋 Güle güle!")
                break
            else:
                print("  ❌ Choose 0-7")
                
        except KeyboardInterrupt:
            print("\n\n  👋 Güle güle!")
            break
        except Exception as e:
            print(f"\n  ❌ Error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
