"""
Shared Data Layer - SQLite Database for Flight Alerts

This module provides async SQLite operations for storing and managing
flight price alerts.
"""

import aiosqlite
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional
from dataclasses import dataclass


# Database path configuration
DATA_DIR = Path(__file__).parent.parent / "data"
DB_PATH = DATA_DIR / "flights.db"


@dataclass
class FlightAlert:
    """Represents a flight price alert."""
    id: str
    origin: str
    destination: str
    date_mode: str
    target_date: str  # YYYY-MM format
    trip_duration_days: int
    current_lowest_price: Optional[float]
    outbound_price: Optional[float]  # Direct flight price (origin → destination)
    inbound_price: Optional[float]   # Return flight price (destination → origin)
    best_departure_date: Optional[str]
    best_return_date: Optional[str]
    last_checked_at: Optional[str]
    status: str
    created_at: str


async def init_db() -> None:
    """
    Initialize the SQLite database with the alerts table schema.
    Creates the data directory and database file if they don't exist.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    async with aiosqlite.connect(DB_PATH) as db:
        # Create table if not exists
        await db.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id TEXT PRIMARY KEY,
                origin TEXT NOT NULL,
                destination TEXT NOT NULL,
                date_mode TEXT NOT NULL DEFAULT 'specific_month',
                target_date TEXT NOT NULL,
                trip_duration_days INTEGER NOT NULL,
                current_lowest_price REAL,
                outbound_price REAL,
                inbound_price REAL,
                best_departure_date TEXT,
                best_return_date TEXT,
                last_checked_at TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                created_at TEXT NOT NULL
            )
        """)
        
        # Migration: Add outbound_price and inbound_price columns if they don't exist
        try:
            await db.execute("ALTER TABLE alerts ADD COLUMN outbound_price REAL")
        except:
            pass  # Column already exists
        
        try:
            await db.execute("ALTER TABLE alerts ADD COLUMN inbound_price REAL")
        except:
            pass  # Column already exists
        
        await db.commit()


async def add_alert(
    origin: str,
    destination: str,
    target_date: str,
    trip_duration_days: int
) -> FlightAlert:
    """
    Add a new flight alert to the database.
    
    Args:
        origin: Origin airport code (e.g., 'JFK')
        destination: Destination airport code (e.g., 'LHR')
        target_date: Target month in YYYY-MM format
        trip_duration_days: Duration of the trip in days
        
    Returns:
        The created FlightAlert object
    """
    alert_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat()
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO alerts (
                id, origin, destination, date_mode, target_date,
                trip_duration_days, status, created_at
            ) VALUES (?, ?, ?, 'specific_month', ?, ?, 'active', ?)
        """, (alert_id, origin.upper(), destination.upper(), 
              target_date, trip_duration_days, created_at))
        await db.commit()
    
    return FlightAlert(
        id=alert_id,
        origin=origin.upper(),
        destination=destination.upper(),
        date_mode='specific_month',
        target_date=target_date,
        trip_duration_days=trip_duration_days,
        current_lowest_price=None,
        outbound_price=None,
        inbound_price=None,
        best_departure_date=None,
        best_return_date=None,
        last_checked_at=None,
        status='active',
        created_at=created_at
    )


def _row_to_alert(row) -> FlightAlert:
    """Convert a database row to FlightAlert, handling missing columns."""
    d = dict(row)
    # Handle migration - old rows might not have these columns
    if 'outbound_price' not in d:
        d['outbound_price'] = None
    if 'inbound_price' not in d:
        d['inbound_price'] = None
    return FlightAlert(**d)


async def get_active_alerts() -> list:
    """
    Fetch all active flight alerts from the database.
    
    Returns:
        List of active FlightAlert objects
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM alerts WHERE status = 'active'"
        ) as cursor:
            rows = await cursor.fetchall()
            return [_row_to_alert(row) for row in rows]


async def get_all_alerts() -> list:
    """
    Fetch all flight alerts from the database.
    
    Returns:
        List of all FlightAlert objects
    """
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM alerts ORDER BY created_at DESC") as cursor:
            rows = await cursor.fetchall()
            return [_row_to_alert(row) for row in rows]


async def update_alert_price(
    alert_id: str,
    new_price: float,
    departure_date: str,
    return_date: str,
    outbound_price: float = None,
    inbound_price: float = None
) -> None:
    """
    Update the lowest price found for an alert.
    
    Args:
        alert_id: The alert UUID
        new_price: The new lowest total price found
        departure_date: Best departure date (YYYY-MM-DD)
        return_date: Best return date (YYYY-MM-DD)
        outbound_price: Price for outbound flight (origin → destination)
        inbound_price: Price for return flight (destination → origin)
    """
    checked_at = datetime.utcnow().isoformat()
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            UPDATE alerts 
            SET current_lowest_price = ?,
                outbound_price = ?,
                inbound_price = ?,
                best_departure_date = ?,
                best_return_date = ?,
                last_checked_at = ?
            WHERE id = ?
        """, (new_price, outbound_price, inbound_price, departure_date, return_date, checked_at, alert_id))
        await db.commit()


async def update_last_checked(alert_id: str) -> None:
    """
    Update the last_checked_at timestamp for an alert.
    
    Args:
        alert_id: The alert UUID
    """
    checked_at = datetime.utcnow().isoformat()
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE alerts SET last_checked_at = ? WHERE id = ?",
            (checked_at, alert_id)
        )
        await db.commit()


async def pause_alert(alert_id: str) -> None:
    """
    Pause an active alert.
    
    Args:
        alert_id: The alert UUID
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE alerts SET status = 'paused' WHERE id = ?",
            (alert_id,)
        )
        await db.commit()


async def resume_alert(alert_id: str) -> None:
    """
    Resume a paused alert.
    
    Args:
        alert_id: The alert UUID
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE alerts SET status = 'active' WHERE id = ?",
            (alert_id,)
        )
        await db.commit()


async def delete_alert(alert_id: str) -> None:
    """
    Delete an alert from the database.
    
    Args:
        alert_id: The alert UUID
    """
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        await db.commit()
