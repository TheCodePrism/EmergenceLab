import pygame
import sys
import pygame_gui
import numpy as np
from core.ui_base import SidebarUI
from core.telemetry import Telemetry
from simulations.boids.engine import BoidsEngine
from simulations.ants.colony_engine import AntsEngine
from simulations.slime.slime_engine import SlimeEngine
from simulations.particles.particle_engine import ParticleLifeEngine
from simulations.ca.ca_engine import CAEngine
from simulations.fluid.fluid_engine import FluidEngine
import json
import os

# Constants
WIDTH, HEIGHT = 1280, 720
FPS = 60

class LabLauncher:
    def __init__(self):
        # Selective initialization for faster startup
        pygame.display.init()
        pygame.font.init()
        
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("EmergenceLab - Research Suite")
        self.clock = pygame.time.Clock()
        self.manager = pygame_gui.UIManager((WIDTH, HEIGHT), theme_path='theme.json')
        
        self.ui = SidebarUI(self.manager, (WIDTH, HEIGHT))
        self.telemetry = Telemetry()
        self.simulations = {
            "Boids Flocking": BoidsEngine,
            "Ant Colony": AntsEngine,
            "Slime Mold": SlimeEngine,
            "Particle Life": ParticleLifeEngine,
            "Cellular Automata": CAEngine,
            "Fluid Dynamics": FluidEngine
        }
        
        self.current_sim_name = "Boids Flocking"
        self.current_sim = None
        self.setup_launcher_ui()
        self.switch_simulation(self.current_sim_name)

    def setup_launcher_ui(self):
        # GLOBAL tab for system controls
        ui_base = self.ui # Shorthand
        ui_base.add_section_header("Lab Systems", tab="GLOBAL")
        self.sim_selector = ui_base.add_dropdown(list(self.simulations.keys()), self.current_sim_name, tab="GLOBAL")
        self.start_pause_btn = ui_base.add_button("Start Simulation", tab="GLOBAL")
        
        # Space out these system buttons
        ui_base.y_offsets["GLOBAL"] += 300 
        self.save_btn = ui_base.add_button("Save State", tab="GLOBAL")
        self.load_btn = ui_base.add_button("Load State", tab="GLOBAL")
        
        # ANALYSIS tab for inspection
        ui_base.add_section_header("Precision Inspector", tab="ANALYSIS")
        self.inspector_text = ui_base.add_text_box("Hover over agents to view technical telemetry data...", height=150, tab="ANALYSIS")

    def switch_simulation(self, name):
        self.current_sim_name = name
        # Clear specific simulation UI
        # Clear only SPECIFIC tab controls if needed, but here we just clear "CONTROL" and "ANALYSIS" mostly
        self.ui.clear_controls(tab="CONTROL")
        # Keep global controls but ensure we are on CONTROL tab usually
        
        self.current_sim = self.simulations[name](self.screen, WIDTH, HEIGHT, self.manager)
        self.current_sim.setup_ui(self.ui)
        self.current_sim.paused = True
        self.start_pause_btn.set_text("Start Simulation")
        self.ui.set_tab("CONTROL")

    def save_simulation(self):
        if not self.current_sim: return
        state = self.current_sim.save_state()
        state["sim_name"] = self.current_sim_name
        with open("research_state.json", "w") as f:
            json.dump(state, f)
        print("State saved to research_state.json")

    def load_simulation(self):
        if not os.path.exists("research_state.json"): return
        with open("research_state.json", "r") as f:
            state = json.load(f)
        
        if state.get("sim_name") in self.simulations:
            self.sim_selector.set_current_value(state["sim_name"])
            self.switch_simulation(state["sim_name"])
            self.current_sim.load_state(state)
            print("State loaded.")

    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                self.manager.process_events(event)
                
                if event.type == pygame_gui.UI_BUTTON_PRESSED:
                    if event.ui_element == self.ui.toggle_btn:
                        self.ui.toggle_sidebar()
                    elif event.ui_element == self.start_pause_btn:
                        is_paused = self.current_sim.toggle_pause()
                        self.start_pause_btn.set_text("Resume" if is_paused else "Pause")
                    elif event.ui_element == self.save_btn:
                        self.save_simulation()
                    elif event.ui_element == self.load_btn:
                        self.load_simulation()
                    # Tab switching
                    elif event.ui_element == self.ui.tab_btns["CONTROL"]:
                        self.ui.set_tab("CONTROL")
                    elif event.ui_element == self.ui.tab_btns["ANALYSIS"]:
                        self.ui.set_tab("ANALYSIS")
                    elif event.ui_element == self.ui.tab_btns["GLOBAL"]:
                        self.ui.set_tab("GLOBAL")
                
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    # Inspection logic
                    if self.current_sim:
                        info = self.current_sim.inspect_at(event.pos)
                        if info:
                            self.inspector_text.set_text("<br>".join(info))
                        else:
                            self.inspector_text.set_text("No entity selected.")

                # Pass mouse and other events to simulation
                if hasattr(self.current_sim, 'handle_event'):
                    self.current_sim.handle_event(event)

                if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
                    if event.ui_element == self.sim_selector:
                        self.switch_simulation(event.text)

            # Update
            # Update UI and Simulation
            self.manager.update(dt)
            self.ui.update(dt)
            self.ui.update_slider_labels()
            
            if self.current_sim:
                self.current_sim.sync_params()
                if not self.current_sim.paused:
                    self.current_sim.update(dt)
                    self.telemetry.log("FPS", self.clock.get_fps(), (0, 255, 100))
                
                # Simulation-specific telemetry with safety checks
                if self.current_sim_name == "Boids Flocking" and hasattr(self.current_sim, 'boids'):
                    self.telemetry.log("Boids", len(self.current_sim.boids), (0, 200, 255))
                    # Calculate System Entropy (Position distribution)
                    entropy = self._calculate_boids_entropy()
                    self.telemetry.log("Entropy (Sys)", entropy, (200, 100, 255))
                elif self.current_sim_name == "Ant Colony" and hasattr(self.current_sim, 'ants'):
                    self.telemetry.log("Ants", len(self.current_sim.ants), (255, 150, 0))
                elif self.current_sim_name == "Slime Mold" and hasattr(self.current_sim, 'agents'):
                    self.telemetry.log("Agents", len(self.current_sim.agents), (100, 255, 100))

            # Draw
            self.screen.fill((15, 15, 20)) # Deep midnight background
            
            if self.current_sim:
                self.current_sim.draw()
                # High-Fidelity Inspector Crosshair
                self._draw_inspector_overlay()
            
            # Draw telemetry overlay
            self.telemetry.draw(self.screen, WIDTH - 220, 20, 200, 100)
            self.manager.draw_ui(self.screen)
            pygame.display.flip()

        pygame.quit()
        sys.exit()

    def _draw_inspector_overlay(self):
        """Draw research-grade crosshair and data box at mouse position."""
        if not self.current_sim: return
        
        mx, my = pygame.mouse.get_pos()
        if mx < self.ui.sidebar_width + self.ui.sidebar_offset: return # Ignore if over sidebar
        
        color = (0, 255, 200, 150)
        # 1. Technical Crosshair
        pygame.draw.line(self.screen, color, (mx - 20, my), (mx + 20, my), 1)
        pygame.draw.line(self.screen, color, (mx, my - 20), (mx, my + 20), 1)
        pygame.draw.circle(self.screen, color, (mx, my), 10, 1)
        
        # 2. Data Readout (if inspecting)
        info = self.current_sim.inspect_at((mx, my))
        if info:
            text_lines = [f"{k.upper()}: {v}" for k, v in info.items()]
            for i, line in enumerate(text_lines):
                txt = self.telemetry.font.render(line, True, (255, 255, 255))
                self.screen.blit(txt, (mx + 15, my + 15 + i * 15))

    def _calculate_boids_entropy(self):
        """Estimate system entropy based on spatial distribution of boids."""
        counts = self.current_sim.grid.get_all_counts()
        if not counts: return 0.0
        total = sum(counts)
        probs = [c/total for c in counts]
        return -sum(p * np.log2(p) for p in probs)

if __name__ == "__main__":
    launcher = LabLauncher()
    launcher.run()
