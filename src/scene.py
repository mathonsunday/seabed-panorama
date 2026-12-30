"""Terrain in the viewer's frame: r = metres to the right, f = metres away from the front edge."""
import json, numpy as np, numba as nb
from scipy import ndimage as nd
from dem import ROOT, DATA, OUT, SITE, NOAA, sample, build

@nb.njit(parallel=True, cache=True, fastmath=True)
def _bil(a, y, x, wrap):
    """Bilinear sampling on all cores. Clamps at the edges, or wraps for the noise tiles."""
    H, W = a.shape; o = np.empty(y.size, np.float32)
    for k in nb.prange(y.size):
        v, u = y[k], x[k]
        if wrap: v -= np.floor(v/H)*H; u -= np.floor(u/W)*W
        else: v = min(max(v, 0.), H-1.); u = min(max(u, 0.), W-1.)
        i, j = int(v), int(u); p, q = v-i, u-j
        if wrap: i, j, i2, j2 = i % H, j % W, (i+1) % H, (j+1) % W
        else: i2, j2 = min(i+1, H-1), min(j+1, W-1)
        o[k] = (a[i, j]*(1-q)+a[i, j2]*q)*(1-p)+(a[i2, j]*(1-q)+a[i2, j2]*q)*p
    return o
def bil(a, y, x, wrap=False):
    y, x = np.broadcast_arrays(np.asarray(y, "f8"), np.asarray(x, "f8")); return _bil(np.ascontiguousarray(a), y.ravel(), x.ravel(), wrap).reshape(y.shape)

class Scene:
    def __init__(s):
        s.c = c = json.load(open(ROOT/f"src/site_{SITE}.json")); s.res = c["res"]; b = c["far"]
        p = DATA/"grid.npz"
        if (DATA/"raw.npz").exists(): s.z, s.ok, s.zf = fill_offshore(c, np.load(DATA/"raw.npz"))
        else:
            if p.exists(): d = np.load(p); s.z, s.ok = d["z"], d["ok"]
            else: s.z, s.ok, _ = build(c["hires"], s.res); np.savez(p, z=s.z, ok=s.ok)
            X, Y = np.meshgrid(np.arange(b[0]+3, b[2], 6.), np.arange(b[3]-3, b[1], -6.)); s.zf = sample(NOAA, X, Y)
            s.zf = np.where(np.isfinite(s.zf) & (s.zf != 0), s.zf, -90).astype("f4")   # no data out there: open sea
        a = np.radians(c["look_at"]); s.fw = np.array([np.sin(a), np.cos(a)]); s.rt = np.array([np.cos(a), -np.sin(a)])
        s.sites = json.load(open(DATA/"sites.json"))
        for q in s.sites:
            q["r"], q["f"] = map(float, s.to_view(q["e"], q["n"]))
            E, N = disc(q["e"], q["n"], q["radius"]); q["measured"] = float((s.look(s.ok.astype("f4"), E, N) > .5).mean())
    def to_view(s, e, n):
        d = np.stack([np.asarray(e)-s.c["front"][0], np.asarray(n)-s.c["front"][1]]); return np.tensordot(s.rt, d, 1), np.tensordot(s.fw, d, 1)
    def to_map(s, r, f): return s.c["front"][0]+r*s.rt[0]+f*s.fw[0], s.c["front"][1]+r*s.rt[1]+f*s.fw[1]
    def look(s, a, e, n, order=1):
        b = s.c["hires"]; return bil(a, (b[3]-n)/s.res-.5, (e-b[0])/s.res-.5)
    def height(s, e, n, a=None):
        """Metres above sea level; the detailed grid fades into the coarse one over its outer 150 m."""
        b, g = s.c["hires"], s.c["far"]
        w = np.clip(np.minimum.reduce([e-b[0], b[2]-e, n-b[1], b[3]-n])/150, 0, 1)
        far = bil(s.zf, (g[3]-n)/6-.5, (e-g[0])/6-.5)
        return w*s.look(s.z if a is None else a, e, n)+(1-w)*far
    def exaggerate(s, z): return np.where(z < 0, z*s.c["ve_sea"], z*s.c["ve_land"])

def fill_offshore(c, d):
    """Survey windows with gaps: beyond the edge, carry the nearest depth on, falling away on the seaward side and level on the other."""
    out = []; an = np.radians(c["look_at"])
    for a, res in ((d["near"], c["res"]), (d["far"], 6.)):
        ok = np.isfinite(a) & (nd.uniform_filter(np.isfinite(a).astype("f4"), 5) > .5); dist, i = nd.distance_transform_edt(~ok, return_indices=True)
        edge = a[tuple(i)]; I, J = np.indices(a.shape); sea = ((I-i[0])*np.cos(an)-(J-i[1])*np.sin(an)) > 0; m = dist*res
        q = np.where(sea, np.maximum(edge-m*.13, np.minimum(edge, c["offshore_depth"])), edge); g = nd.gaussian_filter(q, 14/res); w = np.clip(m/25, 0, 1)
        out += [np.where(ok, a, q*(1-w)+g*w).astype("f4"), ok]
    return out[0], out[1], out[2]

def disc(x, y, R, step=1.):
    g = np.arange(-R, R+step, step); a, b = np.meshgrid(g, g); m = a*a+b*b <= R*R; return x+a[m], y+b[m]

def _smooth(s):
    if not hasattr(s, "_zs"): s._zs = nd.gaussian_filter(s.z, 40/s.res)
    return s._zs
Scene.smooth = _smooth
