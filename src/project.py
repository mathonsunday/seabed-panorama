"""Two ways to draw the scene. Both put a point at X = right, Y = up, in metres at the front edge.

Camera: an ordinary pinhole picture. Panorama: looks down steeply in front and flattens with distance, as
painted panoramas do, and accepts a bend (see bend.py)."""
import numpy as np
from scipy import ndimage as nd, interpolate as si

class Camera:
    def __init__(s, D=2000., H=1100.): s.D, s.H = D, H
    def __call__(s, r, f, h, hs=None): k = s.D/(s.D+f); return r*k, (h-s.H)*k+s.H
    def r_of(s, X, f): return X*(s.D+f)/s.D

class Panorama:
    def __init__(s, D=2600., near=52., far=14., span=2200., bend=None):
        s.D = D; s.bend = bend; g = s.g = np.arange(-200, 9000, 5.)
        t = np.clip(g/span, 0, 1); t = t*t*(3-2*t); e = np.clip((g-2600)/2600, 0, 1)
        s.th = np.radians((near+(far-near)*t)*(1-e*e*(3-2*e))+.35)      # flattens right out so the sea ends in a horizon
        k = D/(D+g); A = np.cumsum(k*np.sin(s.th))*5; s.A = A-np.interp(0, g, A); s.B = k*np.cos(s.th)
    def base(s, f): return s.D/(s.D+f), np.interp(f, s.g, s.A), np.interp(f, s.g, s.B)
    def r_of(s, X, f): return X*(s.D+f)/s.D
    def __call__(s, r, f, h, hs=None):
        """h is the exaggerated height; hs its smooth part (needed only when bent)."""
        k, A, B = s.base(f)
        if s.bend is None: return r*k, A+B*h
        u, a, g = s.bend.at(r*k, f); return r*k+u, A+a+B*(hs+np.exp(g)*(h-hs))
