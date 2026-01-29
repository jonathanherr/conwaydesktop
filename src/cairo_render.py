"""Cairo rendering for Game of Life visualization."""
import logging
import cairo

logger = logging.getLogger(__name__)


class CairoRenderer:
    """Renders Game of Life grid using Cairo."""
    
    def __init__(self, width, height, alive_rgba=(0.435, 1.0, 0.435, 1.0), bg_opacity=0.0, red_rgba=(1.0, 0.0, 0.0, 1.0)):
        """Initialize Cairo renderer.
        
        Args:
            width: Surface width in pixels
            height: Surface height in pixels
            alive_rgba: Color for alive cells as (r, g, b, a) tuple of floats 0.0-1.0
            bg_opacity: Background opacity 0.0 (fully transparent) to 1.0 (opaque)
            red_rgba: Color for red cells in two-color mode
        """
        self.width = width
        self.height = height
        self.surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        self.ctx = cairo.Context(self.surface)
        self.alive_rgba = alive_rgba
        self.red_rgba = red_rgba
        self.bg_opacity = bg_opacity
        
        logger.info(f"Initialized Cairo renderer: {width}x{height}, color RGBA{alive_rgba}, red RGBA{red_rgba}, bg_opacity={bg_opacity}")
    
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
    
    def draw_cells(self, grid, cell_size, grid_red=None, green_count=None, red_count=None, color_palette=None, color_counts=None):
        """Draw the grid of alive cells.
        
        Args:
            grid: numpy array of shape (rows, cols) with 1 for alive, 0 for dead (green cells)
                  OR color IDs for generations mode
            cell_size: Size of each cell in pixels
            grid_red: Optional numpy array for red cells (two-color mode)
            green_count: Optional count of green cells to display
            red_count: Optional count of red cells to display
            color_palette: Optional list of RGBA tuples for generations mode
            color_counts: Optional dict of color_id -> count for generations mode
        """
        self.clear()
        
        rows, cols = grid.shape
        
        # Generations mode - render by color palette
        if color_palette is not None:
            for color_id in range(1, len(color_palette)):
                r, g, b, a = color_palette[color_id]
                self.ctx.set_source_rgba(r, g, b, a)
                
                for y in range(rows):
                    row = grid[y]
                    color_mask = (row == color_id)
                    if color_mask.any():
                        for x in color_mask.nonzero()[0]:
                            self.ctx.rectangle(x * cell_size, y * cell_size, cell_size, cell_size)
                
                self.ctx.fill()
            
            # Draw generations counts overlay
            if color_counts is not None:
                self._draw_generations_counts(color_palette, color_counts)
        
        # Two-color mode
        elif grid_red is not None:
            # Draw green cells
            r, g, b, a = self.alive_rgba
            self.ctx.set_source_rgba(r, g, b, a)
            
            for y in range(rows):
                row = grid[y]
                if row.any():
                    for x in row.nonzero()[0]:
                        self.ctx.rectangle(x * cell_size, y * cell_size, cell_size, cell_size)
            
            self.ctx.fill()
            
            # Draw red cells
            r, g, b, a = self.red_rgba
            self.ctx.set_source_rgba(r, g, b, a)
            
            for y in range(rows):
                row = grid_red[y]
                if row.any():
                    for x in row.nonzero()[0]:
                        self.ctx.rectangle(x * cell_size, y * cell_size, cell_size, cell_size)
            
            self.ctx.fill()
            
            # Draw counts overlay
            if green_count is not None and red_count is not None:
                self._draw_counts(green_count, red_count)
        
        # Single color mode
        else:
            r, g, b, a = self.alive_rgba
            self.ctx.set_source_rgba(r, g, b, a)
            
            for y in range(rows):
                row = grid[y]
                if row.any():
                    for x in row.nonzero()[0]:
                        self.ctx.rectangle(x * cell_size, y * cell_size, cell_size, cell_size)
            
            self.ctx.fill()
    
    def _draw_counts(self, green_count, red_count):
        """Draw cell counts overlay.
        
        Args:
            green_count: Number of green cells
            red_count: Number of red cells
        """
        # Set up text rendering
        self.ctx.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        self.ctx.set_font_size(16)
        
        # Position in top-right corner with some padding
        padding = 10
        line_height = 20
        x_pos = self.width - 150
        y_pos = padding + line_height
        
        # Draw semi-transparent background
        self.ctx.set_source_rgba(0, 0, 0, 0.7)
        self.ctx.rectangle(x_pos - 5, padding, 145, line_height * 2 + 5)
        self.ctx.fill()
        
        # Draw green count
        self.ctx.set_source_rgba(*self.alive_rgba)
        text = f"Green: {green_count}"
        self.ctx.move_to(x_pos, y_pos)
        self.ctx.show_text(text)
        
        # Draw red count
        y_pos += line_height
        self.ctx.set_source_rgba(*self.red_rgba)
        text = f"Red: {red_count}"
        self.ctx.move_to(x_pos, y_pos)
        self.ctx.show_text(text)
    
    def _draw_generations_counts(self, color_palette, color_counts):
        """Draw color counts as vertical bar chart.
        
        Args:
            color_palette: List of RGBA color tuples
            color_counts: Dict of color_id -> count
        """
        if not color_counts:
            return
        
        # Position in top-right corner
        padding = 10
        chart_width = 200
        chart_height = self.height - (padding * 2)
        x_start = self.width - chart_width - padding
        y_start = padding
        
        # Sort colors by count (descending)
        sorted_colors = sorted(color_counts.items(), key=lambda x: x[1], reverse=True)
        num_to_show = min(10, len(sorted_colors))  # Show top 10 colors
        
        if num_to_show == 0:
            return
        
        # Calculate bar dimensions
        bar_spacing = 4
        available_width = chart_width - (bar_spacing * (num_to_show + 1))
        bar_width = available_width / num_to_show
        
        # Find max count for scaling
        max_count = sorted_colors[0][1] if sorted_colors else 1
        
        # Draw semi-transparent background
        self.ctx.set_source_rgba(0, 0, 0, 0.6)
        self.ctx.rectangle(x_start, y_start, chart_width, chart_height)
        self.ctx.fill()
        
        # Draw bars
        total_cells = sum(color_counts.values())
        for i, (color_id, count) in enumerate(sorted_colors[:num_to_show]):
            if color_id < len(color_palette):
                r, g, b, a = color_palette[color_id]
                
                # Calculate bar height
                bar_height = (count / max_count) * (chart_height - 30) if max_count > 0 else 0
                
                # Position from bottom
                x_pos = x_start + bar_spacing + (i * (bar_width + bar_spacing))
                y_pos = y_start + chart_height - bar_height - 20
                
                # Draw bar
                self.ctx.set_source_rgba(r, g, b, a * 0.9)
                self.ctx.rectangle(x_pos, y_pos, bar_width, bar_height)
                self.ctx.fill()
                
                # Draw border
                self.ctx.set_source_rgba(r * 0.7, g * 0.7, b * 0.7, 1.0)
                self.ctx.set_line_width(1)
                self.ctx.rectangle(x_pos, y_pos, bar_width, bar_height)
                self.ctx.stroke()
                
                # Draw percentage text at bottom
                pct = (count / total_cells * 100) if total_cells > 0 else 0
                self.ctx.select_font_face("monospace", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                self.ctx.set_font_size(10)
                self.ctx.set_source_rgba(1, 1, 1, 0.9)
                
                text = f"{pct:.0f}%"
                text_extents = self.ctx.text_extents(text)
                text_x = x_pos + (bar_width - text_extents.width) / 2
                text_y = y_start + chart_height - 5
                self.ctx.move_to(text_x, text_y)
                self.ctx.show_text(text)
    
    def get_buffer(self):
        """Get the raw pixel buffer.
        
        Returns:
            bytes-like object containing ARGB32 pixel data
        """
        self.surface.flush()
        return self.surface.get_data()
