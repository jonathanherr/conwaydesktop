"""X11 window creation with ARGB transparency support."""
import logging
from Xlib import X
from Xlib.ext import randr
try:
    from Xlib.ext import render
except ImportError:
    render = None

logger = logging.getLogger(__name__)


def find_argb_visual(dpy):
    """Find a 32-bit ARGB visual using XRender.
    
    Args:
        dpy: X11 Display object
        
    Returns:
        Visual ID if found, None otherwise
    """
    if render is None:
        logger.warning("XRender extension not available")
        return None
    
    try:
        pf = render.query_pict_formats(dpy)._data
        screen_idx = dpy.get_default_screen()
        
        if 'screens' not in pf or screen_idx >= len(pf['screens']):
            logger.warning("Could not access screen formats")
            return None
            
        screen_formats = pf['screens'][screen_idx]
        
        # Look for 32-bit depth with alpha
        for depth in screen_formats.get('depths', []):
            if depth.get('depth') == 32:
                for visual in depth.get('visuals', []):
                    fmt_id = visual.get('format')
                    if fmt_id is not None and fmt_id < len(pf.get('formats', [])):
                        fmt = pf['formats'][fmt_id]
                        # Check if this is a Direct format with alpha
                        if (fmt.get('type') == render.PictType.Direct and 
                            fmt.get('direct', {}).get('alpha_mask', 0) != 0):
                            visual_id = visual.get('visual')
                            logger.info(f"Found ARGB visual: {visual_id:#x}")
                            return visual_id
        
        logger.warning("No ARGB visual found")
        return None
        
    except Exception as e:
        logger.error(f"Error finding ARGB visual: {e}")
        return None


def create_transparent_window(dpy, x, y, w, h, override_redirect=False, enable_mouse=True):
    """Create a transparent X11 window.
    
    Args:
        dpy: X11 Display object
        x, y: Window position
        w, h: Window dimensions
        override_redirect: If True, bypass window manager
        enable_mouse: If True, enable mouse button events
        
    Returns:
        Tuple of (window, has_argb)
    """
    screen = dpy.screen()
    root = screen.root
    
    # Set event mask based on mouse enable flag
    event_mask = X.ExposureMask | X.StructureNotifyMask
    if enable_mouse:
        event_mask |= X.ButtonPressMask | X.ButtonReleaseMask | X.PointerMotionMask
    
    # Try to find ARGB visual
    visual_id = find_argb_visual(dpy)
    
    if visual_id:
        # Create window with ARGB visual
        try:
            visual = screen.root_visual.__class__(dpy, visual_id, screen.root_depth)
            cmap = root.create_colormap(visual, X.AllocNone)
            
            win = root.create_window(
                x, y, w, h, 0,
                depth=32,
                window_class=X.InputOutput,
                visual=visual,
                background_pixel=0,
                border_pixel=0,
                colormap=cmap,
                event_mask=event_mask,
                override_redirect=override_redirect
            )
            
            logger.info(f"Created 32-bit ARGB window {win.id:#x} at ({x},{y}) size {w}x{h}")
            return win, True
            
        except Exception as e:
            logger.error(f"Failed to create ARGB window: {e}")
            logger.info("Falling back to 24-bit window")
    
    # Fallback: create normal 24-bit window with ParentRelative background
    # This makes the window pseudo-transparent by copying parent (desktop) pixels
    win = root.create_window(
        x, y, w, h, 0,
        depth=screen.root_depth,
        window_class=X.InputOutput,
        visual=X.CopyFromParent,
        background_pixmap=1,  # ParentRelative (copies root window background)
        border_pixel=0,
        event_mask=event_mask,
        override_redirect=override_redirect
    )
    
    logger.info(f"Created {screen.root_depth}-bit window {win.id:#x} at ({x},{y}) size {w}x{h}")
    return win, False


def set_click_through(dpy, win):
    """Set window to be click-through (events pass to windows below).
    
    Args:
        dpy: X11 Display object
        win: X11 Window object
    """
    try:
        from Xlib.ext import shape
        # Set empty input shape region
        shape.mask(dpy, win, shape.SO.Input, 0, 0, 0)
        dpy.flush()
        logger.info("Set window to click-through mode")
    except Exception as e:
        logger.error(f"Failed to set click-through: {e}")
