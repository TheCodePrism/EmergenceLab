import pygame
import pygame.gfxdraw
import numpy as np
import random
from core.simulation_base import SimulationBase
from .ant_entities import Ant

class AntsEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        # Grid resolution
        self.res = 4
        self.cols = width // self.res
        self.rows = height // self.res

        # Pheromone grids per colony
        # Colony 0 trails
        self.food_trail_0 = np.zeros((self.cols, self.rows))
        self.home_trail_0 = np.zeros((self.cols, self.rows))
        # Colony 1 trails
        self.food_trail_1 = np.zeros((self.cols, self.rows))
        self.home_trail_1 = np.zeros((self.cols, self.rows))
        
        self.nests = [
            {"pos": np.array([float(width // 4), float(height // 2)]), "color": (200, 100, 50)},
            {"pos": np.array([float(3 * width // 4), float(height // 2)]), "color": (50, 100, 200)}
        ]
        
        # High-Fidelity Rendering
        self.ant_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        
        self.ants = []
        for i in range(2):
            for _ in range(100):
                self.ants.append(Ant(self.nests[i]["pos"][0], self.nests[i]["pos"][1], i))

        self.food_sources = [
            {"pos": np.array([width // 2, 100.0]), "radius": 30},
            {"pos": np.array([width // 2, height - 100.0]), "radius": 30}
        ]
        
        self.params = {
            "Evaporation Rate": 0.98,
            "Ant Speed": 120.0,
            "Sensor Distance": 20,
            "Sensor Angle": 0.5,
            "Motion Blur": 0.3
        }

    def update(self, dt):
        if self.paused:
            return

        # Evaporation
        self.food_trail_0 *= self.params["Evaporation Rate"]
        self.home_trail_0 *= self.params["Evaporation Rate"]
        self.food_trail_1 *= self.params["Evaporation Rate"]
        self.home_trail_1 *= self.params["Evaporation Rate"]

        for ant in self.ants:
            nest = self.nests[ant.colony_id]
            food_trail = self.food_trail_0 if ant.colony_id == 0 else self.food_trail_1
            home_trail = self.home_trail_0 if ant.colony_id == 0 else self.home_trail_1
            
            if ant.has_food:
                # Steer towards nest
                to_nest = nest["pos"] - ant.pos
                if np.linalg.norm(to_nest) < 10:
                    ant.has_food = False
                    ant.vel *= -1
                else:
                    target_vel = (to_nest / np.linalg.norm(to_nest)) * ant.max_speed
                    ant.acc += (target_vel - ant.vel) * 0.1
                
                # Deposit "to food" trail
                ant.deposit_pheromone(food_trail, self.res, 5)
            else:
                # Sense pheromones and steer
                # For competitive colonies, ants should sense their own colony's trails
                # and potentially avoid other colonies' trails or food sources.
                # This basic implementation only uses its own colony's trails.
                
                # Sense food trail
                food_trail_val = ant.sense_pheromone(food_trail, self.res, self.params["Sensor Distance"], self.params["Sensor Angle"])
                # Sense home trail
                home_trail_val = ant.sense_pheromone(home_trail, self.res, self.params["Sensor Distance"], self.params["Sensor Angle"])

                # Decision making based on sensed pheromones
                if food_trail_val > home_trail_val:
                    # Follow food trail
                    ant.steer_towards_pheromone(food_trail, self.res, self.params["Sensor Distance"], self.params["Sensor Angle"])
                elif home_trail_val > 0:
                    # Follow home trail (if food trail is weak or non-existent)
                    ant.steer_towards_pheromone(home_trail, self.res, self.params["Sensor Distance"], self.params["Sensor Angle"])
                else:
                    ant.wander()

                # Check for food
                for source in self.food_sources:
                    if np.linalg.norm(ant.pos - source["pos"]) < source["radius"]:
                        ant.has_food = True
                        ant.vel *= -1
                        break
                
                # Deposit "to home" trail
                ant.deposit_pheromone(home_trail, self.res, 5)

            # Sub-stepping for higher fidelity
            sub_steps = 2
            for _ in range(sub_steps):
                ant.update(self.width, self.height, dt / sub_steps)

    def draw(self):
        # 1. Trail Blur
        trail_decay = int(255 * (1.0 - self.params["Motion Blur"]))
        fade = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        fade.fill((0, 0, 0, trail_decay))
        self.ant_surf.blit(fade, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)

        # 2. Draw Nests and trails
        for nest in self.nests:
            pygame.draw.circle(self.screen, nest["color"], nest["pos"].astype(int), 20)
        
        # Draw Food
        for source in self.food_sources:
            pygame.draw.circle(self.screen, (0, 255, 100), source["pos"].astype(int), source["radius"])

        # 3. Draw Ants to surface
        for ant in self.ants:
            color = self.nests[ant.colony_id]["color"] if not ant.has_food else (0, 255, 0)
            # AA drawing for high fidelity
            pos = ant.pos.astype(int)
            pygame.gfxdraw.aacircle(self.ant_surf, pos[0], pos[1], 2, color)
            pygame.gfxdraw.filled_circle(self.ant_surf, pos[0], pos[1], 2, color)
            
        self.screen.blit(self.ant_surf, (0, 0))
        
        # 4. Global Research Overlays (Grid/Vignette)
        super().draw()

    def reset(self):
        self.food_trail_0.fill(0)
        self.home_trail_0.fill(0)
        self.food_trail_1.fill(0)
        self.home_trail_1.fill(0)
        for ant in self.ants:
            ant.pos = self.nests[ant.colony_id]["pos"].copy()
            ant.has_food = False

    def inspect_at(self, pos):
        for ant in self.ants:
            if np.linalg.norm(ant.pos - np.array(pos)) < 15:
                return ant.get_info()
        return None

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB
        ui_base.add_section_header("Colony Behavior", tab="CONTROL")
        self.slider_speed = ui_base.add_slider("Ant Speed", 30, 300, self.params["Ant Speed"], tab="CONTROL")
        
        # 2. ANALYSIS TAB
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Trail Dynamics", tab="ANALYSIS")
        self.slider_evap = ui_base.add_slider("Evaporation", 0.9, 1.0, self.params["Evaporation Rate"], tab="ANALYSIS")
        self.slider_blur = ui_base.add_slider("Visual Persistence", 0.0, 0.95, self.params["Motion Blur"], tab="ANALYSIS")
        ui_base.add_label("Hover for Ant Telemetry", tab="ANALYSIS")

    def sync_params(self):
        self.params["Evaporation Rate"] = self.slider_evap.get_current_value()
        self.params["Ant Speed"] = self.slider_speed.get_current_value()
        self.params["Motion Blur"] = self.slider_blur.get_current_value()
        for ant in self.ants:
            ant.max_speed = self.params["Ant Speed"]
