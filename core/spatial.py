import numpy as np

class SpatialGrid:
    def __init__(self, width, height, cell_size):
        self.width = width
        self.height = height
        self.cell_size = cell_size
        self.cols = int(np.ceil(width / cell_size))
        self.rows = int(np.ceil(height / cell_size))
        self.grid = {}

    def _get_cell_coords(self, pos):
        x, y = pos
        return int(x // self.cell_size), int(y // self.cell_size)

    def clear(self):
        self.grid = {}

    def insert(self, entity_id, pos):
        cell = self._get_cell_coords(pos)
        if cell not in self.grid:
            self.grid[cell] = []
        self.grid[cell].append(entity_id)

    def get_neighbors(self, pos, radius):
        cx, cy = self._get_cell_coords(pos)
        r_cells = int(np.ceil(radius / self.cell_size))
        
        neighbors = []
        for nx in range(cx - r_cells, cx + r_cells + 1):
            for ny in range(cy - r_cells, cy + r_cells + 1):
                if (nx, ny) in self.grid:
                    neighbors.extend(self.grid[(nx, ny)])
        return neighbors

    def get_all_counts(self):
        """Return a list of entity counts in all occupied cells."""
        return [len(v) for v in self.grid.values()]
