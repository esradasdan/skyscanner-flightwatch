#!/bin/bash
# Skyscanner Flight Tracker - Setup Script
# This script helps set up the correct Python environment

echo "🛫 Skyscanner Flight Tracker - Setup"
echo "===================================="
echo ""

# Check Python version
PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d'.' -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d'.' -f2)

echo "📌 Current Python: $PYTHON_VERSION"

# Check if Python 3.10+ is available
if [ "$PYTHON_MINOR" -lt 10 ]; then
    echo ""
    echo "⚠️  Python 3.10+ required for MCP server"
    echo ""
    echo "Your options:"
    echo ""
    echo "1) Install Python 3.12 with Homebrew:"
    echo "   brew install python@3.12"
    echo ""
    echo "2) Use pyenv:"
    echo "   brew install pyenv"
    echo "   pyenv install 3.12"
    echo "   pyenv local 3.12"
    echo ""
    echo "3) Run the DEMO (works with Python 3.9+):"
    echo "   python3 run_demo.py"
    echo ""
else
    echo "✅ Python version is compatible!"
    echo ""
    echo "Installing dependencies..."
    pip3 install -e . 2>/dev/null || python3 -m pip install -e .
    echo ""
    echo "✅ Setup complete!"
    echo ""
    echo "Run these commands:"
    echo "   python3 run_server.py   # MCP Server"
    echo "   python3 run_worker.py   # Background Worker"
fi

echo ""
echo "📖 For testing without MCP (Python 3.9+):"
echo "   python3 run_demo.py"
echo ""
