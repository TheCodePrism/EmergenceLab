import pygame
import numpy as np
from abc import ABC, abstractmethod

class SimulationBase(ABC):
    def __init__(self, screen, width, height):
        self.screen = screen
        self.width = width
        self.height = height
        self.paused = True
        self.params = {}
        
        # High-End Laboratory Surfaces
        self.overlay_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        self._init_overlays()

    def _init_overlays(self):
        """Create static technical overlays to save performance."""
        self.overlay_surf.fill((0, 0, 0, 0))
        
        # 1. Technical Grid
        grid_color = (0, 255, 200, 15) # Subtle teal grid
        spacing = 40
        for x in range(0, self.width, spacing):
            pygame.draw.line(self.overlay_surf, grid_color, (x, 0), (x, self.height), 1)
        for y in range(0, self.height, spacing):
            pygame.draw.line(self.overlay_surf, grid_color, (0, y), (self.width, y), 1)
            
        # 2. Subtle Vignette (Optimized to fewer steps)
        vignette = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        steps = 20
        for i in range(steps):
            thickness = 4 # i * 4 = 80px total vignette depth
            alpha = int(70 * (i / steps)**1.5)
            pygame.draw.rect(vignette, (0, 5, 10, alpha), 
                            pygame.Rect(i*thickness, i*thickness, 
                                      self.width - 2*i*thickness, self.height - 2*i*thickness), thickness)
        self.overlay_surf.blit(vignette, (0, 0))

    def set_param(self, name, value):
        self.params[name] = value

    def toggle_pause(self):
        self.paused = not self.paused
        return self.paused

    @abstractmethod
    def update(self, dt):
        pass

    @abstractmethod
    def draw(self):
        """Subclasses should call super().draw() to render laboratory overlays."""
        self.screen.blit(self.overlay_surf, (0, 0))

    @abstractmethod
    def reset(self):
        pass

    def inspect_at(self, pos):
        """Query entities at a given screen position. Returns a list of strings or None."""
        return None

    def save_state(self):
        """Return a dictionary representing the current simulation state."""
        return {"params": self.params}

    def load_state(self, state):
        """Load the simulation state from a dictionary."""
        self.params.update(state.get("params", {}))

    def _to_json_safe(self, data):
        """Recursively convert NumPy arrays to lists for JSON serialization."""
        if isinstance(data, np.ndarray):
            return data.tolist()
        if isinstance(data, dict):
            return {k: self._to_json_safe(v) for k, v in data.items()}
        if isinstance(data, list):
            return [self._to_json_safe(v) for v in data]
        return data

    def _from_json_safe(self, data):
        """Recursively convert lists to NumPy arrays where appropriate (heuristic-based or targeted)."""
        # Targeted conversion is usually better in subclasses.
        return data
