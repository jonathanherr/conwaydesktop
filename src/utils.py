"""Utility functions for Conway Desktop."""
import logging

logger = logging.getLogger(__name__)


def parse_color(color_str):
    """Parse a color string in #RRGGBB or #RRGGBBAA format.
    
    Args:
        color_str: Color string (e.g., "#6EFF6EFF" or "#FF0000")
        
    Returns:
        Tuple of (r, g, b, a) as floats 0.0-1.0
    """
    if not color_str.startswith('#'):
        raise ValueError(f"Color must start with #: {color_str}")
    
    hex_str = color_str[1:]
    
    if len(hex_str) == 6:
        # #RRGGBB format, default alpha to 1.0
        r = int(hex_str[0:2], 16) / 255.0
        g = int(hex_str[2:4], 16) / 255.0
        b = int(hex_str[4:6], 16) / 255.0
        a = 1.0
    elif len(hex_str) == 8:
        # #RRGGBBAA format
        r = int(hex_str[0:2], 16) / 255.0
        g = int(hex_str[2:4], 16) / 255.0
        b = int(hex_str[4:6], 16) / 255.0
        a = int(hex_str[6:8], 16) / 255.0
    else:
        raise ValueError(f"Invalid color format: {color_str} (expected #RRGGBB or #RRGGBBAA)")
    
    return (r, g, b, a)


def compute_window_size(cfg, monitor):
    """Compute window width and height based on configuration.
    
    Args:
        cfg: Configuration object
        monitor: Dict with 'width' and 'height' keys
        
    Returns:
        Tuple of (width, height)
    """
    if cfg.width is not None and cfg.height is not None:
        return (cfg.width, cfg.height)
    
    width = int(monitor['width'] * cfg.percent)
    height = int(monitor['height'] * cfg.percent)
    
    logger.info(f"Computed window size: {width}x{height} ({cfg.percent*100}% of monitor)")
    return (width, height)


def compute_window_pos(cfg, monitor, width, height):
    """Compute window x and y position based on configuration.
    
    Args:
        cfg: Configuration object
        monitor: Dict with 'x', 'y', 'width', 'height' keys
        width: Window width
        height: Window height
        
    Returns:
        Tuple of (x, y)
    """
    if cfg.center:
        x = monitor['x'] + (monitor['width'] - width) // 2
        y = monitor['y'] + (monitor['height'] - height) // 2
        logger.info(f"Centered window at ({x}, {y})")
    else:
        x = cfg.x if cfg.x is not None else monitor['x']
        y = cfg.y if cfg.y is not None else monitor['y']
        logger.info(f"Positioned window at ({x}, {y})")
    
    return (x, y)
