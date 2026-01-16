# Skyscanner Flight Tracker

A comprehensive MCP-based flight tracking system with background price monitoring.

## Components

- **MCP Server** (`server.py`) - AI assistant interface with tools and resources
- **Background Worker** (`worker.py`) - Automated price polling and notifications
- **Scanner** (`scanner.py`) - API client with sliding window algorithm
- **Database** (`database.py`) - SQLite storage layer

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Start the MCP Server
```bash
python run_server.py
```

### Start the Background Worker
```bash
python run_worker.py
```

## MCP Tools

- `add_flight_watch(origin, destination, year_month, duration_days)` - Add a new flight alert
- `list_active_watches()` - List all active watches with current prices

## MCP Resources

- `flight://updates` - Latest price drop notifications

## Configuration

Data files are stored in the `data/` directory:
- `flights.db` - SQLite database
- `updates.log` - Notification log for MCP resource
