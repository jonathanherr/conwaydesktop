# Conway's Game of Life Desktop Widget

A transparent desktop widget that displays Conway's Game of Life using X11 and Cairo, inspired by Conky's desktop integration techniques.

## Features

- **Desktop Integration**: Uses EWMH window properties to behave like Conky - stays below other windows, skips taskbar, sticks to all workspaces
- **Transparency**: True ARGB transparency with compositing window managers
- **Auto-restart**: Automatically restarts with a new random pattern when the simulation stabilizes
- **Configurable**: Extensive CLI options and JSON config file support
- **Minimal**: Simple, minimalist visualization with configurable colors and cell sizes

## Requirements

### System Dependencies (Ubuntu/Debian)

```bash
sudo apt install python3 python3-cairo python3-numpy x11-utils
```

### Python Dependencies

```bash
pip install -r requirements.txt
```

Or install manually:
```bash
pip install numpy python-xlib pycairo
```

**Note**: If using system Python (`/usr/bin/python3`), the system `python3-cairo` package is preferred and will work automatically.

## Installation

1. Clone or extract this repository
2. Install dependencies (see above)
3. Make scripts executable (already done):
   ```bash
   chmod +x launch.sh src/main.py
   ```

## Usage

### Basic Usage

```bash
./launch.sh
```

