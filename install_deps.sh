#!/usr/bin/env bash
set -euo pipefail

echo "Installing system dependencies for Conway Desktop..."

sudo apt install -y \
    python3 \
    python3-cairo \
    python3-numpy \
    python3-xlib \
    x11-utils

echo ""
echo "Dependencies installed successfully!"
echo "You can now run: ./launch.sh"
