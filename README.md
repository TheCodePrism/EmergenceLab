# EmergenceLab 🧪🧬

**A High-Fidelity Research Suite for Swarm Intelligence & Emergent Systems.**

EmergenceLab is a professional-grade simulation environment built to explore, analyze, and visualize complex emergent behaviors. From the biological flocking of birds to the fluid dynamics of slime molds, this suite provides a unified "Command Center" interface for real-time experimentation.

## 🌟 Key Features

### 🖥️ Premium Command Center
- **Unified Interface**: A high-performance, single-window application managing multiple simulation engines.
- **Glass & Neon Theme**: A sleek, translucent UI design with vibrant cyan accents for optimal readability and a futuristic aesthetic.
- **Dynamic Layout Engine**: Smart, collision-free UI positioning that adapts to your workflow.
- **Real-Time Telemetry**: Granular introspection tools including FPS counters, Agent Counts, and System Entropy visualization.

### 🔬 Advanced Simulations
The suite includes 6 polished engines, each with dedicated "Control" and "Analysis" tabs:

1.  **🐦 Boids Flocking**: 
    *   Classic Reynolds algorithm (Separation, Alignment, Cohesion).
    *   **New**: Stochastic "Wander" behavior, Predator avoidance agents, and sub-stepped physics.
2.  **🐜 Ant Colony Optimization**: 
    *   Pheromone-based pathfinding and foraging logic.
    *   Dynamic trail evaporation and diffusion visualization.
3.  **🦠 Slime Mold (Physarum)**: 
    *   Agent-based transport network formation.
    *   Sensory-motor coupling for recreating biological transport networks.
4.  **💧 Fluid Dynamics**: 
    *   Grid-based Navier-Stokes solver (Real-time density & velocity diffusion).
5.  **⚛️ Particle Life**: 
    *   Interaction-matrix based artificial life.
    *   Adjustable generalized forces (Attraction/Repulsion matrices) to discover cellular structures.
6.  **🧬 Cellular Automata**: 
    *   The Game of Life and variants with customizable rulesets.

## 🛠️ Installation

```powershell
# 1. Clone the repository
git clone https://github.com/TheCodePrism/EmergenceLab.git
cd EmergenceLab

# 2. Install dependencies
# Requires: pygame-ce (Community Edition), numpy, pygame-gui
pip install pygame-ce numpy pygame-gui scipy
```

## 🚀 Usage

Run the main launcher to enter the lab:

```powershell
python main.py
```

### Controls
- **Sidebar**: Toggle the control panel with the top-left button.
- **Tabs**: 
    - **GLOBAL**: System state (Save/Load), Simulation switching.
    - **CONTROL**: Physics parameters, Rulesets, Agent properties.
    - **ANALYSIS**: Visualization overlays (Vector Fields, Traces), Debug views.
- **Mouse**: 
    - **Left Click**: Interact (Spawn agents, Paint cells).
    - **Right Click**: Context action (Place obstacles, Draw walls).

## 📊 Technical Details
- **Engine**: Python 3.12 + Pygame-CE (SDL2)
- **Physics**: Time-step corrected (Delta Time) integration for frame-rate independent movement (Pixels/Second).
- **UI**: Customized `pygame_gui` implementation with a dynamic vertical layout manager.

---
*Created by TheCodePrism*
