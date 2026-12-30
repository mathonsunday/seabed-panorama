"""Find the bend: a smooth warp that uncovers the named sites and gives them room, for the least distortion.

Two fields on a coarse grid (about 55 m apart), interpolated smoothly:
  u  sideways shift on the picture     a  ground pushed up the picture
A third, g (extra relief at pinnacles, log), is fixed beforehand. Left free, the optimiser lowered the
pinnacles to about half height so that they hid nothing.
Cost = hidden ground at the sites + missing room at the sites + distortion of shapes + roughness of the warp."""
import json, numpy as np, jax, jax.numpy as jnp, optax
from scipy import ndimage as nd
from dem import ROOT, DATA, OUT
from project import Panorama

FMAX = 2600.; XMAX = 1200.; DX = 5.; DF = 5.
KEYS = dict(hide=2., room=1.0, shape=5.0, rough=.35, order=30., pin=1.)

class Bend:
    def __init__(s, fields): s.F = np.asarray(fields)      # (3, nf, nx) on the fine grid
    def at(s, X, f):
        X, f = np.broadcast_arrays(X, f)
        c = [np.clip(f, 0, FMAX)/DF, (np.clip(X, -XMAX, XMAX)+XMAX)/DX]
        o = [nd.map_coordinates(q, c, order=1, mode="nearest") for q in s.F]
        return o
    def save(s, p): np.save(p, s.F.astype("f4"))
    @staticmethod
    def load(p): return Bend(np.load(p))

def cubic(n, m):
    """Matrix turning m control values into n samples by uniform cubic B-spline."""
    t = np.linspace(0, m-3-1e-6, n); i = t.astype(int); w = t-i; M = np.zeros((n, m))
    for k, b in enumerate(((1-w)**3/6, (3*w**3-6*w**2+4)/6, (-3*w**3+3*w**2+3*w+1)/6, w**3/6)): M[np.arange(n), i+k] = b
    return jnp.asarray(M, jnp.float32)

def solve(scene, pano, keys={}, iters=350, log=True, room=1.35, squash=.4, gain=1.4):
    K = {**KEYS, **keys}
    x = np.arange(-XMAX, XMAX+1, DX); f = np.arange(0, FMAX+1, DF); X, F = np.meshgrid(x, f)
    e, n = scene.to_map(pano.r_of(X, F), F); z = scene.height(e, n); h = scene.exaggerate(z); hs = scene.exaggerate(scene.height(e, n, scene.smooth()))
    k, A, B = pano.base(f); dA = np.gradient(A, DF); R = pano.r_of(X, F)
    patches = np.zeros_like(X); interest = np.zeros_like(X); pin = np.zeros_like(X)
    for q in scene.sites:
        d2 = (R-q["r"])**2+(F-q["f"])**2; m = np.clip(1.2-np.sqrt(d2)/q["radius"], 0, 1); m = np.minimum(m*3, 1); patches += m/max(m.sum(), 1)
        interest = np.maximum(interest, np.exp(-d2/(2*110**2)))
        if q["kind"] in ("pinnacle", "wall"): pin = np.maximum(pin, np.exp(-d2/(2*60**2)))
    patches /= len(scene.sites)
    land = nd.gaussian_filter((z > 1).astype("f4"), 12)*np.clip((F-1150)/250, 0, 1)
    T = np.log(room)*interest; Tf = T+np.log(squash)*land*(1-interest); ws = np.maximum(interest, .15)*(1-.8*land*(1-interest))
    edge = np.clip((np.abs(X)-900)/300, 0, 1)+np.clip((F-1900)/500, 0, 1)
    nf, nx = F.shape; mf, mx = int(FMAX/55)+3, int(2*XMAX/55)+3; Mf, Mx = cubic(nf, mf), cubic(nx, mx)
    J = lambda v: jnp.asarray(v, jnp.float32); h, hs, patches, T, Tf, ws, edge, pin, wT = map(J, (h, hs, patches, T, Tf, ws, edge, pin, .1+interest+land*.6))
    Ac, Bc, dAc = J(A)[:, None], J(B)[:, None], J(dA)[:, None]
    fields = lambda p: jnp.concatenate([jnp.einsum("fi,cij,xj->cfx", Mf, p*40., Mx), (jnp.log(gain)*pin)[None]])
    def parts(p):
        u, a, g = fields(p)
        jx = 1+jnp.diff(u, axis=1)[:-1]/DX; jf = 1+jnp.diff(a, axis=0)[:, :-1]/DF/dAc[:-1]
        sx = jnp.diff(a, axis=1)[:-1]/DX; sf = jnp.diff(u, axis=0)[:, :-1]/DF/dAc[:-1]
        lx, lf = jnp.log(jnp.maximum(jx, .05)), jnp.log(jnp.maximum(jf, .05)); t, tf, w, q = T[:-1, :-1], Tf[:-1, :-1], wT[:-1, :-1], ws[:-1, :-1]
        Y = Ac+a+Bc*(hs+jnp.exp(g)*(h-hs)); front = jnp.concatenate([jnp.full((1, nx), -1e4), jax.lax.cummax(Y, axis=0)[:-1]])
        r = lambda q: jnp.mean(jnp.diff(q, 2, axis=1)**2)+jnp.mean(jnp.diff(q, 2, axis=2)**2)+2*jnp.mean(jnp.diff(jnp.diff(q, axis=1), axis=2)**2)
        return dict(hide=jnp.sum(patches*jax.nn.softplus((front-Y+1.)/1.5)*1.5), room=jnp.mean(w*((lx-t)**2+(lf-tf)**2)),
                    shape=jnp.mean(q*((lx-lf)**2+1.5*sx**2+1.5*sf**2)), rough=r(p),
                    pin=jnp.mean(edge*(u/20)**2)+jnp.mean(edge*((a-a.mean(1, keepdims=True))/20)**2),
                    order=jnp.mean(jax.nn.relu(.3-jx)**2+jax.nn.relu(.25-jf)**2))
    cost = lambda p: sum(K[k]*v for k, v in parts(p).items())
    opt = optax.adam(optax.cosine_decay_schedule(.05, iters)); p = jnp.zeros((2, mf, mx)); st = opt.init(p)
    @jax.jit
    def step(p, st): c, g = jax.value_and_grad(cost)(p); d, st = opt.update(g, st); return optax.apply_updates(p, d), st, c
    for i in range(iters):
        p, st, c = step(p, st)
        if log and i % 100 == 0 or i == iters-1: print(i, round(float(c), 4), {k: round(float(v), 4) for k, v in parts(p).items()})
    return Bend(np.asarray(fields(p)))

if __name__ == "__main__":
    from scene import Scene; from paint import PANO
    solve(Scene(), Panorama(**PANO)).save(DATA/"bend.npy")
