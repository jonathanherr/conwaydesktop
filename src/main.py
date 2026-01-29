#!/usr/bin/env python3
"""Conway's Game of Life Desktop Widget - Main Entry Point."""
import time
import logging
import sys
from Xlib import X
from Xlib.display import Display
from PIL import Image

from logging_setup import setup_logging
from config import parse_args
from monitor import get_primary_monitor_geometry
from utils import compute_window_size, compute_window_pos
from x11_widget import create_transparent_window, set_click_through
from ewmh import set_ewmh
from cairo_render import CairoRenderer
from life import Life

logger = logging.getLogger(__name__)


# Initialize shm segment
_shm_seg = None
_shm_info = None

def blit(dpy, win, gc, width, height, depth, buf):
    """Blit Cairo buffer to X11 window.
    
    Args:
        dpy: X11 Display
        win: X11 Window
        gc: Graphics context
        width: Window width
        height: Window height
        depth: Window depth (24 or 32)
        buf: Cairo pixel buffer (ARGB32 format)
    """
    try:
        # Convert memoryview to bytes if needed
        if isinstance(buf, memoryview):
            buf = buf.tobytes()
        
        # For 24-bit windows, convert Cairo ARGB32 to X11 BGRX format
        # Cairo ARGB32 on little-endian is BGRA in memory
        # X11 24-bit windows expect BGRX (alpha channel must be 0)
        if depth == 24:
            # Convert to bytearray to modify in place
            buf_array = bytearray(buf)
            # Zero out every 4th byte (alpha channel)
            buf_array[3::4] = b'\x00' * (len(buf_array) // 4)
            buf = bytes(buf_array)
        
        # The problem: put_image uses struct.pack('H', ...) which requires values <= 65535
        # Large images exceed this limit. Solution: send in smaller chunks
        bytes_per_pixel = 4  # Both ARGB32 and BGRX use 4 bytes per pixel
        
        # Send image in horizontal strips to avoid length overflow
        # Calculate safe chunk size: 65535 / (width * 4) to stay under limit
        max_safe_rows = max(1, min(65535 // (width * bytes_per_pixel), height))
        max_rows_per_chunk = max_safe_rows
        
        for y_offset in range(0, height, max_rows_per_chunk):
            chunk_height = min(max_rows_per_chunk, height - y_offset)
            start_byte = y_offset * width * bytes_per_pixel
            end_byte = (y_offset + chunk_height) * width * bytes_per_pixel
            chunk_data = buf[start_byte:end_byte]
            
            # Use the actual window depth instead of hardcoded 32
            win.put_image(gc, 0, y_offset, width, chunk_height, X.ZPixmap, depth, 0, chunk_data)
        
        dpy.flush()
    except Exception as e:
        logger.error(f"Failed to blit buffer: {e}")


def run(cfg):
    """Main application loop.
    
    Args:
        cfg: Configuration object
    """
    # Connect to X11 display
    try:
        dpy = Display()
        logger.info(f"Connected to X11 display: {dpy.get_display_name()}")
    except Exception as e:
        logger.error(f"Failed to connect to X11 display: {e}")
        return 1
    
    # Get monitor geometry
    monitor = get_primary_monitor_geometry(dpy)
    
    # Compute window size and position
    width, height = compute_window_size(cfg, monitor)
    x, y = compute_window_pos(cfg, monitor, width, height)
    
    # Create window (with mouse events enabled if not click-through)
    enable_mouse = not cfg.click_through
    win, has_argb = create_transparent_window(dpy, x, y, width, height, cfg.override_redirect, enable_mouse)
    
    # Get actual window depth
    win_depth = 32 if has_argb else 24
    
    # Set EWMH properties
    set_ewmh(dpy, win, window_type_name=cfg.window_type, resizable=cfg.resizable)
    
    # Set click-through if requested
    if cfg.click_through:
        set_click_through(dpy, win)
    
    # Map window
    win.map()
    dpy.flush()
    logger.info(f"Window mapped with ID {win.id:#x}")
    
    # Create graphics context
    gc = win.create_gc()
    
    # Compute grid dimensions
    rows = height // cfg.cell_size
    cols = width // cfg.cell_size
    logger.info(f"Grid dimensions: {rows}x{cols} cells ({cfg.cell_size}px each)")
    
    # Initialize Game of Life engine
    life = Life(rows, cols, cfg.density, cfg.seed, toroidal=True, 
                two_color=cfg.two_color, interaction_prob=cfg.interaction_prob,
                generations_mode=cfg.generations_mode)
    
    # Initialize Cairo renderer
    renderer = CairoRenderer(width, height, cfg.alive_rgba, cfg.bg_opacity, cfg.red_rgba)
    
    # Mouse drag state
    is_dragging = False
    last_drag_cell = None
    
    # Window resize tracking
    current_width = width
    current_height = height
    current_rows = rows
    current_cols = cols
    
    # Frame timing
    target_dt = 1.0 / cfg.fps
    last_frame_time = time.perf_counter()
    frame_count = 0
    last_fps_log = time.monotonic()
    last_status_log = time.monotonic()
    
    logger.info(f"Starting main loop at {cfg.fps} FPS")
    
    try:
        while True:
            # Process X11 events
            while dpy.pending_events():
                event = dpy.next_event()
                if event.type == X.Expose:
                    logger.debug("Expose event received")
                elif event.type == X.ConfigureNotify:
                    # Handle window resize
                    new_width = event.width
                    new_height = event.height
                    
                    if cfg.resizable and (new_width != current_width or new_height != current_height):
                        logger.info(f"Window resized from {current_width}x{current_height} to {new_width}x{new_height}")
                        current_width = new_width
                        current_height = new_height
                        
                        # Recalculate grid dimensions
                        new_rows = new_height // cfg.cell_size
                        new_cols = new_width // cfg.cell_size
                        
                        if new_rows != current_rows or new_cols != current_cols:
                            logger.info(f"Grid resized from {current_rows}x{current_cols} to {new_rows}x{new_cols}")
                            current_rows = new_rows
                            current_cols = new_cols
                            
                            # Recreate Life with new dimensions
                            life = Life(new_rows, new_cols, cfg.density, cfg.seed, toroidal=True,
                                      two_color=cfg.two_color, interaction_prob=cfg.interaction_prob,
                                      generations_mode=cfg.generations_mode)
                            
                            # Recreate renderer with new dimensions
                            renderer = CairoRenderer(new_width, new_height, cfg.alive_rgba, 
                                                   cfg.bg_opacity, cfg.red_rgba)
                            
                            # Update graphics context
                            gc = win.create_gc()
                elif event.type == X.ButtonPress:
                    # Start dragging - always create living cells
                    is_dragging = True
                    mouse_x = event.event_x
                    mouse_y = event.event_y
                    
                    # Convert screen coordinates to grid coordinates
                    grid_col = mouse_x // cfg.cell_size
                    grid_row = mouse_y // cfg.cell_size
                    
                    # Check bounds and create living cell
                    if 0 <= grid_row < current_rows and 0 <= grid_col < current_cols:
                        life.grid[grid_row, grid_col] = 1
                        last_drag_cell = (grid_row, grid_col)
                        logger.info(f"Started drawing at ({grid_row}, {grid_col}) - pausing simulation")
                elif event.type == X.ButtonRelease:
                    # Stop dragging
                    if is_dragging:
                        logger.info("Stopped drawing - resuming simulation")
                        is_dragging = False
                        last_drag_cell = None
                elif event.type == X.MotionNotify:
                    # Handle mouse drag to draw living cells
                    if is_dragging:
                        mouse_x = event.event_x
                        mouse_y = event.event_y
                        
                        # Convert screen coordinates to grid coordinates
                        grid_col = mouse_x // cfg.cell_size
                        grid_row = mouse_y // cfg.cell_size
                        
                        # Check bounds and create living cell (avoid duplicates)
                        if 0 <= grid_row < current_rows and 0 <= grid_col < current_cols:
                            if last_drag_cell != (grid_row, grid_col):
                                life.grid[grid_row, grid_col] = 1
                                last_drag_cell = (grid_row, grid_col)
            
            # Step the simulation (pause while drawing)
            if not is_dragging:
                changed, stable = life.step()
            else:
                changed, stable = False, False
            now = time.monotonic()
            
            # Check if we should restart (improved stagnation detection)
            if cfg.restart_on_stable:
                since_unique = now - life.last_unique_time
                since_alive = now - life.last_alive_change
                
                # Restart if either:
                # 1. Pattern is stable (static or repeating) for stable_seconds
                # 2. Alive count hasn't changed for stable_seconds
                should_restart = False
                restart_reason = ""
                
                if stable and since_unique >= cfg.stable_seconds:
                    should_restart = True
                    restart_reason = f"stable pattern for {since_unique:.1f}s"
                elif since_alive >= cfg.stable_seconds:
                    should_restart = True
                    restart_reason = f"alive count ({life.last_alive_count}) unchanged for {since_alive:.1f}s"
                
                if should_restart:
                    logger.info(f"Restarting: {restart_reason} (gen {life.generation})")
                    life.randomize(cfg.density)
            
            # For 24-bit windows, clear to show desktop background
            if win_depth == 24:
                win.clear_area(0, 0, current_width, current_height)
                dpy.flush()
            
            # Render
            if cfg.generations_mode:
                renderer.draw_cells(life.grid, cfg.cell_size,
                                  color_palette=life.color_palette,
                                  color_counts=life.color_counts)
            elif cfg.two_color:
                renderer.draw_cells(life.grid, cfg.cell_size, 
                                  grid_red=life.grid_red,
                                  green_count=life.last_alive_count,
                                  red_count=life.last_alive_count_red)
            else:
                renderer.draw_cells(life.grid, cfg.cell_size)
            buf = renderer.get_buffer()
            
            # Blit to window
            blit(dpy, win, gc, current_width, current_height, win_depth, buf)
            
            # Frame pacing
            now = time.perf_counter()
            elapsed = now - last_frame_time
            sleep_time = max(0, target_dt - elapsed)
            time.sleep(sleep_time)
            last_frame_time = time.perf_counter()
            
            # Log FPS periodically
            frame_count += 1
            if now - last_fps_log >= 10.0:
                actual_fps = frame_count / (now - last_fps_log)
                if cfg.generations_mode:
                    num_colors = len(life.color_counts)
                    logger.info(f"FPS: {actual_fps:.1f}, Generation: {life.generation}, "
                               f"Alive cells: {life.last_alive_count}, Colors: {num_colors}")
                elif cfg.two_color:
                    logger.info(f"FPS: {actual_fps:.1f}, Generation: {life.generation}, "
                               f"Green cells: {life.last_alive_count}, Red cells: {life.last_alive_count_red}")
                else:
                    logger.info(f"FPS: {actual_fps:.1f}, Generation: {life.generation}, "
                               f"Alive cells: {life.last_alive_count}")
                frame_count = 0
                last_fps_log = now
            
            # Log detailed status less frequently (every 5 seconds)
            if now - last_status_log >= 5.0:
                since_unique = now - life.last_unique_time
                since_alive = now - life.last_alive_change
                logger.debug(f"Status: gen={life.generation}, alive={life.last_alive_count}, "
                            f"stable={stable}, since_unique={since_unique:.1f}s, "
                            f"since_alive={since_alive:.1f}s")
                last_status_log = now
                
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
    except Exception as e:
        logger.exception(f"Error in main loop: {e}")
        return 1
    finally:
        logger.info("Shutting down")
        dpy.close()
    
    return 0


def main():
    """Entry point."""
    # Parse configuration (before logging setup to get log level)
    # We need to do a two-pass parse to get log level first
    import argparse
    pre_parser = argparse.ArgumentParser(add_help=False)
    pre_parser.add_argument('--log-level', type=str, default='INFO')
    pre_args, _ = pre_parser.parse_known_args()
    
    # Setup logging
    setup_logging(log_level=pre_args.log_level)
    
    logger.info("=" * 60)
    logger.info("Conway's Game of Life Desktop Widget Starting")
    logger.info("=" * 60)
    
    # Parse full configuration
    cfg = parse_args()
    
    # Run application
    exit_code = run(cfg)
    
    logger.info("=" * 60)
    logger.info("Conway's Game of Life Desktop Widget Exiting")
    logger.info("=" * 60)
    
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
