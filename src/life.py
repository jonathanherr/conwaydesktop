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
    
    def __init__(self, rows, cols, density=0.35, seed=None, toroidal=True, history=128):
        """Initialize Game of Life.
        
        Args:
            rows: Number of rows in grid
            cols: Number of columns in grid
            density: Initial population density (0.0-1.0)
            seed: Random seed for reproducibility
            toroidal: If True, wrap edges (toroidal topology)
            history: Number of states to track for oscillation detection
        """
        self.rows = rows
        self.cols = cols
        self.rng = np.random.default_rng(seed)
        self.toroidal = toroidal
        self.grid = (self.rng.random((rows, cols)) < density).astype(np.uint8)
        self.hash_hist = deque(maxlen=history)
        self.hash_set = set()
        self.generation = 0
        
        # Enhanced stagnation tracking
        now = time.monotonic()
        self.last_change = now  # Backwards compatibility
        self.last_unique_time = now
        self.last_alive_change = now
        self.last_alive_count = int(self.grid.sum())
        
        logger.info(f"Initialized Life: {rows}x{cols}, density={density}, toroidal={toroidal}")
    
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
        g = self.grid
        
        # Count neighbors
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
    
    def randomize(self, density=0.35):
        """Randomize the grid with new initial state.
        
        Args:
            density: Population density for new state
        """
        self.grid = (self.rng.random((self.rows, self.cols)) < density).astype(np.uint8)
        self.hash_hist.clear()
        self.hash_set.clear()
        self.last_change = time.monotonic()
        self.generation = 0
        logger.info(f"Randomized grid with density={density}")
