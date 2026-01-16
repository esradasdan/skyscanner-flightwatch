"""
API & Logic Layer - Skyscanner API Client with Sliding Window Algorithm

This module provides the flight price scanning logic including:
- Mock API for testing (swap with real API when ready)
- Sliding window algorithm to find best prices for a trip duration
"""

import random
import calendar
from datetime import date, timedelta
from dataclasses import dataclass
from typing import Optional, Protocol
import httpx


@dataclass
class PriceResult:
    """Result from price search."""
    best_price: float
    departure_date: str  # YYYY-MM-DD
    return_date: str     # YYYY-MM-DD
    outbound_price: float
    inbound_price: float


@dataclass
class CalendarDay:
    """Single day in the calendar grid."""
    date: str  # YYYY-MM-DD
    price: Optional[float]
    available: bool


class SkyscannerAPIProtocol(Protocol):
    """Protocol for Skyscanner API implementations."""
    
    async def get_calendar_prices(
        self,
        origin: str,
        destination: str,
        year_month: str
    ) -> list[CalendarDay]:
        """Fetch calendar grid prices for a month."""
        ...


class MockSkyscannerAPI:
    """
    Mock Skyscanner API for testing without real API keys.
    
    Generates realistic-looking price data for a given month.
    Prices vary by day of week (weekends more expensive) and
    include some unavailable days.
    
    # TODO: Replace with real API implementation using httpx
    # See RealSkyscannerAPI class below for the integration point
    """
    
    def __init__(self, base_price: float = 150.0, volatility: float = 0.3):
        """
        Initialize the mock API.
        
        Args:
            base_price: Average base price for flights
            volatility: Price variation factor (0-1)
        """
        self.base_price = base_price
        self.volatility = volatility
    
    async def get_calendar_prices(
        self,
        origin: str,
        destination: str,
        year_month: str
    ) -> list[CalendarDay]:
        """
        Generate mock calendar prices for a month.
        
        Args:
            origin: Origin airport code
            destination: Destination airport code
            year_month: Target month in YYYY-MM format
            
        Returns:
            List of CalendarDay objects with prices
        """
        year, month = map(int, year_month.split('-'))
        num_days = calendar.monthrange(year, month)[1]
        
        result = []
        for day in range(1, num_days + 1):
            current_date = date(year, month, day)
            date_str = current_date.isoformat()
            
            # 10% chance of no availability
            if random.random() < 0.1:
                result.append(CalendarDay(
                    date=date_str,
                    price=None,
                    available=False
                ))
                continue
            
            # Base price with variation
            price = self.base_price
            
            # Weekend premium (Fri, Sat, Sun)
            if current_date.weekday() >= 4:
                price *= 1.3
            
            # Random daily variation
            variation = 1 + (random.random() - 0.5) * self.volatility * 2
            price *= variation
            
            # Route-based adjustment (longer codes = further = more expensive)
            route_factor = 1 + (len(origin) + len(destination)) * 0.02
            price *= route_factor
            
            result.append(CalendarDay(
                date=date_str,
                price=round(price, 2),
                available=True
            ))
        
        return result


class RealSkyscannerAPI:
    """
    Real Skyscanner API implementation using httpx.
    
    # TODO: Implement when you have API credentials
    # This uses the RapidAPI Skyscanner wrapper
    """
    
    def __init__(self, api_key: str, base_url: str = "https://skyscanner-api.p.rapidapi.com"):
        """
        Initialize the real API client.
        
        Args:
            api_key: RapidAPI key for Skyscanner
            base_url: API base URL
        """
        self.api_key = api_key
        self.base_url = base_url
        self.client = httpx.AsyncClient(
            headers={
                "X-RapidAPI-Key": api_key,
                "X-RapidAPI-Host": "skyscanner-api.p.rapidapi.com"
            },
            timeout=30.0
        )
    
    async def get_calendar_prices(
        self,
        origin: str,
        destination: str,
        year_month: str
    ) -> list[CalendarDay]:
        """
        Fetch real calendar prices from Skyscanner API.
        
        # TODO: Implement actual API call
        # Endpoint example: /v3/flights/browse/calendar
        
        Args:
            origin: Origin airport code
            destination: Destination airport code
            year_month: Target month in YYYY-MM format
            
        Returns:
            List of CalendarDay objects with prices
        """
        # Example implementation (uncomment and adjust when ready):
        #
        # year, month = year_month.split('-')
        # response = await self.client.get(
        #     f"{self.base_url}/v3/flights/browse/calendar",
        #     params={
        #         "originId": origin,
        #         "destinationId": destination,
        #         "yearMonth": year_month,
        #         "currency": "USD"
        #     }
        # )
        # response.raise_for_status()
        # data = response.json()
        # 
        # return [
        #     CalendarDay(
        #         date=day["date"],
        #         price=day.get("price"),
        #         available=day.get("price") is not None
        #     )
        #     for day in data.get("days", [])
        # ]
        
        raise NotImplementedError(
            "Real API not implemented. Use MockSkyscannerAPI for testing."
        )
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()


