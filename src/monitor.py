"""Monitor detection and geometry using RandR."""
import logging
from Xlib.ext import randr

logger = logging.getLogger(__name__)


def get_primary_monitor_geometry(dpy):
    """Get the primary monitor geometry using RandR.
    
    Args:
        dpy: X11 Display object
        
    Returns:
        Dict with keys: x, y, width, height
    """
    try:
        screen = dpy.screen()
        root = screen.root
        
        # Query RandR version
        version = randr.query_version(dpy)
        logger.info(f"RandR version: {version.major_version}.{version.minor_version}")
        
        # Get screen resources
        res = randr.get_screen_resources(root)._data
        
        # Get primary output
        primary_reply = randr.get_output_primary(root)._data
        primary = primary_reply.get('output', 0)
        
        if primary == 0 and res.get('outputs'):
            primary = res['outputs'][0]
            logger.warning("No primary output found, using first available")
        
        # Find CRTC for primary output
        crtc = None
        if primary:
            for out in res.get('outputs', []):
                if out == primary:
                    oi = randr.get_output_info(root, out, res['config_timestamp'])._data
                    if oi.get('crtc', 0) != 0:
                        crtc = oi['crtc']
                        logger.info(f"Found primary output with CRTC {crtc}")
                    break
        
        # Fallback to first active CRTC
        if crtc is None:
            logger.warning("Primary output has no CRTC, searching for first active CRTC")
            for out in res.get('outputs', []):
                oi = randr.get_output_info(root, out, res['config_timestamp'])._data
                if oi.get('crtc', 0) != 0:
                    crtc = oi['crtc']
                    logger.info(f"Using first active CRTC {crtc}")
                    break
        
        if crtc is None:
            logger.error("No active CRTC found, using screen dimensions")
            return {
                'x': 0,
                'y': 0,
                'width': screen.width_in_pixels,
                'height': screen.height_in_pixels
            }
        
        # Get CRTC info
        ci = randr.get_crtc_info(root, crtc, res['config_timestamp'])._data
        geometry = {
            'x': ci.get('x', 0),
            'y': ci.get('y', 0),
            'width': ci.get('width', screen.width_in_pixels),
            'height': ci.get('height', screen.height_in_pixels)
        }
        
        logger.info(f"Primary monitor geometry: {geometry}")
        return geometry
        
    except Exception as e:
        logger.error(f"Error getting monitor geometry via RandR: {e}")
        logger.info("Falling back to screen dimensions")
        screen = dpy.screen()
        return {
            'x': 0,
            'y': 0,
            'width': screen.width_in_pixels,
            'height': screen.height_in_pixels
        }
