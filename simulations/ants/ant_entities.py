import numpy as np
import random
from core.math_utils import limit_vector, set_vector_mag

class Ant:
    def __init__(self, x, y, colony_id=0):
        self.pos = np.array([float(x), float(y)])
        angle = random.uniform(0, 2 * np.pi)
        self.vel = np.array([np.cos(angle), np.sin(angle)])
        self.acc = np.zeros(2)
        
        self.colony_id = colony_id
        self.max_speed = 2.0
        self.steering_strength = 0.1
        self.wander_strength = 0.2
        
        self.has_food = False
        self.sensor_angle = np.pi / 4
        self.sensor_dist = 20
        self.sensor_size = 3

    def wander(self):
        wander_vec = np.array([random.uniform(-1, 1), random.uniform(-1, 1)])
        wander_vec = set_vector_mag(wander_vec, self.wander_strength)
        self.acc += wander_vec

    def update(self, width, height, dt=1.0):
        self.vel += self.acc * dt
        self.vel = limit_vector(self.vel, self.max_speed)
        self.pos += self.vel * dt
        self.acc *= 0
        
        # Simple edge bounce
        if self.pos[0] < 0 or self.pos[0] > width:
            self.vel[0] *= -1
            self.pos[0] = np.clip(self.pos[0], 0, width)
        if self.pos[1] < 0 or self.pos[1] > height:
            self.vel[1] *= -1
            self.pos[1] = np.clip(self.pos[1], 0, height)

    def get_info(self):
        return {
            "Colony": self.colony_id,
            "Cargo": "FOOD" if self.has_food else "NONE",
            "State": "SEARCHING" if not self.has_food else "RETURNING"
        }

    def sense_pheromone(self, trail_grid, grid_res, sensor_dist, sensor_angle):
        angle = np.arctan2(self.vel[1], self.vel[0])
        total_p = 0
        for angle_offset in [-sensor_angle, 0, sensor_angle]:
            sa = angle + angle_offset
            sx = int((self.pos[0] + np.cos(sa) * sensor_dist) // grid_res)
            sy = int((self.pos[1] + np.sin(sa) * sensor_dist) // grid_res)
            
            if 0 <= sx < trail_grid.shape[0] and 0 <= sy < trail_grid.shape[1]:
                total_p += trail_grid[sx, sy]
        return total_p

    def steer_towards_pheromone(self, trail_grid, grid_res, sensor_dist, sensor_angle):
        angle = np.arctan2(self.vel[1], self.vel[0])
        
        v_center = self._get_p_at(trail_grid, grid_res, angle, sensor_dist)
        v_left = self._get_p_at(trail_grid, grid_res, angle - sensor_angle, sensor_dist)
        v_right = self._get_p_at(trail_grid, grid_res, angle + sensor_angle, sensor_dist)

        if v_center > v_left and v_center > v_right:
            pass # Stay on course
        elif v_center < v_left and v_center < v_right:
            # Random turn
            self.acc += set_vector_mag(np.array([random.uniform(-1, 1), random.uniform(-1, 1)]), self.steering_strength)
        elif v_left > v_right:
            self.acc += set_vector_mag(np.array([np.cos(angle - sensor_angle), np.sin(angle - sensor_angle)]), self.steering_strength)
        elif v_right > v_left:
            self.acc += set_vector_mag(np.array([np.cos(angle + sensor_angle), np.sin(angle + sensor_angle)]), self.steering_strength)

    def _get_p_at(self, trail_grid, grid_res, angle, dist):
        sx = int((self.pos[0] + np.cos(angle) * dist) // grid_res)
        sy = int((self.pos[1] + np.sin(angle) * dist) // grid_res)
        if 0 <= sx < trail_grid.shape[0] and 0 <= sy < trail_grid.shape[1]:
            return trail_grid[sx, sy]
        return 0

    def deposit_pheromone(self, trail_grid, grid_res, amount):
        gx, gy = int(self.pos[0] // grid_res), int(self.pos[1] // grid_res)
        if 0 <= gx < trail_grid.shape[0] and 0 <= gy < trail_grid.shape[1]:
            trail_grid[gx, gy] = min(255, trail_grid[gx, gy] + amount)