class FlightScanner:
    """
    Main scanner class with the sliding window algorithm
    for finding the best flight prices.
    """
    
    def __init__(self, api: SkyscannerAPIProtocol):
        """
        Initialize the scanner with an API implementation.
        
        Args:
            api: API implementation (Mock or Real)
        """
        self.api = api
    
    async def find_best_price(
        self,
        origin: str,
        destination: str,
        year_month: str,
        duration_days: int
    ) -> Optional[PriceResult]:
        """
        Find the best total price for a round trip using the sliding window algorithm.
        
        Algorithm:
        1. Fetch calendar grid for the month (contains daily prices)
        2. Iterate through each day as potential departure date
        3. Calculate return date = departure + duration
        4. If both dates have valid prices, calculate total = outbound + inbound
        5. Track the minimum total and corresponding dates
        
        Args:
            origin: Origin airport code (e.g., 'JFK')
            destination: Destination airport code (e.g., 'LHR')
            year_month: Target month in YYYY-MM format (e.g., '2026-03')
            duration_days: Trip duration in days
            
        Returns:
            PriceResult with best price and dates, or None if no valid combination
        """
        # Fetch outbound calendar (origin -> destination)
        outbound_calendar = await self.api.get_calendar_prices(
            origin, destination, year_month
        )
        
        # Create price lookup for outbound flights
        outbound_prices: dict[str, float] = {
            day.date: day.price
            for day in outbound_calendar
            if day.available and day.price is not None
        }
        
        # For return flights, we might need the next month too
        # For simplicity, fetch both current and next month
        year, month = map(int, year_month.split('-'))
        next_month = month + 1 if month < 12 else 1
        next_year = year if month < 12 else year + 1
        next_year_month = f"{next_year:04d}-{next_month:02d}"
        
        # Fetch inbound calendar (destination -> origin)
        inbound_calendar = await self.api.get_calendar_prices(
            destination, origin, year_month
        )
        inbound_calendar_next = await self.api.get_calendar_prices(
            destination, origin, next_year_month
        )
        
        # Create price lookup for inbound flights
        inbound_prices: dict[str, float] = {}
        for day in inbound_calendar + inbound_calendar_next:
            if day.available and day.price is not None:
                inbound_prices[day.date] = day.price
        
        # Sliding window: find best departure + return combination
        best_result: Optional[PriceResult] = None
        
        for departure_date_str, outbound_price in outbound_prices.items():
            # Calculate return date
            departure_date = date.fromisoformat(departure_date_str)
            return_date = departure_date + timedelta(days=duration_days)
            return_date_str = return_date.isoformat()
            
            # Check if return date has a valid price
            if return_date_str not in inbound_prices:
                continue
            
            inbound_price = inbound_prices[return_date_str]
            total_price = outbound_price + inbound_price
            
            # Update best if this is cheaper
            if best_result is None or total_price < best_result.best_price:
                best_result = PriceResult(
                    best_price=round(total_price, 2),
                    departure_date=departure_date_str,
                    return_date=return_date_str,
                    outbound_price=outbound_price,
                    inbound_price=inbound_price
                )
        
        return best_result


# Convenience function for quick scanning
async def scan_flights(
    origin: str,
    destination: str,
    year_month: str,
    duration_days: int,
    use_mock: bool = True
) -> Optional[PriceResult]:
    """
    Quick function to scan for flight prices.
    
    Args:
        origin: Origin airport code
        destination: Destination airport code
        year_month: Target month (YYYY-MM)
        duration_days: Trip duration in days
        use_mock: Whether to use mock API (default: True)
        
    Returns:
        PriceResult or None
    """
    if use_mock:
        api = MockSkyscannerAPI()
    else:
        # TODO: Load API key from environment
        raise NotImplementedError("Real API requires API key configuration")
    
    scanner = FlightScanner(api)
    return await scanner.find_best_price(origin, destination, year_month, duration_days)
