import pygame
import pygame.gfxdraw
import pygame_gui
import numpy as np
import random
from core.simulation_base import SimulationBase
from core.spatial import SpatialGrid
from core.math_utils import limit_vector

class Particle:
    def __init__(self, x, y, type_id, color):
        self.pos = np.array([float(x), float(y)])
        self.vel = np.zeros(2)
        self.acc = np.zeros(2)
        self.type_id = type_id
        self.color = color

    def apply_force(self, force):
        self.acc += force

    def update(self, width, height, friction, dt=1.0):
        self.vel += self.acc * dt
        self.vel *= friction # Friction is per frame in this model, but that's okay for now
        self.pos += self.vel * dt
        self.acc *= 0
        
        # Edge bounce
        if self.pos[0] < 0 or self.pos[0] >= width:
            self.vel[0] *= -1
            self.pos[0] = np.clip(self.pos[0], 0, width - 1)
        if self.pos[1] < 0 or self.pos[1] >= height:
            self.vel[1] *= -1
            self.pos[1] = np.clip(self.pos[1], 0, height - 1)

    def get_info(self):
        return {
            "Type": f"PT_{self.type_id}",
            "Vel": f"{np.linalg.norm(self.vel):.2f}",
            "Position": f"({self.pos[0]:.0f}, {self.pos[1]:.0f})"
        }

class ParticleLifeEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        self.manager = manager
        
        # High Fidelity Trails
        self.trail_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        
        # Types and attraction matrix
        self.num_types = 6
        self.colors = [
            (255, 50, 50),   # Red
            (50, 255, 50),   # Green
            (50, 50, 255),   # Blue
            (255, 255, 50),  # Yellow
            (255, 50, 255),  # Magenta
            (50, 255, 255)   # Cyan
        ]
        
        # Random initial matrix: values between -1 (repulsion) and 1 (attraction)
        self.matrix = np.random.uniform(-1, 1, (self.num_types, self.num_types))
        
        self.particles = []
        for i in range(500):
            p_type = random.randint(0, self.num_types - 1)
            self.particles.append(Particle(
                random.uniform(0, width),
                random.uniform(0, height),
                p_type,
                self.colors[p_type]
            ))
            
        self.grid = SpatialGrid(width, height, 80)
        self.params = {
            "Friction": 0.85,
            "Max Radius": 80.0,
            "Force Scale": 0.5,
            "Motion Blur": 0.4,
            "Attraction Multiplier": 1.0
        }

    def inspect_at(self, pos):
        for p in self.particles:
            if np.linalg.norm(p.pos - np.array(pos)) < 10:
                return p.get_info()
        return None

    def update(self, dt):
        if self.paused:
            return

        self.grid.clear()
        for i, p in enumerate(self.particles):
            self.grid.insert(i, p.pos)

        max_radius = self.params["Max Radius"]
        force_scale = self.params["Force Scale"]

        for i, p in enumerate(self.particles):
            neighbors = self.grid.get_neighbors(p.pos, max_radius)
            
            for idx in neighbors:
                if i == idx: continue
                other = self.particles[idx]
                
                diff = other.pos - p.pos
                dist = np.linalg.norm(diff)
                
                if 0 < dist < max_radius:
                    f_coeff = self.matrix[p.type_id, other.type_id]
                    # Smoother force curve: attraction-only beyond a certain point, repulsion when too close
                    if dist < max_radius * 0.2:
                        # Strong repulsion at very close range
                        force = (diff / dist) * -1.0 * (1 - dist / (max_radius * 0.2)) * 1.5
                    else:
                        force = (diff / dist) * f_coeff * (1 - abs(2 * dist - max_radius) / max_radius) * force_scale
                    p.apply_force(force)

            # High Fidelity Physics: Sub-stepping
            sub_steps = 4 
            dt_step = dt / sub_steps * 60.0 # Normalize to ~60fps baseline
            for _ in range(sub_steps):
                p.update(self.width, self.height, self.params["Friction"] ** (1.0/sub_steps), dt_step)

    def draw(self):
        # 1. Update Motion Blur
        trail_decay = int(255 * (1.0 - self.params["Motion Blur"]))
        fade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        fade.fill((0, 0, 0, trail_decay))
        self.trail_surf.blit(fade, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        
        # 2. Draw Particles to trail surface
        for p in self.particles:
            pos = p.pos.astype(int)
            pygame.gfxdraw.aacircle(self.trail_surf, pos[0], pos[1], 3, p.color)
            pygame.gfxdraw.filled_circle(self.trail_surf, pos[0], pos[1], 3, p.color)
            
        self.screen.blit(self.trail_surf, (0, 0))
        
        # Global Research Overlays
        super().draw()

    def inspect_at(self, pos):
        for p in self.particles:
            if np.linalg.norm(p.pos - np.array(pos)) < 15:
                return p.get_info()
        return None

    def reset(self):
        self.matrix = np.random.uniform(-1, 1, (self.num_types, self.num_types))
        for p in self.particles:
            p.pos = np.array([float(random.uniform(0, self.width)), float(random.uniform(0, self.height))])
            p.vel = np.zeros(2)

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB
        ui_base.add_section_header("Interaction Rules", tab="CONTROL")
        ui_base.add_button("Randomize Rules", object_id="#random_rules", tab="CONTROL")
        self.slider_attr = ui_base.add_slider("Pull/Push", -2.0, 2.0, self.params["Attraction Multiplier"], tab="CONTROL")
        self.slider_friction = ui_base.add_slider("Friction", 0.1, 0.99, self.params["Friction"], tab="CONTROL")
        
        # 2. ANALYSIS TAB
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Field Scaling", tab="ANALYSIS")
        self.slider_radius = ui_base.add_slider("Int Radius", 10, 200, self.params["Max Radius"], tab="ANALYSIS")
        self.slider_blur = ui_base.add_slider("Visual Persistence", 0.0, 0.95, self.params["Motion Blur"], tab="ANALYSIS")
        ui_base.add_label("Hover for Data Readout", tab="ANALYSIS")

    def sync_params(self):
        self.params["Attraction Multiplier"] = self.slider_attr.get_current_value()
        self.params["Friction"] = self.slider_friction.get_current_value()
        self.params["Max Radius"] = self.slider_radius.get_current_value()
        self.params["Motion Blur"] = self.slider_blur.get_current_value()

    def save_state(self):
        state = super().save_state()
        state["matrix"] = self._to_json_safe(self.matrix)
        return state

    def load_state(self, state):
        super().load_state(state)
        if "matrix" in state:
            self.matrix = np.array(state["matrix"])

    def handle_event(self, event):
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element.most_specific_combined_id == "#random_rules":
                self.matrix = np.random.uniform(-1, 1, (self.num_types, self.num_types))
                # Optional: Randomize other params
