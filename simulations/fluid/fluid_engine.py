import pygame
import pygame_gui
import numpy as np
import random
from core.simulation_base import SimulationBase

class FluidEngine(SimulationBase):
    def __init__(self, screen, width, height, manager):
        super().__init__(screen, width, height)
        self.manager = manager
        
        self.size = 100
        self.dt = 0.1
        self.diff = 0.0001
        self.visc = 0.0001
        
        self.density = np.zeros((self.size, self.size))
        self.u = np.zeros((self.size, self.size)) # Velocity x
        self.v = np.zeros((self.size, self.size)) # Velocity y
        
        self.u_prev = np.zeros((self.size, self.size))
        self.v_prev = np.zeros((self.size, self.size))
        self.dens_prev = np.zeros((self.size, self.size))
        self.solid = np.zeros((self.size, self.size), dtype=bool)
        
        self.params = {
            "Viscosity": 0.0001,
            "Iterations": 20,
            "Vector Field": 0.0
        }

    def step(self):
        # Velocity step
        self.u, self.u_prev = self.u_prev, self.u
        self.v, self.v_prev = self.v_prev, self.v
        self._diffuse(1, self.u, self.u_prev, self.visc)
        self._diffuse(2, self.v, self.v_prev, self.visc)
        self._project(self.u, self.v, self.u_prev, self.v_prev)
        
        self.u, self.u_prev = self.u_prev, self.u
        self.v, self.v_prev = self.v_prev, self.v
        self._advect(1, self.u, self.u_prev, self.u_prev, self.v_prev)
        self._advect(2, self.v, self.v_prev, self.u_prev, self.v_prev)
        self._project(self.u, self.v, self.u_prev, self.v_prev)
        
        # Density step
        self.density, self.dens_prev = self.dens_prev, self.density
        self._diffuse(0, self.density, self.dens_prev, self.diff)
        self.density, self.dens_prev = self.dens_prev, self.density
        self._advect(0, self.density, self.dens_prev, self.u, self.v)
        
        # Zero out solid areas
        self.density[self.solid] = 0
        self.u[self.solid] = 0
        self.v[self.solid] = 0

    def _diffuse(self, b, x, x0, diff):
        a = self.dt * diff * (self.size - 2) * (self.size - 2)
        iters = int(self.params["Iterations"])
        for _ in range(iters):
            x[1:-1, 1:-1] = (x0[1:-1, 1:-1] + a * (x[0:-2, 1:-1] + x[2:, 1:-1] + x[1:-1, 0:-2] + x[1:-1, 2:])) / (1 + 4 * a)
            x[self.solid] = 0
            self._set_bnd(b, x)

    def _project(self, u, v, p, div):
        h = 1.0 / self.size
        div[1:-1, 1:-1] = -0.5 * h * (u[2:, 1:-1] - u[0:-2, 1:-1] + v[1:-1, 2:] - v[1:-1, 0:-2])
        p.fill(0)
        self._set_bnd(0, div)
        self._set_bnd(0, p)
        
        iters = int(self.params["Iterations"])
        for _ in range(iters):
            p[1:-1, 1:-1] = (div[1:-1, 1:-1] + (p[0:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, 0:-2] + p[1:-1, 2:])) / 4
            p[self.solid] = 0
            self._set_bnd(0, p)
            
        u[1:-1, 1:-1] -= 0.5 * (p[2:, 1:-1] - p[0:-2, 1:-1]) / h
        v[1:-1, 1:-1] -= 0.5 * (p[1:-1, 2:] - p[1:-1, 0:-2]) / h
        u[self.solid] = 0
        v[self.solid] = 0
        self._set_bnd(1, u)
        self._set_bnd(2, v)

    def _advect(self, b, d, d0, u, v):
        dt0 = self.dt * (self.size - 2)
        for i in range(1, self.size - 1):
            for j in range(1, self.size - 1):
                if self.solid[i, j]: continue
                x = i - dt0 * u[i, j]
                y = j - dt0 * v[i, j]
                if x < 0.5: x = 0.5
                if x > self.size - 1.5: x = self.size - 1.5
                i0 = int(x); i1 = i0 + 1
                if y < 0.5: y = 0.5
                if y > self.size - 1.5: y = self.size - 1.5
                j0 = int(y); j1 = j0 + 1
                s1 = x - i0; s0 = 1 - s1
                t1 = y - j0; t0 = 1 - t1
                d[i, j] = s0 * (t0 * d0[i0, j0] + t1 * d0[i0, j1]) + \
                         s1 * (t0 * d0[i1, j0] + t1 * d0[i1, j1])
        self._set_bnd(b, d)

    def _set_bnd(self, b, x):
        x[0, :] = -x[1, :] if b == 1 else x[1, :]
        x[-1, :] = -x[-2, :] if b == 1 else x[-2, :]
        x[:, 0] = -x[:, 1] if b == 2 else x[:, 1]
        x[:, -1] = -x[:, -2] if b == 2 else x[:, -2]

    def update(self, dt):
        if self.paused:
            return
        
        # Add random density periodically
        if random.random() < 0.03:
            cx, cy = random.randint(10, 90), random.randint(10, 90)
            if not self.solid[cx, cy]:
                self.density[cx-1:cx+2, cy-1:cy+2] += 5.0

        self.step()

    def draw(self):
        # Render density field with high-fidelity color grading
        pixels = np.clip(self.density * 255, 0, 255).astype(np.uint8)
        
        # Ocean deep color mapping
        r = (pixels * 0.1).astype(np.uint8)
        g = (pixels * 0.4).astype(np.uint8)
        b = pixels
        rgb = np.stack([r, g, b], axis=-1)
        rgb[self.solid] = [40, 45, 55] # Slightly tinted solids
        
        surf = pygame.surfarray.make_surface(rgb)
        scaled_surf = pygame.transform.scale(surf, (self.width, self.height))
        self.screen.blit(scaled_surf, (0, 0))
        
        # 5. Advanced Visualizer: Vector Field (Flow Lines)
        if self.params["Vector Field"] > 0.5:
            self._draw_vector_field()

        # 6. Global Research Overlays
        super().draw()

    def _draw_vector_field(self):
        """Render the underlying velocity field as technical flow vectors."""
        step = 4 # Downsample from 100x100 grid
        scale_x = self.width / self.N
        scale_y = self.height / self.N
        
        color = (0, 200, 255, 120)
        for i in range(1, self.N-1, step):
            for j in range(1, self.N-1, step):
                if self.solid[i, j]: continue
                
                # Center point
                px = i * scale_x
                py = j * scale_y
                
                # Velocity vector
                vx = self.u[i, j]
                vy = self.v[i, j]
                
                if abs(vx) + abs(vy) > 0.001:
                    mag = np.sqrt(vx**2 + vy**2)
                    end_px = px + (vx / mag) * 15
                    end_py = py + (vy / mag) * 15
                    pygame.draw.line(self.screen, color, (px, py), (end_px, end_py), 1)
                    pygame.draw.circle(self.screen, color, (int(end_px), int(end_py)), 1)

    def reset(self):
        self.density.fill(0)
        self.u.fill(0)
        self.v.fill(0)
        self.solid.fill(False)

    def inspect_at(self, pos):
        gx, gy = int(pos[0] * self.size / self.width), int(pos[1] * self.size / self.height)
        if 0 <= gx < self.size and 0 <= gy < self.size:
            if self.solid[gx, gy]: return {"Status": "SOLID BLOCK"}
            return {
                "Density": f"{self.density[gx, gy]:.2f}",
                "Flow": f"({self.u[gx, gy]:.2f}, {self.v[gx, gy]:.2f})"
            }
        return None

    def handle_event(self, event):
        # Mouse Interaction
        if event.type == pygame.MOUSEMOTION or event.type == pygame.MOUSEBUTTONDOWN:
            if pygame.mouse.get_pressed()[0]: # Left click: Add density/velocity
                mx, my = event.pos
                gx, gy = int(mx * self.size / self.width), int(my * self.size / self.height)
                if 1 <= gx < self.size-1 and 1 <= gy < self.size-1:
                    if not self.solid[gx, gy]:
                        self.density[gx-1:gx+2, gy-1:gy+2] += 10.0
                        if event.type == pygame.MOUSEMOTION:
                            rel = event.rel
                            self.u[gx, gy] += rel[0] * 0.5
                            self.v[gx, gy] += rel[1] * 0.5
            
            elif pygame.mouse.get_pressed()[2]: # Right click: Add solid
                mx, my = event.pos
                gx, gy = int(mx * self.size / self.width), int(my * self.size / self.height)
                if 0 <= gx < self.size and 0 <= gy < self.size:
                    self.solid[max(0, gx-1):gx+2, max(0, gy-1):gy+2] = True

        # UI Interaction
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element.most_specific_combined_id == "#clear_fluid":
                self.reset()

    def setup_ui(self, ui_base):
        # 1. CONTROL TAB
        ui_base.add_section_header("Fluid Properties", tab="CONTROL")
        self.slider_visc = ui_base.add_slider("Viscosity", 0.0, 0.01, self.params["Viscosity"], tab="CONTROL")
        
        ui_base.add_section_header("Solver Precision", tab="CONTROL")
        self.slider_iter = ui_base.add_slider("Precision (Iter)", 5, 50, self.params["Iterations"], tab="CONTROL")
        ui_base.add_button("Clear Fluid", object_id="#clear_fluid", tab="CONTROL")
        
        # 2. ANALYSIS TAB
        ui_base.y_offsets["ANALYSIS"] += 20
        ui_base.add_section_header("Analysis Tools", tab="ANALYSIS")
        self.slider_field = ui_base.add_slider("Vector Field", 0, 1, self.params["Vector Field"], tab="ANALYSIS")
        ui_base.add_label("RIGHT-CLICK: Draw Walls", tab="ANALYSIS")

    def sync_params(self):
        self.params["Viscosity"] = self.slider_visc.get_current_value()
        self.params["Iterations"] = int(self.slider_iter.get_current_value())
        self.params["Vector Field"] = self.slider_field.get_current_value()
        self.visc = self.params["Viscosity"]

    def save_state(self):
        state = super().save_state()
        state["solid"] = self._to_json_safe(self.solid)
        return state

    def load_state(self, state):
        super().load_state(state)
        if "solid" in state:
            self.solid = np.array(state["solid"], dtype=bool)
