"""
Configuration - Global settings for the flight tracker.

Default currency: Turkish Lira (TRY)
"""

# Currency settings
CURRENCY_CODE = "TRY"  # ISO 4217 code
CURRENCY_SYMBOL = "₺"  # Display symbol
CURRENCY_NAME = "Turkish Lira"

# Default base price for mock API (in configured currency)
# Realistic prices for international flights from Turkey
DEFAULT_BASE_PRICE = 4500.0  # ~₺4,500 base price

# Price volatility for mock data (0.0 - 1.0)
PRICE_VOLATILITY = 0.25

# Supported currencies (for future use)
CURRENCIES = {
    "TRY": {"symbol": "₺", "name": "Turkish Lira", "base_price": 4500.0},
    "USD": {"symbol": "$", "name": "US Dollar", "base_price": 150.0},
    "EUR": {"symbol": "€", "name": "Euro", "base_price": 140.0},
    "GBP": {"symbol": "£", "name": "British Pound", "base_price": 120.0},
}


def format_price(amount: float, currency_code: str = None) -> str:
    """
    Format a price with currency symbol.
    
    Args:
        amount: The price amount
        currency_code: Currency code (default: uses CURRENCY_CODE)
        
    Returns:
        Formatted price string (e.g., "₺4,500.00")
    """
    code = currency_code or CURRENCY_CODE
    currency = CURRENCIES.get(code, CURRENCIES["TRY"])
    symbol = currency["symbol"]
    return f"{symbol}{amount:,.2f}"


def get_base_price(currency_code: str = None) -> float:
    """
    Get the base price for mock API in the specified currency.
    
    Args:
        currency_code: Currency code (default: uses CURRENCY_CODE)
        
    Returns:
        Base price for the currency
    """
    code = currency_code or CURRENCY_CODE
    currency = CURRENCIES.get(code, CURRENCIES["TRY"])
    return currency["base_price"]
