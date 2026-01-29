"""EWMH window properties for desktop widget behavior."""
import logging
from Xlib import X, Xatom

logger = logging.getLogger(__name__)

# Atom names
WTYPE = '_NET_WM_WINDOW_TYPE'
STYPE = '_NET_WM_STATE'
DESKTOP = '_NET_WM_WINDOW_TYPE_DESKTOP'
DOCK = '_NET_WM_WINDOW_TYPE_DOCK'
NORMAL = '_NET_WM_WINDOW_TYPE_NORMAL'
STATE_ATOMS = [
    '_NET_WM_STATE_STICKY',
    '_NET_WM_STATE_SKIP_TASKBAR',
    '_NET_WM_STATE_SKIP_PAGER',
    '_NET_WM_STATE_BELOW'
]


def set_ewmh(dpy, win, window_type_name='desktop', window_name="Conway Desktop", resizable=False):
    """Set EWMH properties for desktop widget behavior.
    
    Args:
        dpy: X11 Display object
        win: X11 Window object
        window_type_name: 'desktop', 'dock', or 'normal'
        window_name: Name for the window
        resizable: If True, set window size hints to allow resizing
    """
    # Intern all atoms
    atom_names = [WTYPE, STYPE, DESKTOP, DOCK, NORMAL, '_NET_WM_DESKTOP', '_NET_WM_NAME'] + STATE_ATOMS
    atoms = {name: dpy.intern_atom(name, only_if_exists=False) for name in atom_names}
    
    # Set window type
    if window_type_name == 'dock':
        window_type = atoms[DOCK]
    elif window_type_name == 'normal':
        window_type = atoms[NORMAL]
    else:
        window_type = atoms[DESKTOP]
    
    win.change_property(
        atoms[WTYPE],
        Xatom.ATOM,
        32,
        [window_type],
        X.PropModeReplace
    )
    logger.info(f"Set window type to {window_type_name.upper()}")
    
    # Set window state (skip for normal windows if resizable)
    if window_type_name != 'normal' or not resizable:
        state_values = [atoms[name] for name in STATE_ATOMS]
        win.change_property(
            atoms[STYPE],
            Xatom.ATOM,
            32,
            state_values,
            X.PropModeReplace
        )
        logger.info(f"Set window states: {', '.join(STATE_ATOMS)}")
    
    # Set to appear on all desktops/workspaces (unless normal resizable window)
    if window_type_name != 'normal' or not resizable:
        win.change_property(
            atoms['_NET_WM_DESKTOP'],
            Xatom.CARDINAL,
            32,
            [0xFFFFFFFF],
            X.PropModeReplace
        )
        logger.info("Set window to appear on all desktops")
    
    # Set window name
    win.change_property(
        atoms['_NET_WM_NAME'],
        dpy.intern_atom('UTF8_STRING', only_if_exists=False),
        8,
        window_name.encode('utf-8'),
        X.PropModeReplace
    )
    
    # Set WM_CLASS for identification
    win.set_wm_class('conway-desktop', 'ConwayDesktop')
    logger.info(f"Set window name: {window_name}")
    
    # Set size hints for resizable windows
    if resizable:
        set_wm_size_hints(win)
    
    dpy.flush()


def set_wm_size_hints(win, min_width=200, min_height=100):
    """Set WM size hints to allow window resizing.
    
    Args:
        win: X11 Window object
        min_width: Minimum window width
        min_height: Minimum window height
    """
    # Use window.set_wm_normal_hints with min_width and min_height
    # The window manager will make the window resizable
    try:
        win.set_wm_normal_hints(
            flags=(1 << 4),  # PMinSize flag
            min_width=min_width,
            min_height=min_height
        )
        logger.info(f"Set size hints: min {min_width}x{min_height}, resizable")
    except Exception as e:
        logger.warning(f"Could not set size hints: {e}")
