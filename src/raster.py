"""Exact z-buffered drawing of the bent terrain mesh. Every pixel records which bit of ground it shows."""
import numpy as np, numba as nb

@nb.njit(cache=True, fastmath=True)
def draw(X, Y, F, W, H, sc, x0, y0):
    """X,Y,F: mesh (nf, nx). Returns nearest distance, and mesh coordinates (row, col) per pixel."""
    Z = np.full((H, W), np.inf, np.float32); I = np.full((H, W), -1, np.float32); J = I.copy()
    nf, nx = X.shape
    for i in range(nf-1):
        for j in range(nx-1):
            for t in range(2):
                a = (i, j); b = (i+1, j+1); c = (i, j+1) if t == 0 else (i+1, j)
                ax = (X[a]-x0)*sc; ay = (y0-Y[a])*sc; bx = (X[b]-x0)*sc; by = (y0-Y[b])*sc; cx = (X[c]-x0)*sc; cy = (y0-Y[c])*sc
                xl = max(0, int(np.ceil(min(ax, bx, cx)-.5))); xr = min(W-1, int(np.floor(max(ax, bx, cx)-.5)))
                yl = max(0, int(np.ceil(min(ay, by, cy)-.5))); yr = min(H-1, int(np.floor(max(ay, by, cy)-.5)))
                if xl > xr or yl > yr: continue
                d = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
                if abs(d) < 1e-9: continue
                for y in range(yl, yr+1):
                    for x in range(xl, xr+1):
                        px = x+.5; py = y+.5
                        v = ((px-ax)*(cy-ay)-(cx-ax)*(py-ay))/d; w = ((bx-ax)*(py-ay)-(px-ax)*(by-ay))/d; u = 1-v-w
                        if u < -1e-5 or v < -1e-5 or w < -1e-5: continue
                        z = u*F[a]+v*F[b]+w*F[c]
                        if z < Z[y, x]:
                            Z[y, x] = z; I[y, x] = i+v+w*(c[0]-i); J[y, x] = j+v+w*(c[1]-j)
    return Z, I, J

def view(scene, proj, W=1500, aspect=1.5, half=None, y0=None, step=1., nx=None):
    """Draw the scene. Returns a dict of per-pixel ground coordinates plus the mesh and the scaling."""
    H = round(W/aspect)
    if half is None: half, y0 = frame(scene, proj, aspect)
    sc = W/(2*half)
    f = [0.]
    while f[-1] < scene.c["depth_far"]: f.append(f[-1]+step*(1.3+f[-1]/700))
    f = np.array(f)[:, None]; x = np.linspace(-half*1.15, half*1.15, nx or int(W*1.1))[None]
    F = np.broadcast_to(f, (f.size, x.size)); R = proj.r_of(x, f)
    e, n = scene.to_map(R, F); z = scene.height(e, n)
    h = scene.exaggerate(z); hs = scene.exaggerate(scene.height(e, n, scene.smooth())) if getattr(proj, "bend", None) else h
    X, Y = proj(R, F, h, hs)
    if y0 is None: y0 = float(np.percentile(Y[:, nx//4 if nx else 100:-100].max(0), 90))+45
    Z, I, J = draw(X, Y, F.astype("f8"), W, H, sc, -half, y0)
    from scipy import ndimage as nd
    m = I >= 0; s = lambda a: np.where(m, nd.map_coordinates(a, [np.maximum(I, 0), np.maximum(J, 0)], order=1, mode="nearest"), np.nan)
    return dict(Z=Z, mask=m, r=s(R), f=np.where(m, Z, np.nan), z=s(z), X=X, Y=Y, sc=sc, x0=-half, y0=y0, W=W, H=H, I=I, J=J)

def frame(scene, proj, aspect, below=95, above=70):
    """Half width and top edge of a picture that runs from just below the lowest site to just above the hills."""
    def put(r, f):
        e, n = scene.to_map(r, f); h = scene.exaggerate(scene.height(e, n)); hs = scene.exaggerate(scene.height(e, n, scene.smooth())); return proj(r, f, h, hs)
    lo = min(float(put(np.array([q["r"]]), np.array([q["f"]]))[1][0]) for q in scene.sites)-below
    x, f = np.meshgrid(np.linspace(-700, 700, 100), np.arange(1500, scene.c["depth_far"], 20.)); hi = float(put(proj.r_of(x, f), f)[1].max())+above
    if scene.c.get("horizon"): hi = float(proj(np.zeros(1), np.full(1, 8900.), np.zeros(1), np.zeros(1))[1][0])+above      # no hills here: leave room for the horizon
    wide = max(abs(float(put(np.array([q["r"]]), np.array([q["f"]]))[0][0])) for q in scene.sites)+90            # and every site has to fit across
    return max((hi-lo)*aspect/2, wide), hi

def visible_share(scene, proj, v, r, f):
    """Share of the ground points (r, f) that the picture v actually shows."""
    e, n = scene.to_map(r, f); h = scene.exaggerate(scene.height(e, n))
    hs = scene.exaggerate(scene.height(e, n, scene.smooth())) if getattr(proj, "bend", None) else h
    X, Y = proj(r, f, h, hs); px = ((X-v["x0"])*v["sc"]).astype(int); py = ((v["y0"]-Y)*v["sc"]).astype(int)
    ins = (px >= 1) & (px < v["W"]-1) & (py >= 1) & (py < v["H"]-1); ok = np.zeros(len(r), bool)
    q = np.where(ins)[0]
    near = np.stack([v["Z"][py[q]+a, px[q]+b] for a in (-1, 0, 1) for b in (-1, 0, 1)]).max(0)
    ok[q] = near >= f[q]-2.5
    return float(ok.mean()), float(np.median(X)), float(np.median(Y))
