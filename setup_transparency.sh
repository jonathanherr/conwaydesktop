#!/usr/bin/env bash
set -euo pipefail

echo "Conway Desktop - Transparency Setup"
echo "===================================="
echo ""

# Check if a compositor is running
if pgrep -x "picom|compton|xcompmgr" > /dev/null; then
    echo "✓ Compositor is already running"
    exit 0
fi

echo "✗ No compositor detected"
echo ""
echo "To enable transparency, you need a compositor running."
echo "Recommended: picom (lightweight, modern)"
echo ""
echo "Install options:"
echo "  1. Install picom:  sudo apt install picom"
echo "  2. Install compton: sudo apt install compton"
echo ""
echo "After installing, run:"
echo "  picom -b  # Runs in background"
echo ""
echo "Or add to your startup applications."
echo ""
echo "Would you like to install picom now? (requires sudo)"
read -p "Install picom? [y/N]: " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Installing picom..."
    sudo apt update && sudo apt install -y picom
    echo ""
    echo "Starting picom..."
    picom -b
    echo "✓ Picom installed and started"
    echo ""
    echo "To make it permanent, add 'picom -b' to your startup applications."
else
    echo "Skipped installation."
    echo "You can manually install and start a compositor later."
fi
