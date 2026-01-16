#!/usr/bin/env python3
"""
Entry point for the MCP Server.

Run this to start the Skyscanner Flight Tracker MCP server.
The server exposes tools and resources for AI assistants.
"""

from skyscanner_tracker.server import run_server

if __name__ == "__main__":
    run_server()
