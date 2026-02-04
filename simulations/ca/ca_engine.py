import pygame
import pygame_gui
import numpy as np
import random
from core.simulation_base import SimulationBase

class CAEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        self.manager = manager
        
        # Grid resolution
        self.res = 4
        self.cols = width // self.res
        self.rows = height // self.res
        
        self.grid = np.random.random((self.cols, self.rows)) * 0.2
        self.next_grid = np.zeros_like(self.grid)
        
        self.params = {
            "Birth Low": 0.25,
            "Birth High": 0.45,
            "Stay Low": 0.20,
            "Stay High": 0.60,
            "Speed": 0.1,
            "Motion Blur": 0.1
        }
        
        # High Fidelity Rendering
        self.output_surf = pygame.Surface((width, height), pygame.SRCALPHA)

    def update(self, dt):
        if self.paused:
            return

        # Calculate neighbor sums using numpy roll for speed
        # This is a 3x3 average neighborhood
        neighborhood = np.zeros_like(self.grid)
        for i in range(-1, 2):
            for j in range(-1, 2):
                if i == 0 and j == 0: continue
                neighborhood += np.roll(np.roll(self.grid, i, axis=0), j, axis=1)
        
        neighborhood /= 8.0
        
        # Continuous rules
        # Growth function: 1 if neighbor in birth range, etc.
        # But we'll use a smoother transition
        grow = np.logical_and(neighborhood >= self.params["Birth Low"], 
                              neighborhood <= self.params["Birth High"]).astype(float)
        stay = np.logical_and(neighborhood >= self.params["Stay Low"], 
                              neighborhood <= self.params["Stay High"]).astype(float)
        
        # Update toward the target state
        target = np.clip(grow + stay * self.grid, 0, 1)
        self.grid += (target - self.grid) * self.params["Speed"]
        
        # Optional: Add small amount of noise or decay
        self.grid *= 0.999

    def draw(self):
        # 1. Update Persistence (Dreamy Look)
        # We'll use the output_surf to accumulate trails
        pixels = (self.grid * 255).astype(np.uint8)
        # Bio-luminescent color mapping
        r = (pixels * 0.3).astype(np.uint8)
        g = (pixels * 0.9).astype(np.uint8)
        b = pixels
        
        surf = pygame.Surface((self.cols, self.rows))
        pygame.surfarray.blit_array(surf, np.stack([r, g, b], axis=-1))
        scaled_current = pygame.transform.scale(surf, (self.width, self.height))
        
        # Motion Blur accumulation
        blur_alpha = int(255 * (1.0 - self.params["Motion Blur"]))
        fade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        fade.fill((0, 0, 0, blur_alpha))
        self.output_surf.blit(fade, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        
        # Blend current frame
        self.output_surf.blit(scaled_current, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        
        self.screen.blit(self.output_surf, (0, 0))
        
        # Global Research Overlays
        super().draw()

    def reset(self):
        self.grid = np.random.random((self.cols, self.rows)) * 0.3
        # Add some "seeds"
        for _ in range(10):
            cx, cy = random.randint(0, self.cols-1), random.randint(0, self.rows-1)
            self.grid[cx-2:cx+3, cy-2:cy+3] = 1.0

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB
        ui_base.add_section_header("Genetic Rules", tab="CONTROL")
        ui_base.add_button("Randomize Seed", object_id="#random_seed", tab="CONTROL")
        self.slider_speed = ui_base.add_slider("Growth Speed", 0.01, 1.0, self.params["Speed"], tab="CONTROL")
        
        # 2. ANALYSIS TAB
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Visual Presence", tab="ANALYSIS")
        self.slider_blur = ui_base.add_slider("Motion Blur", 0.0, 0.9, self.params["Motion Blur"], tab="ANALYSIS")
        ui_base.add_label("LEFT-CLICK: Paint Cells", tab="ANALYSIS")

    def sync_params(self):
        self.params["Speed"] = self.slider_speed.get_current_value()
        self.params["Motion Blur"] = self.slider_blur.get_current_value()

    def inspect_at(self, pos):
        # Query grid
        gx, gy = int(pos[0] // self.res), int(pos[1] // self.res)
        if 0 <= gx < self.cols and 0 <= gy < self.rows:
            return {
                "Value": f"{self.grid[gx, gy]:.4f}",
                "Grid": f"{gx}, {gy}"
            }
        return None

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN or event.type == pygame.MOUSEMOTION:
            if pygame.mouse.get_pressed()[0]: # Left click
                gx, gy = int(event.pos[0] // self.res), int(event.pos[1] // self.res)
                if 0 <= gx < self.cols and 0 <= gy < self.rows:
                    self.grid[max(0, gx-1):gx+2, max(0, gy-1):gy+2] = 1.0

        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element.most_specific_combined_id == "#random_seed":
                self.reset()

    def save_state(self):
        state = super().save_state()
        state["grid"] = self._to_json_safe(self.grid)
        return state

    def load_state(self, state):
        super().load_state(state)
        if "grid" in state:
            self.grid = np.array(state["grid"])
