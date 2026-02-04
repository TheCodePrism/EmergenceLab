import pygame
import collections

class Telemetry:
    def __init__(self, max_points=100):
        self.data = collections.defaultdict(lambda: collections.deque(maxlen=max_points))
        self.max_points = max_points
        self.colors = {}
        self.font = pygame.font.SysFont("Arial", 12)

    def log(self, key, value, color=(255, 255, 255)):
        self.data[key].append(value)
        if key not in self.colors:
            self.colors[key] = color

    def draw(self, screen, x, y, width, height):
        # Draw semi-transparent research-grade background
        bg_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        bg_surf.fill((10, 20, 30, 180))
        screen.blit(bg_surf, (x, y))
        
        # Scanlines effect
        for line_y in range(y, y + height, 2):
            pygame.draw.line(screen, (0, 0, 0, 40), (x, line_y), (x + width, line_y))
            
        pygame.draw.rect(screen, (0, 255, 200, 100), (x, y, width, height), 1)

        if not self.data:
            return

        # Draw graphs
        for key, values in self.data.items():
            if len(values) < 2:
                continue

            color = self.colors.get(key, (255, 255, 255))
            points = []
            
            # Simple normalization for display
            max_val = max(values) if max(values) != 0 else 1.0
            min_val = min(values)
            val_range = max_val - min_val if max_val != min_val else 1.0

            for i, val in enumerate(values):
                px = x + (i / (self.max_points - 1)) * width
                # Invert Y for screen coordinates
                py = y + height - ((val - min_val) / val_range) * height
                points.append((px, py))

            if len(points) >= 2:
                pygame.draw.lines(screen, color, False, points, 2)
                
            # Draw label for the latest value
            label = self.font.render(f"{key}: {values[-1]:.2f}", True, color)
            screen.blit(label, (x + 5, y + 5 + list(self.data.keys()).index(key) * 15))
