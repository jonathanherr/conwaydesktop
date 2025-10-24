#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

# Configuration for 2nd monitor (DP-1-1) bottom strip
# Monitor DP-1-1: 1920x1080 at position 2560,0
# Window: 100% width (1920px), 15% height (162px), bottom-aligned

WIDTH=1920
HEIGHT=162
X=2560
Y=918  # 1080 - 162 = 918 (bottom alignment)

# Use semi-transparent green for alive cells (last two hex digits = alpha)
# 80 = 50% opacity, 40 = 25% opacity, CC = 80% opacity
ALIVE_COLOR="#6EFF6E80"  # Green with 50% opacity

echo "Starting Conway Desktop on 2nd monitor bottom strip"
echo "  Position: ${X},${Y}"
echo "  Size: ${WIDTH}x${HEIGHT}"
echo "  Monitor: DP-1-1 (2560x0, 1920x1080)"
echo "  Cell opacity: 50% (transparent green)"
echo ""

exec ./launch.sh --width "$WIDTH" --height "$HEIGHT" --x "$X" --y "$Y" --no-center --alive-color "$ALIVE_COLOR" "$@"
