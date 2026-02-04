import numpy as np

def limit_vector(v, max_val):
    norm = np.linalg.norm(v)
    if norm > max_val:
        return (v / norm) * max_val
    return v

def set_vector_mag(v, mag):
    norm = np.linalg.norm(v)
    if norm > 0:
        return (v / norm) * mag
    return v

def get_angle(v):
    return np.arctan2(v[1], v[0])
