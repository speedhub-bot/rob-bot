#!/bin/bash
# Rob Bot - Linux Server Deployment Script
# Usage: bash deploy.sh

set -e

echo "=== Rob Bot Deployment ==="

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "Installing Python3..."
    sudo apt update && sudo apt install -y python3 python3-pip python3-venv
fi

# Create venv if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create data directories
mkdir -p data/users data/cookies data/results data/logs

echo ""
echo "=== Setup Complete ==="
echo ""
echo "To run the bot:"
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
echo "To run in background with systemd:"
echo "  sudo cp robbot.service /etc/systemd/system/"
echo "  sudo systemctl daemon-reload"
echo "  sudo systemctl enable --now robbot"
echo ""
echo "To check logs:"
echo "  sudo journalctl -u robbot -f"
echo "  # or"
echo "  tail -f data/logs/bot.log"
