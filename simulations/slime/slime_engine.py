import pygame
import numpy as np
import random
from core.simulation_base import SimulationBase
from core.math_utils import limit_vector

class SlimeAgent:
    def __init__(self, x, y, angle):
        self.pos = np.array([float(x), float(y)])
        self.angle = angle
        # 1.0 (old) -> ~60-100 (new) pixels/sec
        self.speed = 100.0

    def update(self, width, height, dt=1.0):
        self.pos[0] += np.cos(self.angle) * self.speed * dt
        self.pos[1] += np.sin(self.angle) * self.speed * dt
        
        # Bounce/Wrap
        if self.pos[0] < 0 or self.pos[0] >= width:
            self.angle = np.pi - self.angle
            self.pos[0] = np.clip(self.pos[0], 0, width - 1)
        if self.pos[1] < 0 or self.pos[1] >= height:
            self.angle = -self.angle
            self.pos[1] = np.clip(self.pos[1], 0, height - 1)

class SlimeEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        self.manager = manager
        
        self.trail_map = np.zeros((width, height))
        self.nutrient_map = np.zeros((width, height))
        
        self.agents = [
            SlimeAgent(
                random.uniform(0, width), 
                random.uniform(0, height), 
                random.uniform(0, 2 * np.pi)
            ) for _ in range(2000)
        ]
        
        self.params = {
            "Sensor Angle": 0.4,
            "Sensor Dist": 15,
            "Turn Speed": 0.2,
            "Decay Rate": 0.95,
            "Diffusion Rate": 0.1,
            "Nutrient Attraction": 1.0
        }

    def update(self, dt):
        if self.paused:
            return

        # 1. Agents behavior
        sensor_angle = self.params["Sensor Angle"]
        sensor_dist = self.params["Sensor Dist"]
        turn_speed = self.params["Turn Speed"]

        for agent in self.agents:
            # Sense trails and nutrients
            v1 = self._get_sensor_val(agent, 0, sensor_dist)
            v2 = self._get_sensor_val(agent, sensor_angle, sensor_dist)
            v3 = self._get_sensor_val(agent, -sensor_angle, sensor_dist)

            if v1 > v2 and v1 > v3:
                pass 
            elif v1 < v2 and v1 < v3:
                agent.angle += (random.random() - 0.5) * 2 * turn_speed
            elif v2 > v3:
                agent.angle += turn_speed
            elif v3 > v2:
                agent.angle -= turn_speed
            
            # Additional Nutrient Attraction
            nx = int(agent.pos[0])
            ny = int(agent.pos[1])
            if 0 <= nx < self.width and 0 <= ny < self.height:
                # Seek gradients in nutrient map could be complex, for now just increase speed or bias
                if self.nutrient_map[nx, ny] > 0.1:
                    agent.speed = 150.0
                else:
                    agent.speed = 100.0

            agent.update(self.width, self.height, dt)
            
            # Deposit
            x, y = int(agent.pos[0]), int(agent.pos[1])
            self.trail_map[x, y] = 1.0

        # 2. Map Processing (Fidelity: Diffusion)
        self.trail_map *= self.params["Decay Rate"]
        
        # Simple 4-neighbor diffusion for scientific fidelity
        diff = self.params["Diffusion Rate"]
        # Use roll for vectorized neighbor average
        avg = (np.roll(self.trail_map, 1, 0) + np.roll(self.trail_map, -1, 0) + 
               np.roll(self.trail_map, 1, 1) + np.roll(self.trail_map, -1, 1)) / 4.0
        self.trail_map = (1 - diff) * self.trail_map + diff * avg

    def _get_sensor_val(self, agent, angle_offset, dist):
        sa = agent.angle + angle_offset
        sx = int(agent.pos[0] + np.cos(sa) * dist)
        sy = int(agent.pos[1] + np.sin(sa) * dist)
        
        if 0 <= sx < self.width and 0 <= sy < self.height:
            # Combined value of trail and nutrients
            return self.trail_map[sx, sy] + self.nutrient_map[sx, sy] * self.params["Nutrient Attraction"]
        return -1

    def draw(self):
        # High Fidelity Rendering: Glow/Bloom
        pixels = np.clip((self.trail_map + self.nutrient_map * 0.4) * 255, 0, 255).astype(np.uint8)
        
        # Color mapping for a "research bio-luminescence" look
        r = (pixels * 0.2).astype(np.uint8)
        g = pixels
        b = (pixels * 0.6).astype(np.uint8)
        rgb_pixels = np.stack([r, g, b], axis=-1)
        
        trail_surf = pygame.Surface((self.width, self.height))
        pygame.surfarray.blit_array(trail_surf, rgb_pixels)
        
        # Additive blend for glow feel
        self.screen.blit(trail_surf, (0, 0))
        
        # Global Research Overlays
        super().draw()

    def reset(self):
        self.trail_map.fill(0)
        self.nutrient_map.fill(0)
        for agent in self.agents:
            agent.pos = np.array([float(random.uniform(0, self.width)), float(random.uniform(0, self.height))])

    def inspect_at(self, pos):
        # Query maps
        x, y = int(pos[0]), int(pos[1])
        data = {}
        if 0 <= x < self.width and 0 <= y < self.height:
            data["TRAIL"] = f"{self.trail_map[x, y]:.2f}"
            data["NUTRIENT"] = f"{self.nutrient_map[x, y]:.2f}"
            
        # Check for nearby agents
        for agent in self.agents:
            if np.linalg.norm(agent.pos - np.array(pos)) < 10:
                data["AGENT_ANGLE"] = f"{agent.angle:.2f}"
                data["AGENT_SPEED"] = f"{agent.speed:.2f}"
                break
        return data if data else None

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3: # Right click
            # Add nutrients
            mx, my = event.pos
            rad = 30
            for i in range(-rad, rad):
                for j in range(-rad, rad):
                    if i*i + j*j < rad*rad:
                        px, py = mx + i, my + j
                        if 0 <= px < self.width and 0 <= py < self.height:
                            self.nutrient_map[px, py] = 1.0

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB
        ui_base.add_section_header("Sensory Logic", tab="CONTROL")
        self.slider_angle = ui_base.add_slider("Sensor Angle", 0.1, 1.5, self.params["Sensor Angle"], tab="CONTROL")
        self.slider_dist = ui_base.add_slider("Sensor Dist", 5, 50, self.params["Sensor Dist"], tab="CONTROL")
        self.slider_speed = ui_base.add_slider("Turn Speed", 0.05, 0.5, self.params["Turn Speed"], tab="CONTROL")
        
        # 2. ANALYSIS TAB
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Physical Model", tab="ANALYSIS")
        self.slider_decay = ui_base.add_slider("Decay Rate", 0.8, 1.0, self.params["Decay Rate"], tab="ANALYSIS")
        self.slider_diff = ui_base.add_slider("Diffusion", 0.0, 0.5, self.params["Diffusion Rate"], tab="ANALYSIS")
        self.slider_attr = ui_base.add_slider("Nutrient Magn", 0.0, 5.0, self.params["Nutrient Attraction"], tab="ANALYSIS")
        ui_base.add_label("RIGHT-CLICK: Drop Nutrients", tab="ANALYSIS")

    def sync_params(self):
        self.params["Sensor Angle"] = self.slider_angle.get_current_value()
        self.params["Sensor Dist"] = self.slider_dist.get_current_value()
        self.params["Turn Speed"] = self.slider_speed.get_current_value()
        self.params["Decay Rate"] = self.slider_decay.get_current_value()
        self.params["Diffusion Rate"] = self.slider_diff.get_current_value()
        self.params["Nutrient Attraction"] = self.slider_attr.get_current_value()

    def save_state(self):
        state = super().save_state()
        state["nutrient_map"] = self._to_json_safe(self.nutrient_map)
        return state

    def load_state(self, state):
        super().load_state(state)
        if "nutrient_map" in state:
            self.nutrient_map = np.array(state["nutrient_map"])
