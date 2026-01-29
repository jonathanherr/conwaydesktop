"""Conway's Game of Life engine with stability detection."""
import time
import hashlib
import logging
import numpy as np
from collections import deque

logger = logging.getLogger(__name__)

# 8 neighbor offsets
NEIGHBORS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


class Life:
    """Conway's Game of Life with oscillation/static detection."""
    
    def __init__(self, rows, cols, density=0.35, seed=None, toroidal=True, history=128, two_color=False, interaction_prob=0.05, generations_mode=False):
        """Initialize Game of Life.
        
        Args:
            rows: Number of rows in grid
            cols: Number of columns in grid
            density: Initial population density (0.0-1.0)
            seed: Random seed for reproducibility
            toroidal: If True, wrap edges (toroidal topology)
            history: Number of states to track for oscillation detection
            two_color: If True, run two independent simulations (green and red)
            interaction_prob: Probability of interaction between lone red and green cells
            generations_mode: If True, colors mix to create new colors over time
        """
        self.rows = rows
        self.cols = cols
        self.rng = np.random.default_rng(seed)
        self.toroidal = toroidal
        self.two_color = two_color
        self.interaction_prob = interaction_prob
        self.generations_mode = generations_mode
        
        # Initialize color palette for generations mode
        # Color ID 0 = dead/empty, 1+ = alive with specific color
        if generations_mode:
            # Start with 3 primary colors: red, green, blue
            self.color_palette = [
                (0.0, 0.0, 0.0, 0.0),  # Color 0: empty (transparent)
                (1.0, 0.0, 0.0, 1.0),  # Color 1: red
                (0.0, 1.0, 0.0, 1.0),  # Color 2: green
                (0.0, 0.0, 1.0, 1.0),  # Color 3: blue
            ]
            self.color_counts = {1: 0, 2: 0, 3: 0}  # Track count per color ID
            # Grid stores color IDs (0=dead, 1+=alive with color)
            self.grid = np.zeros((rows, cols), dtype=np.uint16)
            # Randomly assign starting colors
            alive_mask = self.rng.random((rows, cols)) < density
            color_ids = self.rng.integers(1, 4, size=(rows, cols))  # 1, 2, or 3
            self.grid[alive_mask] = color_ids[alive_mask]
            # Count initial colors
            for color_id in range(1, 4):
                self.color_counts[color_id] = int(np.sum(self.grid == color_id))
            self.grid_red = None
        elif two_color:
            # Two-color mode
            self.color_palette = None
            self.color_counts = None
            self.grid = (self.rng.random((rows, cols)) < density).astype(np.uint8)
            self.grid_red = (self.rng.random((rows, cols)) < density).astype(np.uint8)
            # Ensure no overlap between grids
            overlap = self.grid & self.grid_red
            self.grid = self.grid & ~overlap
        else:
            # Single color mode
            self.color_palette = None
            self.color_counts = None
            self.grid = (self.rng.random((rows, cols)) < density).astype(np.uint8)
            self.grid_red = None
        
        self.hash_hist = deque(maxlen=history)
        self.hash_set = set()
        self.generation = 0
        
        # Enhanced stagnation tracking
        now = time.monotonic()
        self.last_change = now  # Backwards compatibility
        self.last_unique_time = now
        self.last_alive_change = now
        self.last_alive_count = int(self.grid.sum())
        
        # Track red cell count for two-color mode
        self.last_alive_count_red = int(self.grid_red.sum()) if two_color else 0
        
        logger.info(f"Initialized Life: {rows}x{cols}, density={density}, toroidal={toroidal}, two_color={two_color}, generations_mode={generations_mode}")
    
    def _hash(self, g):
        """Compute hash of grid state.
        
        Args:
            g: Grid array
            
        Returns:
            Hash digest bytes
        """
        return hashlib.blake2b(g.tobytes(), digest_size=16).digest()
    
    def step(self):
        """Advance one generation.
        
        Returns:
            Tuple of (changed, stable) where:
                changed: True if grid changed from previous state
                stable: True if grid is in a repeating pattern or static
        """
        if self.generations_mode:
            return self._step_generations()
        elif self.two_color:
            return self._step_two_color()
        else:
            return self._step_single_color()
    
    def _count_neighbors(self, g):
        """Count neighbors for a grid.
        
        Args:
            g: Grid to count neighbors for
            
        Returns:
            Array of neighbor counts
        """
        if self.toroidal:
            # Use rolling for toroidal (wrap-around) topology
            n = sum(np.roll(np.roll(g, dy, axis=0), dx, axis=1) for dy, dx in NEIGHBORS)
        else:
            # Bounded edges (no wrap-around)
            n = np.zeros_like(g, dtype=np.uint8)
            for dy, dx in NEIGHBORS:
                # Compute valid slice ranges
                y_start = max(0, -dy)
                y_end = min(self.rows, self.rows - dy)
                x_start = max(0, -dx)
                x_end = min(self.cols, self.cols - dx)
                
                ny_start = max(0, dy)
                ny_end = min(self.rows, self.rows + dy)
                nx_start = max(0, dx)
                nx_end = min(self.cols, self.cols + dx)
                
                n[ny_start:ny_end, nx_start:nx_end] += g[y_start:y_end, x_start:x_end]
        return n
    
    def _step_single_color(self):
        """Step for single-color mode."""
        g = self.grid
        n = self._count_neighbors(g)
        
        # Apply Conway's rules
        # Survive: alive with 2 or 3 neighbors
        # Born: dead with exactly 3 neighbors
        survive = (g == 1) & ((n == 2) | (n == 3))
        born = (g == 0) & (n == 3)
        new_g = (survive | born).astype(np.uint8)
        
        # Check if grid changed
        changed = not np.array_equal(new_g, g)
        alive = int(new_g.sum())
        
        # Compute hash for oscillation detection (on NEW state)
        h = self._hash(new_g)
        repeated = h in self.hash_set
        stable = (not changed) or repeated
        
        now = time.monotonic()
        
        # Track alive count changes
        if alive != self.last_alive_count:
            self.last_alive_count = alive
            self.last_alive_change = now
        
        # Track unique state changes (not just any change, but novel patterns)
        if changed and not repeated:
            self.last_unique_time = now
        
        # Update grid and generation
        self.grid = new_g
        self.generation += 1
        
        # Add hash to history AFTER checking membership
        self.hash_hist.append(h)
        # Rebuild set from deque to prevent unbounded growth
        if len(self.hash_hist) == self.hash_hist.maxlen:
            self.hash_set = set(self.hash_hist)
        else:
            self.hash_set.add(h)
        
        # Keep backwards compatibility
        self.last_change = self.last_unique_time
        
        return changed, stable
    
    def _mix_colors(self, color_id1, color_id2):
        """Mix two colors to create a new color.
        
        Args:
            color_id1: First color ID
            color_id2: Second color ID
            
        Returns:
            Color ID of mixed color
        """
        if color_id1 == color_id2:
            return color_id1
        
        # Get RGBA values
        r1, g1, b1, a1 = self.color_palette[color_id1]
        r2, g2, b2, a2 = self.color_palette[color_id2]
        
        # Average RGB values
        new_r = (r1 + r2) / 2.0
        new_g = (g1 + g2) / 2.0
        new_b = (b1 + b2) / 2.0
        new_a = max(a1, a2)  # Keep max alpha
        
        new_color = (new_r, new_g, new_b, new_a)
        
        # Check if this color already exists
        for i, color in enumerate(self.color_palette):
            if i == 0:  # Skip empty color
                continue
            # Check if colors are close enough (within threshold)
            dr = abs(color[0] - new_r)
            dg = abs(color[1] - new_g)
            db = abs(color[2] - new_b)
            if dr < 0.01 and dg < 0.01 and db < 0.01:
                return i
        
        # Add new color to palette
        self.color_palette.append(new_color)
        new_id = len(self.color_palette) - 1
        self.color_counts[new_id] = 0
        return new_id
    
    def _step_generations(self):
        """Step for generations mode with color mixing."""
        g = self.grid
        
        # Count neighbors by color ID
        # For each cell, we need to know total neighbor count and their colors
        neighbor_counts = np.zeros_like(g, dtype=np.uint8)
        
        # Count total neighbors (any alive cell)
        for dy, dx in NEIGHBORS:
            if self.toroidal:
                neighbor_counts += (np.roll(np.roll(g, dy, axis=0), dx, axis=1) > 0).astype(np.uint8)
            else:
                y_start = max(0, -dy)
                y_end = min(self.rows, self.rows - dy)
                x_start = max(0, -dx)
                x_end = min(self.cols, self.cols - dx)
                
                ny_start = max(0, dy)
                ny_end = min(self.rows, self.rows + dy)
                nx_start = max(0, dx)
                nx_end = min(self.cols, self.cols + dx)
                
                neighbor_counts[ny_start:ny_end, nx_start:nx_end] += (g[y_start:y_end, x_start:x_end] > 0).astype(np.uint8)
        
        new_g = np.zeros_like(g)
        
        # Apply Conway's rules with color mixing
        for y in range(self.rows):
            for x in range(self.cols):
                n_count = neighbor_counts[y, x]
                current_color = g[y, x]
                
                # Rule: survive with 2-3 neighbors, born with exactly 3
                if current_color > 0:
                    # Alive cell
                    if n_count == 2 or n_count == 3:
                        new_g[y, x] = current_color  # Survive with same color
                else:
                    # Dead cell
                    if n_count == 3:
                        # Born - determine color from neighbors
                        neighbor_colors = []
                        for dy, dx in NEIGHBORS:
                            ny = (y + dy) % self.rows if self.toroidal else y + dy
                            nx = (x + dx) % self.cols if self.toroidal else x + dx
                            if 0 <= ny < self.rows and 0 <= nx < self.cols:
                                nc = g[ny, nx]
                                if nc > 0:
                                    neighbor_colors.append(nc)
                        
                        if neighbor_colors:
                            # Pick the most common color, or mix if tie
                            unique, counts = np.unique(neighbor_colors, return_counts=True)
                            max_count = counts.max()
                            most_common = unique[counts == max_count]
                            
                            if len(most_common) == 1:
                                new_g[y, x] = most_common[0]
                            else:
                                # Mix two most common colors
                                new_g[y, x] = self._mix_colors(most_common[0], most_common[1])
        
        # Check if grid changed
        changed = not np.array_equal(new_g, g)
        
        # Update color counts
        self.color_counts.clear()
        for color_id in range(1, len(self.color_palette)):
            count = int(np.sum(new_g == color_id))
            if count > 0:
                self.color_counts[color_id] = count
        
        alive = int(np.sum(new_g > 0))
        
        # Compute hash for oscillation detection
        h = self._hash(new_g)
        repeated = h in self.hash_set
        stable = (not changed) or repeated
        
        now = time.monotonic()
        
        # Track alive count changes
        if alive != self.last_alive_count:
            self.last_alive_count = alive
            self.last_alive_change = now
        
        # Track unique state changes
        if changed and not repeated:
            self.last_unique_time = now
        
        # Update grid and generation
        self.grid = new_g
        self.generation += 1
        
        # Add hash to history
        self.hash_hist.append(h)
        if len(self.hash_hist) == self.hash_hist.maxlen:
            self.hash_set = set(self.hash_hist)
        else:
            self.hash_set.add(h)
        
        # Keep backwards compatibility
        self.last_change = self.last_unique_time
        
        return changed, stable
    
    def _step_two_color(self):
        """Step for two-color mode with interaction."""
        g_green = self.grid
        g_red = self.grid_red
        
        # Count neighbors for each color (only count same-color neighbors)
        n_green = self._count_neighbors(g_green)
        n_red = self._count_neighbors(g_red)
        
        # Apply Conway's rules for each color independently
        # Green cells
        survive_green = (g_green == 1) & ((n_green == 2) | (n_green == 3))
        born_green = (g_green == 0) & (g_red == 0) & (n_green == 3)
        new_g_green = (survive_green | born_green).astype(np.uint8)
        
        # Red cells
        survive_red = (g_red == 1) & ((n_red == 2) | (n_red == 3))
        born_red = (g_red == 0) & (g_green == 0) & (n_red == 3)
        new_g_red = (survive_red | born_red).astype(np.uint8)
        
        # Interaction: lone green next to lone red can spawn new cell
        # A cell is "lone" if it has exactly 0 neighbors of its color
        lone_green = (g_green == 1) & (n_green == 0)
        lone_red = (g_red == 1) & (n_red == 0)
        
        # Count adjacent opposite-color cells for lone cells
        if self.toroidal:
            adj_red_to_green = sum(np.roll(np.roll(lone_red, dy, axis=0), dx, axis=1) for dy, dx in NEIGHBORS)
            adj_green_to_red = sum(np.roll(np.roll(lone_green, dy, axis=0), dx, axis=1) for dy, dx in NEIGHBORS)
        else:
            adj_red_to_green = np.zeros_like(g_green, dtype=np.uint8)
            adj_green_to_red = np.zeros_like(g_red, dtype=np.uint8)
            for dy, dx in NEIGHBORS:
                y_start = max(0, -dy)
                y_end = min(self.rows, self.rows - dy)
                x_start = max(0, -dx)
                x_end = min(self.cols, self.cols - dx)
                
                ny_start = max(0, dy)
                ny_end = min(self.rows, self.rows + dy)
                nx_start = max(0, dx)
                nx_end = min(self.cols, self.cols + dx)
                
                adj_red_to_green[ny_start:ny_end, nx_start:nx_end] += lone_red[y_start:y_end, x_start:x_end]
                adj_green_to_red[ny_start:ny_end, nx_start:nx_end] += lone_green[y_start:y_end, x_start:x_end]
        
        # Find empty cells adjacent to both a lone green and lone red
        interaction_sites = (new_g_green == 0) & (new_g_red == 0) & (adj_red_to_green > 0) & (adj_green_to_red > 0)
        
        # Randomly spawn cells at interaction sites
        if interaction_sites.any():
            interaction_mask = interaction_sites & (self.rng.random((self.rows, self.cols)) < self.interaction_prob)
            # Randomly choose color for spawned cells (50/50)
            color_choice = self.rng.random((self.rows, self.cols)) < 0.5
            spawn_green = interaction_mask & color_choice
            spawn_red = interaction_mask & ~color_choice
            
            new_g_green = new_g_green | spawn_green.astype(np.uint8)
            new_g_red = new_g_red | spawn_red.astype(np.uint8)
        
        # Check if grids changed
        changed_green = not np.array_equal(new_g_green, g_green)
        changed_red = not np.array_equal(new_g_red, g_red)
        changed = changed_green or changed_red
        
        alive_green = int(new_g_green.sum())
        alive_red = int(new_g_red.sum())
        
        # Compute combined hash for oscillation detection
        h = self._hash(np.stack([new_g_green, new_g_red]))
        repeated = h in self.hash_set
        stable = (not changed) or repeated
        
        now = time.monotonic()
        
        # Track alive count changes
        if alive_green != self.last_alive_count or alive_red != self.last_alive_count_red:
            self.last_alive_count = alive_green
            self.last_alive_count_red = alive_red
            self.last_alive_change = now
        
        # Track unique state changes
        if changed and not repeated:
            self.last_unique_time = now
        
        # Update grids and generation
        self.grid = new_g_green
        self.grid_red = new_g_red
        self.generation += 1
        
        # Add hash to history
        self.hash_hist.append(h)
        if len(self.hash_hist) == self.hash_hist.maxlen:
            self.hash_set = set(self.hash_hist)
        else:
            self.hash_set.add(h)
        
        # Keep backwards compatibility
        self.last_change = self.last_unique_time
        
        return changed, stable
    
    def randomize(self, density=0.35):
        """Randomize the grid with new initial state.
        
        Args:
            density: Population density for new state
        """
        if self.generations_mode:
            # Reset to primary colors
            self.grid = np.zeros((self.rows, self.cols), dtype=np.uint16)
            alive_mask = self.rng.random((self.rows, self.cols)) < density
            color_ids = self.rng.integers(1, 4, size=(self.rows, self.cols))
            self.grid[alive_mask] = color_ids[alive_mask]
            # Reset color counts
            self.color_counts.clear()
            for color_id in range(1, 4):
                self.color_counts[color_id] = int(np.sum(self.grid == color_id))
            # Reset palette to just primary colors
            self.color_palette = [
                (0.0, 0.0, 0.0, 0.0),
                (1.0, 0.0, 0.0, 1.0),
                (0.0, 1.0, 0.0, 1.0),
                (0.0, 0.0, 1.0, 1.0),
            ]
        elif self.two_color:
            self.grid = (self.rng.random((self.rows, self.cols)) < density).astype(np.uint8)
            self.grid_red = (self.rng.random((self.rows, self.cols)) < density).astype(np.uint8)
            # Ensure no overlap
            overlap = self.grid & self.grid_red
            self.grid = self.grid & ~overlap
            self.last_alive_count_red = int(self.grid_red.sum())
        else:
            self.grid = (self.rng.random((self.rows, self.cols)) < density).astype(np.uint8)
        
        self.hash_hist.clear()
        self.hash_set.clear()
        self.last_change = time.monotonic()
        self.last_unique_time = time.monotonic()
        self.last_alive_change = time.monotonic()
        self.last_alive_count = int(np.sum(self.grid > 0) if self.generations_mode else self.grid.sum())
        self.generation = 0
        logger.info(f"Randomized grid with density={density}")
