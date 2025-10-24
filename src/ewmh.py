"""EWMH window properties for desktop widget behavior."""
import logging
from Xlib import X, Xatom

logger = logging.getLogger(__name__)

# Atom names
WTYPE = '_NET_WM_WINDOW_TYPE'
STYPE = '_NET_WM_STATE'
DESKTOP = '_NET_WM_WINDOW_TYPE_DESKTOP'
DOCK = '_NET_WM_WINDOW_TYPE_DOCK'
STATE_ATOMS = [
    '_NET_WM_STATE_STICKY',
    '_NET_WM_STATE_SKIP_TASKBAR',
    '_NET_WM_STATE_SKIP_PAGER',
    '_NET_WM_STATE_BELOW'
]


def set_ewmh(dpy, win, use_dock=False, window_name="Conway Desktop"):
    """Set EWMH properties for desktop widget behavior.
    
    Args:
        dpy: X11 Display object
        win: X11 Window object
        use_dock: If True, use DOCK type instead of DESKTOP
        window_name: Name for the window
    """
    # Intern all atoms
    atom_names = [WTYPE, STYPE, DESKTOP, DOCK, '_NET_WM_DESKTOP', '_NET_WM_NAME'] + STATE_ATOMS
    atoms = {name: dpy.intern_atom(name, only_if_exists=False) for name in atom_names}
    
    # Set window type
    window_type = atoms[DOCK] if use_dock else atoms[DESKTOP]
    win.change_property(
        atoms[WTYPE],
        Xatom.ATOM,
        32,
        [window_type],
        X.PropModeReplace
    )
    logger.info(f"Set window type to {'DOCK' if use_dock else 'DESKTOP'}")
    
    # Set window state
    state_values = [atoms[name] for name in STATE_ATOMS]
    win.change_property(
        atoms[STYPE],
        Xatom.ATOM,
        32,
        state_values,
        X.PropModeReplace
    )
    logger.info(f"Set window states: {', '.join(STATE_ATOMS)}")
    
    # Set to appear on all desktops/workspaces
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
    
    dpy.flush()
