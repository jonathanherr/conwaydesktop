#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo "Testing Conway Desktop setup..."
echo ""

echo "1. Checking X11 session..."
if [[ "$XDG_SESSION_TYPE" == "x11" ]]; then
    echo "   ✓ Running on X11"
else
    echo "   ⚠ Not running on X11 (session type: $XDG_SESSION_TYPE)"
    echo "     May work under Xwayland but X11 is recommended"
fi
echo ""

echo "2. Checking Python dependencies..."
/usr/bin/python3 -c "
import sys
try:
    import cairo
    print('   ✓ cairo available')
except ImportError:
    print('   ✗ cairo missing - run: sudo apt install python3-cairo')
    sys.exit(1)

try:
    import numpy
    print('   ✓ numpy available')
except ImportError:
    print('   ✗ numpy missing - run: sudo apt install python3-numpy')
    sys.exit(1)

try:
    from Xlib.display import Display
    print('   ✓ python-xlib available')
except ImportError:
    print('   ✗ python-xlib missing - run: sudo apt install python3-xlib')
    sys.exit(1)
"
echo ""

echo "3. Checking monitor setup..."
if command -v xrandr &> /dev/null; then
    PRIMARY=$(xrandr --query | grep " connected primary" | awk '{print $1, $3}')
    if [[ -n "$PRIMARY" ]]; then
        echo "   ✓ Primary monitor: $PRIMARY"
    else
        echo "   ⚠ No primary monitor found"
    fi
else
    echo "   ⚠ xrandr not found"
fi
echo ""

echo "4. Syntax check..."
if /usr/bin/python3 -m py_compile src/*.py 2>/dev/null; then
    echo "   ✓ All Python files compile successfully"
else
    echo "   ✗ Syntax errors found"
    exit 1
fi
echo ""

echo "✓ All checks passed!"
echo ""
echo "To run the application:"
echo "  ./launch.sh"
echo ""
echo "To run with custom options:"
echo "  ./launch.sh --percent 0.3 --fps 25 --cell-size 10"
echo ""
echo "For help:"
echo "  ./launch.sh --help"
