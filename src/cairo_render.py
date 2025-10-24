"""Cairo rendering for Game of Life visualization."""
import logging
import cairo

logger = logging.getLogger(__name__)


class CairoRenderer:
    """Renders Game of Life grid using Cairo."""
    
    def __init__(self, width, height, alive_rgba=(0.435, 1.0, 0.435, 1.0), bg_opacity=0.0):
        """Initialize Cairo renderer.
        
        Args:
            width: Surface width in pixels
            height: Surface height in pixels
            alive_rgba: Color for alive cells as (r, g, b, a) tuple of floats 0.0-1.0
            bg_opacity: Background opacity 0.0 (fully transparent) to 1.0 (opaque)
        """
        self.width = width
        self.height = height
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        self.ctx = cairo.Context(self.surface)
        self.alive_rgba = alive_rgba
        self.bg_opacity = bg_opacity
        
        logger.info(f"Initialized Cairo renderer: {width}x{height}, color RGBA{alive_rgba}, bg_opacity={bg_opacity}")
    
    def clear(self):
        """Clear the surface and optionally fill with semi-transparent background."""
        self.ctx.save()
        self.ctx.set_operator(cairo.OPERATOR_CLEAR)
        self.ctx.paint()
        self.ctx.restore()
        
        # Add semi-transparent background if requested
        if self.bg_opacity > 0.0:
            self.ctx.save()
            self.ctx.set_source_rgba(0, 0, 0, self.bg_opacity)
            self.ctx.paint()
            self.ctx.restore()
    
    def draw_cells(self, grid, cell_size):
        """Draw the grid of alive cells.
        
        Args:
            grid: numpy array of shape (rows, cols) with 1 for alive, 0 for dead
            cell_size: Size of each cell in pixels
        """
        self.clear()
        
        r, g, b, a = self.alive_rgba
        self.ctx.set_source_rgba(r, g, b, a)
        
        rows, cols = grid.shape
        
        # Draw rectangles for each alive cell
        for y in range(rows):
            row = grid[y]
            if row.any():
                for x in row.nonzero()[0]:
                    self.ctx.rectangle(x * cell_size, y * cell_size, cell_size, cell_size)
        
        self.ctx.fill()
    
    def get_buffer(self):
        """Get the raw pixel buffer.
        
        Returns:
            bytes-like object containing ARGB32 pixel data
        """
        self.surface.flush()
        return self.surface.get_data()
