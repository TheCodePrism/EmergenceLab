import pygame
import pygame.gfxdraw
import random
import numpy as np
from core.simulation_base import SimulationBase
from core.spatial import SpatialGrid
from .entities import Boid

class BoidsEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        self.manager = manager
        self.boids = [Boid(random.randint(0, width), random.randint(0, height)) for _ in range(150)]
        self.predators = [Boid(random.randint(0, width), random.randint(0, height), "predator") for _ in range(2)]
        self.obstacles = []
        self.grid = SpatialGrid(width, height, 40)
        
        # High-Fidelity Trail Surface
        self.trail_surf = pygame.Surface((width, height), pygame.SRCALPHA)
        self.trail_surf.fill((0, 0, 0, 0))
        
        # Default parameters
        self.params = {
            "Separation": 1.5,
            "Alignment": 1.0,
            "Cohesion": 1.0,
            "Perception Radius": 50.0,
            "Predator Avoidance": 2.0,
            "Max Speed": 210.0,
            "Max Force": 4.8,
            "Motion Blur": 0.2,
            "Wander": 0.1,
            "Vector Field": 0.0,
            "Agent Trace": 0.0
        }

    def update(self, dt):
        if self.paused:
            return

        self.grid.clear()
        for i, boid in enumerate(self.boids):
            self.grid.insert(i, boid.pos)
        
        # Add predators to grid too (with offset to avoid self-lookup issues if shared)
        # For simplicity, we'll just check predators directly as there are few.

        perception_radius = self.params.get("Perception Radius", 50.0)

        for i, boid in enumerate(self.boids):
            neighbor_indices = self.grid.get_neighbors(boid.pos, perception_radius)
            
            sep_vec = np.zeros(2)
            ali_vec = np.zeros(2)
            coh_vec = np.zeros(2)
            total = 0

            for idx in neighbor_indices:
                if idx == i: continue
                other = self.boids[idx]
                dist = np.linalg.norm(boid.pos - other.pos)
                
                if dist < perception_radius:
                    ali_vec += other.vel
                    coh_vec += other.pos
                    if dist > 0:
                        diff = boid.pos - other.pos
                        diff /= dist # Inverse distance weighting
                        sep_vec += diff
                    total += 1

            if total > 0:
                ali_vec /= total
                coh_vec = (coh_vec / total) - boid.pos
                sep_vec /= total

                boid.apply_force(boid.steer(ali_vec) * self.params["Alignment"])
                boid.apply_force(boid.steer(coh_vec) * self.params["Cohesion"])
                boid.apply_force(boid.steer(sep_vec) * self.params["Separation"])
            
            # Wander (Random jitter for more natural look)
            wander_angle = random.uniform(0, 2 * np.pi)
            wander_force = np.array([np.cos(wander_angle), np.sin(wander_angle)]) * 0.05
            boid.apply_force(wander_force)

            # Avoid Predators (Smooth exponential falloff)
            for pred in self.predators:
                diff = boid.pos - pred.pos
                dist = np.linalg.norm(diff)
                if dist < 120 and dist > 0:
                    mag = (120 - dist) / 120
                    boid.apply_force(boid.steer(diff) * mag * self.params["Predator Avoidance"] * 2.0)
            
            # Avoid Obstacles (Technical repulsion field)
            for obs in self.obstacles:
                diff = boid.pos - obs["pos"]
                dist = np.linalg.norm(diff)
                safe_zone = obs["radius"] + 50
                if dist < safe_zone and dist > 0:
                    mag = (safe_zone - dist) / safe_zone
                    boid.apply_force(boid.steer(diff) * mag * 8.0)
            
            # Application of Stochastic Wander
            if self.params["Wander"] > 0:
                wander_angle = random.uniform(0, 2 * np.pi)
                wander_force = np.array([np.cos(wander_angle), np.sin(wander_angle)]) * self.params["Wander"] * 0.2
                boid.apply_force(wander_force)

            # High Fidelity Physics Update (Sub-stepping)
            sub_steps = 2
            for _ in range(sub_steps):
                boid.update(dt / sub_steps)
            boid.edges(self.width, self.height)

        # Update Predators
        for pred in self.predators:
            # Simple chase logic
            closest_boid = None
            min_dist = 500
            for boid in self.boids:
                dist = np.linalg.norm(pred.pos - boid.pos)
                if dist < min_dist:
                    min_dist = dist
                    closest_boid = boid
            
            if closest_boid:
                target_vel = (closest_boid.pos - pred.pos)
                target_vel = (target_vel / np.linalg.norm(target_vel)) * pred.max_speed
                pred.apply_force((target_vel - pred.vel) * 0.1)
            
            pred.update()
            pred.edges(self.width, self.height)

    def draw(self):
        # 1. Update Trail Surface for Motion Blur
        trail_decay = int(255 * (1.0 - self.params["Motion Blur"]))
        fade_surf = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        fade_surf.fill((0, 0, 0, trail_decay))
        self.trail_surf.blit(fade_surf, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        
        # 2. Draw Obstacles onto main screen
        for obs in self.obstacles:
            # High-end technical obstacle rendering
            pygame.draw.circle(self.screen, (30, 60, 80), obs["pos"].astype(int), int(obs["radius"]))
            pygame.draw.circle(self.screen, (0, 200, 255), obs["pos"].astype(int), int(obs["radius"]), 1)

        # 3. Draw Agents onto Trail Surface
        for boid in self.boids:
            self._draw_boid(self.trail_surf, boid)
        for pred in self.predators:
            self._draw_boid(self.trail_surf, pred)
            
        # 4. Blit Trail Surface to main screen
        self.screen.blit(self.trail_surf, (0, 0))
        
        # 5. Advanced Visualizer: Agent Trace Mode
        if self.params["Agent Trace"] > 0.5:
            self._draw_agent_traces()
            
        # 6. Advanced Visualizer: Vector Field
        if self.params["Vector Field"] > 0.5:
            self._draw_vector_field()

        # 6. Global Research Overlays (Grid/Vignette)
        super().draw()

    def _draw_vector_field(self):
        """Render the underlying force/velocity field grid."""
        spacing = 40
        for x in range(0, self.width, spacing):
            for y in range(0, self.height, spacing):
                # Query neighbors in cell range
                indices = self.grid.get_neighbors(np.array([float(x), float(y)]), spacing)
                if not indices: continue
                
                avg_vel = np.mean([self.boids[i].vel for i in indices], axis=0)
                if np.linalg.norm(avg_vel) > 0.1:
                    mag = np.linalg.norm(avg_vel)
                    unit = avg_vel / mag
                    end = np.array([x, y]) + unit * min(spacing * 0.8, mag * 5)
                    pygame.draw.line(self.screen, (0, 150, 150, 100), (x, y), end.astype(int), 1)
                    # Tiny arrow head
                    pygame.draw.circle(self.screen, (0, 150, 150, 100), end.astype(int), 2)

    def _draw_agent_traces(self):
        """Render historical paths for research analysis."""
        for boid in self.boids:
            if boid.type != "agent": continue
            if len(boid.history) < 2: continue
            
            # Draw as a faint connected line
            color = (0, 200, 255, 60)
            pts = [p.astype(int) for p in boid.history]
            pygame.draw.lines(self.screen, color, False, pts, 1)

    def _draw_boid(self, surface, boid):
        angle = np.arctan2(boid.vel[1], boid.vel[0])
        scale = 1.0 if boid.type == "agent" else 1.5
        
        # Antialiased points for boid triangle
        p1 = boid.pos + np.array([np.cos(angle), np.sin(angle)]) * 10 * scale
        p2 = boid.pos + np.array([np.cos(angle + 2.5), np.sin(angle + 2.5)]) * 6 * scale
        p3 = boid.pos + np.array([np.cos(angle - 2.5), np.sin(angle - 2.5)]) * 6 * scale
        
        pts = [p.astype(int) for p in [p1, p2, p3]]
        
        # High fidelity AA polygons
        pygame.gfxdraw.aapolygon(surface, pts, boid.color)
        pygame.gfxdraw.filled_polygon(surface, pts, boid.color)

    def reset(self):
        self.obstacles = []
        for boid in self.boids:
            boid.pos = np.array([float(random.randint(0, self.width)), float(random.randint(0, self.height))])
            boid.vel = np.array([random.uniform(-1, 1), random.uniform(-1, 1)]) * random.uniform(2, 5)

    def inspect_at(self, pos):
        # Check boids
        for boid in self.boids:
            if np.linalg.norm(boid.pos - np.array(pos)) < 15:
                return boid.get_info()
        # Check predators
        for pred in self.predators:
            if np.linalg.norm(pred.pos - np.array(pos)) < 15:
                return pred.get_info()
        return None

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3: # Right click
            # Add obstacle
            self.obstacles.append({"pos": np.array(event.pos, dtype=float), "radius": 20})

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB: Flocking & Physics
        ui_base.add_section_header("Flocking Rules", tab="CONTROL")
        self.slider_sep = ui_base.add_slider("Separation", 0, 5, self.params["Separation"], tab="CONTROL")
        self.slider_ali = ui_base.add_slider("Alignment", 0, 5, self.params["Alignment"], tab="CONTROL")
        self.slider_coh = ui_base.add_slider("Cohesion", 0, 5, self.params["Cohesion"], tab="CONTROL")
        
        ui_base.add_section_header("Locomotion", tab="CONTROL")
        self.slider_speed = ui_base.add_slider("Max Speed", 60, 400, self.params["Max Speed"], tab="CONTROL")
        self.slider_force = ui_base.add_slider("Steer Strength", 1.0, 15.0, self.params["Max Force"], tab="CONTROL")
        self.slider_wander = ui_base.add_slider("Wander", 0, 1, self.params["Wander"], tab="CONTROL")
        
        # 2. ANALYSIS TAB: Advanced Displays
        # Leave some space after the launcher's Inspector
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Technical HUD", tab="ANALYSIS")
        self.slider_field = ui_base.add_slider("Vector Field", 0, 1, self.params["Vector Field"], tab="ANALYSIS")
        self.slider_trace = ui_base.add_slider("Agent Trace", 0, 1, self.params["Agent Trace"], tab="ANALYSIS")
        self.slider_blur = ui_base.add_slider("Motion Blur", 0.0, 0.9, self.params["Motion Blur"], tab="ANALYSIS")

        ui_base.add_section_header("Environment", tab="ANALYSIS")
        self.slider_pred = ui_base.add_slider("Predator Fear", 0, 5, self.params["Predator Avoidance"], tab="ANALYSIS")
        ui_base.add_label("RIGHT-CLICK: Place Obstacles", tab="ANALYSIS")
        
    def sync_params(self):
        self.params["Separation"] = self.slider_sep.get_current_value()
        self.params["Alignment"] = self.slider_ali.get_current_value()
        self.params["Cohesion"] = self.slider_coh.get_current_value()
        self.params["Predator Avoidance"] = self.slider_pred.get_current_value()
        self.params["Max Speed"] = self.slider_speed.get_current_value()
        self.params["Max Force"] = self.slider_force.get_current_value()
        self.params["Motion Blur"] = self.slider_blur.get_current_value()
        self.params["Vector Field"] = self.slider_field.get_current_value()
        self.params["Agent Trace"] = self.slider_trace.get_current_value()
        self.params["Wander"] = self.slider_wander.get_current_value()
        
        for boid in self.boids:
            if boid.type != "predator":
                boid.max_speed = self.params["Max Speed"]
                boid.max_force = self.params["Max Force"]

    def save_state(self):
        state = super().save_state()
        state["obstacles"] = self._to_json_safe(self.obstacles)
        return state

    def load_state(self, state):
        super().load_state(state)
        self.obstacles = []
        for obs in state.get("obstacles", []):
            self.obstacles.append({
                "pos": np.array(obs["pos"]),
                "radius": float(obs["radius"])
            })
