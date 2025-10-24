"""Configuration parsing and management."""
import argparse
import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from utils import parse_color

logger = logging.getLogger(__name__)


@dataclass
class Config:
    """Configuration for Conway Desktop."""
    # Window configuration
    percent: float = 0.25
    width: Optional[int] = None
    height: Optional[int] = None
    center: bool = True
    x: Optional[int] = None
    y: Optional[int] = None
    
    # Monitor selection
    monitor: str = 'primary'
    
    # Cell appearance
    cell_size: int = 8
    alive_color: str = '#6EFF6EFF'
    alive_rgba: tuple = field(default_factory=lambda: (0.435, 1.0, 0.435, 1.0))
    bg_opacity: float = 0.0  # Background opacity 0.0-1.0
    
    # Game configuration
    density: float = 0.35
    fps: int = 20
    stable_seconds: int = 15
    restart_on_stable: bool = True
    seed: Optional[int] = None
    
    # X11/WM configuration
    window_type: str = 'desktop'  # 'desktop' or 'dock'
    sticky: bool = True
    skip_taskbar: bool = True
    skip_pager: bool = True
    below: bool = True
    click_through: bool = False
    override_redirect: bool = False
    
    # Logging
    log_level: str = 'INFO'
    
    def __post_init__(self):
        """Parse color after initialization."""
        self.alive_rgba = parse_color(self.alive_color)


def load_config_file(path):
    """Load configuration from JSON file.
    
    Args:
        path: Path to JSON config file
        
    Returns:
        Dict of config values
    """
    try:
        with open(path, 'r') as f:
            config = json.load(f)
        logger.info(f"Loaded config from {path}")
        return config
    except Exception as e:
        logger.error(f"Failed to load config file {path}: {e}")
        return {}


def parse_args():
    """Parse command line arguments.
    
    Returns:
        Config object
    """
    parser = argparse.ArgumentParser(
        description='Conway\'s Game of Life desktop widget',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )
    
    # Config file
    parser.add_argument('--config', type=str, help='Path to JSON config file')
    
    # Window options
    parser.add_argument('--percent', type=float, help='Window size as percent of monitor (0.0-1.0)')
    parser.add_argument('--width', type=int, help='Window width in pixels')
    parser.add_argument('--height', type=int, help='Window height in pixels')
    parser.add_argument('--no-center', dest='center', action='store_false', help='Disable window centering')
    parser.add_argument('--x', type=int, help='Window X position')
    parser.add_argument('--y', type=int, help='Window Y position')
    
    # Monitor options
    parser.add_argument('--monitor', type=str, help='Monitor selection (primary, or name)')
    
    # Cell options
    parser.add_argument('--cell-size', type=int, help='Cell size in pixels')
    parser.add_argument('--alive-color', type=str, help='Color for alive cells (#RRGGBB or #RRGGBBAA)')
    parser.add_argument('--bg-opacity', type=float, help='Background opacity 0.0 (transparent) to 1.0 (opaque)')
    
    # Game options
    parser.add_argument('--density', type=float, help='Initial cell density (0.0-1.0)')
    parser.add_argument('--fps', type=int, help='Target frames per second')
    parser.add_argument('--stable-seconds', type=int, help='Seconds before restarting stable pattern')
    parser.add_argument('--restart-on-stable', type=bool, help='Auto-restart when stable')
    parser.add_argument('--seed', type=int, help='Random seed for reproducibility')
    
    # X11/WM options
    parser.add_argument('--window-type', type=str, choices=['desktop', 'dock'], help='Window type hint')
    parser.add_argument('--click-through', action='store_true', help='Enable click-through mode')
    parser.add_argument('--override-redirect', action='store_true', help='Bypass window manager')
    
    # Logging
    parser.add_argument('--log-level', type=str, choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], help='Logging level')
    
    args = parser.parse_args()
    
    # Start with defaults
    config_dict = {}
    
    # Load config file if provided
    if args.config:
        config_dict = load_config_file(args.config)
    
    # Override with command line arguments
    for key, value in vars(args).items():
        if value is not None and key != 'config':
            # Convert key from arg format (e.g., 'cell_size') to config format
            config_key = key.replace('-', '_')
            config_dict[config_key] = value
    
    # Create Config object
    config = Config(**{k: v for k, v in config_dict.items() if hasattr(Config, k)})
    
    logger.info(f"Configuration loaded: window={config.width or 'auto'}x{config.height or 'auto'}, "
                f"cell_size={config.cell_size}, fps={config.fps}")
    
    return config
