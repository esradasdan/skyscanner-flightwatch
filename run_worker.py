#!/usr/bin/env python3
"""
Entry point for the Background Worker.

Run this to start the Skyscanner Flight Tracker background worker.
The worker polls prices and sends notifications for price drops.
"""

from skyscanner_tracker.worker import run_worker

if __name__ == "__main__":
    run_worker()
