"""Brush strokes. Each is a soft-ended, slightly curved dab with bristle streaks, laid over what is there."""
import numpy as np, numba as nb

@nb.njit(cache=True, fastmath=True)
def lay(img, S, C, Z=None, tol=0.):
    """S: x, y, length, width, angle, curve, opacity, seed[, distance]. C: colours 0..1. Order = painting order."""
    H, W = img.shape[:2]
    for k in range(S.shape[0]):
        x, y, L, w, th, cv, op, sd = S[k, :8]; c, s = np.cos(th), np.sin(th); R = .5*L+w
        x0, x1 = max(0, int(x-R)), min(W-1, int(x+R)+1); y0, y1 = max(0, int(y-R)), min(H-1, int(y+R)+1)
        for j in range(y0, y1+1):
            for i in range(x0, x1+1):
                dx = i-x; dy = j-y; u = (dx*c+dy*s)/(.5*L); v = -dx*s+dy*c-cv*L*(u*u-.33)
                q = abs(v)/(.5*w)
                if q >= 1 or abs(u) >= 1: continue
                if Z is not None and Z[j, i] < S[k, 8]-tol: continue
                b = .72+.28*np.sin(v/w*17+sd*6.28)*np.sin(v/w*9.7+sd*31)
                a = op*b*min(1., (1-q)*2.2)*min(1., (1-abs(u))*3.)
                for m in range(3): img[j, i, m] += a*(C[k, m]-img[j, i, m])

def repaint(under, angle, scale, rng, layers=((46, 12, .55), (24, 7, .6), (13, 4, .65), (8, 2.4, .6)), jitter=.035, detail=None, long=None):
    """Rebuild a picture out of strokes, broad ones first and fine ones where there is detail."""
    from scipy import ndimage as nd
    H, W = under.shape[:2]; out = nd.gaussian_filter(under, (6*scale, 6*scale, 0)).astype("f4")
    lum = under.mean(2); busy = nd.gaussian_filter(np.abs(lum-nd.gaussian_filter(lum, 5*scale)), 4*scale); busy = np.clip(busy/.035, 0, 1)
    for n, (L, w, op) in enumerate(layers):
        L, w = L*scale, max(w*scale, 1.3); step = max(w*.75, 1.); m = int(H*W/(step*step*2.2))
        x, y = rng.uniform(0, W-1, m), rng.uniform(0, H-1, m); i, j = x.astype(int), y.astype(int)
        keep = rng.random(m) < (1 if n < 2 else (.12+.88*busy[j, i])); x, y, i, j = x[keep], y[keep], i[keep], j[keep]; m = len(x)
        src = nd.gaussian_filter(under, (w*.35, w*.35, 0)); C = src[j, i]*(1+rng.normal(0, jitter, (m, 1)))+rng.normal(0, jitter*.35, (m, 3))
        l = L*rng.uniform(.6, 1.3, m)*(1 if long is None else long[j, i])
        S = np.stack([x, y, l, w*rng.uniform(.7, 1.3, m), angle[j, i]+rng.normal(0, .16, m), rng.normal(0, .06, m), np.full(m, op), rng.random(m)], 1)
        lay(out, S.astype("f8"), np.clip(C, 0, 1).astype("f4"))
    return out