This will launch the widget with default settings:
- 25% of primary monitor size
- Centered on primary monitor
- 8px cells
- Green color (#6EFF6EFF)
- 20 FPS
- Auto-restart after 15 seconds of stability

### Command Line Options

```bash
./launch.sh --help
```

#### Window Options
- `--percent 0.25` - Window size as percentage of monitor (0.0-1.0)
- `--width 640` - Explicit window width in pixels
- `--height 270` - Explicit window height in pixels
- `--center` - Center window on monitor (default: true)
- `--x 100 --y 100` - Explicit window position

#### Visual Options
- `--cell-size 10` - Cell size in pixels (default: 8)
- `--alive-color "#FF0000FF"` - Color for alive cells (#RRGGBB or #RRGGBBAA)

#### Game Options
- `--density 0.4` - Initial cell density 0.0-1.0 (default: 0.35)
- `--fps 30` - Target frames per second (default: 20)
- `--stable-seconds 20` - Seconds before restarting stable patterns (default: 15)
- `--seed 42` - Random seed for reproducibility

#### X11/Window Manager Options
- `--window-type dock` - Use DOCK instead of DESKTOP window type
- `--click-through` - Make window click-through (events pass to windows below)
- `--override-redirect` - Bypass window manager (not recommended)

#### Logging
- `--log-level DEBUG` - Set logging level (DEBUG, INFO, WARNING, ERROR)

### Examples

**Large, fast simulation:**
```bash
./launch.sh --percent 0.5 --cell-size 6 --fps 30
```

**Custom color and position:**
```bash
./launch.sh --alive-color "#00FFFFFF" --x 0 --y 0 --width 400 --height 400
```

**Small corner widget:**
```bash
./launch.sh --percent 0.15 --x 10 --y 10 --center false
```

### JSON Configuration

Create a config file (e.g., `config.json`):

```json
{
  "percent": 0.3,
  "cell_size": 6,
  "alive_color": "#FF6E6EFF",
  "fps": 25,
  "stable_seconds": 20,
  "density": 0.4
}
```

Then run:
```bash
./launch.sh --config config.json
```

CLI arguments override config file values.

## How It Works

### Desktop Widget Technique (à la Conky)

The application creates an X11 window with special EWMH (Extended Window Manager Hints) properties:

1. **Window Type**: Set to `_NET_WM_WINDOW_TYPE_DESKTOP` (or `_NET_WM_WINDOW_TYPE_DOCK`)
2. **Window States**:
   - `_NET_WM_STATE_STICKY` - Appears on all workspaces
   - `_NET_WM_STATE_SKIP_TASKBAR` - Doesn't appear in taskbar
   - `_NET_WM_STATE_SKIP_PAGER` - Doesn't appear in workspace switcher
   - `_NET_WM_STATE_BELOW` - Stays below normal windows
3. **Transparency**: Uses 32-bit ARGB visual with XRender extension for true per-pixel transparency

### Rendering

- **Cairo**: ARGB32 image surface for rendering cells with transparency
- **X11**: Direct blitting of Cairo buffer to X11 window using `XPutImage`

### Game of Life

- **Algorithm**: Standard Conway's Game of Life rules with toroidal (wrap-around) topology
- **Stability Detection**: Tracks grid state hashes to detect static patterns and oscillators
- **Auto-restart**: Generates new random initial state when pattern stabilizes

## Troubleshooting

### Window not transparent

**Problem**: Window has black background instead of transparency.

**Solution**: Ensure you have a compositing window manager running:
```bash
# Check if compositor is running (varies by desktop environment)
ps aux | grep -i compos

# On GNOME: usually built-in
# On KDE: usually built-in
# On XFCE: Settings > Window Manager Tweaks > Compositor
# Standalone: picom, compton, xcompmgr
```

### Window appears in taskbar or doesn't stay below

**Problem**: Window manager doesn't respect EWMH hints.

**Solutions**:
1. Try `--window-type dock` instead of desktop
2. Check window properties: `xprop -id <window-id>` (get ID from logs)
3. Some lightweight WMs may not fully support EWMH

### Colors look wrong/swapped

**Problem**: Red and blue channels are swapped.

**Cause**: Rare X server byte order mismatch with Cairo.

**Solution**: File an issue with details about your X server (`xdpyinfo | grep -A 5 "screen #0"`).

### High CPU usage

**Solutions**:
- Reduce FPS: `--fps 10`
- Increase cell size: `--cell-size 12`
- Reduce window size: `--percent 0.15`

### ImportError or ModuleNotFoundError

**Problem**: Missing Python dependencies.

**Solution**:
```bash
# Use system Python with system packages
/usr/bin/python3 src/main.py

# Or install missing packages
pip install -r requirements.txt

# For pycairo build issues
sudo apt install libcairo2-dev python3-dev
```

## Logs

Logs are written to:
- `logs/app.log` - Rotating application log (10 files × 1MB)
- `logs/run.log` - Console output from launch script

Increase verbosity:
```bash
./launch.sh --log-level DEBUG
```

## System Requirements

- **OS**: Linux with X11 (tested on Ubuntu)
- **X11**: XRandR extension (for monitor detection)
- **Compositor**: Required for transparency (Picom, Compton, or built-in to DE)
- **Python**: 3.8+
- **Libraries**: Cairo 1.18+, python-xlib, numpy

**Wayland**: May work under Xwayland but not officially supported. Use X11 session for best results.

## Development

### Project Structure

```
conway-desktop/
├── src/
│   ├── main.py          # Entry point and main loop
│   ├── config.py        # Configuration parsing
│   ├── logging_setup.py # Logging configuration
│   ├── monitor.py       # RandR monitor detection
│   ├── ewmh.py          # EWMH window properties
│   ├── x11_widget.py    # X11 window creation
│   ├── cairo_render.py  # Cairo rendering
│   ├── life.py          # Game of Life engine
│   └── utils.py         # Utility functions
├── logs/                # Log files
├── launch.sh            # Launch script
├── requirements.txt     # Python dependencies
└── README.md
```

### Testing

Run with debug logging:
```bash
./launch.sh --log-level DEBUG
```

Verify EWMH properties:
```bash
# Get window ID from logs (hex value like 0x3c00005)
xprop -id 0x3c00005 | grep -E "(_NET_WM|WM_CLASS)"
```

## License

MIT License - feel free to modify and distribute.

## Credits

- Inspired by [Conky](https://github.com/brndnmtthws/conky) for desktop widget techniques
- Based on Conway's Game of Life (1970)
- Uses python-xlib, pycairo, and numpy

## Contributing

Contributions welcome! Please test on your system and include details about your environment (DE, WM, compositor) in pull requests.
