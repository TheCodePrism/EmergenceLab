import numpy as np
import random
import pygame.gfxdraw
from core.math_utils import limit_vector, set_vector_mag

class Boid:
    def __init__(self, x, y, boid_type="agent"):
        self.pos = np.array([float(x), float(y)])
        angle = random.uniform(0, 2 * np.pi)
        angle = random.uniform(0, 2 * np.pi)
        # Scale for pixels/second (approx 120-300 px/s)
        self.vel = np.array([np.cos(angle), np.sin(angle)]) * random.uniform(120, 300)
        self.acc = np.zeros(2)
        self.type = boid_type
        
        # Historical Path for Agent Trace Mode
        self.history = []
        self.max_history = 30
        
        if self.type == "predator":
            self.max_speed = 270.0
            self.max_force = 9.0 # Higher agility force
            self.color = (255, 50, 50)
        else:
            self.max_speed = 210.0
            self.max_force = 4.8 
            self.color = (0, 200, 255)

    def apply_force(self, force):
        self.acc += force

    def steer(self, target_vel):
        """Reynolds Steering: Steer = Desired - Velocity"""
        if np.linalg.norm(target_vel) > 0:
            desired = (target_vel / np.linalg.norm(target_vel)) * self.max_speed
            steer = desired - self.vel
            return limit_vector(steer, self.max_force)
        return np.zeros(2)

    def update(self, dt=1.0):
        # Semi-Implicit Euler with dt support for higher fidelity
        self.vel += self.acc * dt
        self.vel = limit_vector(self.vel, self.max_speed)
        self.pos += self.vel * dt
        self.acc *= 0
        
        # Update history (approx every few updates to save points)
        if random.random() < 0.2:
            self.history.append(self.pos.copy())
            if len(self.history) > self.max_history:
                self.history.pop(0)

    def get_info(self):
        return {
            "Type": self.type.upper(),
            "Velocity": f"{np.linalg.norm(self.vel):.2f}",
            "Trace Pts": len(self.history)
        }

    def edges(self, width, height):
        if self.pos[0] > width: self.pos[0] = 0
        elif self.pos[0] < 0: self.pos[0] = width
        if self.pos[1] > height: self.pos[1] = 0
        elif self.pos[1] < 0: self.pos[1] = height
