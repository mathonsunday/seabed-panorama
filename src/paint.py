"""Paint the panorama. What is measured and what is invented is listed in the README."""
import sys, time, numpy as np
from scipy import ndimage as nd
from PIL import Image
from scene import *; from project import *; from raster import *; from bend import Bend; from brush import *

PANO = dict(near=44, far=15, span=2300)
rgb = lambda s: np.array([int(s[i:i+2], 16)/255 for i in (0, 2, 4)])
ramp = lambda t, stops: np.stack([np.interp(t, [a for a, _ in stops], [rgb(c)[k] for _, c in stops]) for k in range(3)], -1)
mix = lambda a, b, t: a+(b-a)*t[..., None]
sm = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))

def noise(e, n, size, seed, oct=4, rot=0., stretch=1.):
    """Smooth random field over the ground, 0..1-ish, centred on .5."""
    r = np.random.default_rng(seed); g = r.random((256, 256)).astype("f4"); c, s = np.cos(rot), np.sin(rot); o = 0; w = 0
    x, y = (e*c+n*s)/size, (-e*s+n*c)/size/stretch
    for k in range(oct): o = o+bil(g, y*2**k+17*k, x*2**k+31*k, True)*.5**k; w += .5**k
    return o/w

@nb.njit(cache=True, parallel=True, fastmath=True)
def shadow(z, res, dx, dy, rise, reach):
    """How far each cell sits below a sun ray (metres), for soft-edged cast shadows."""
    H, W = z.shape; o = np.zeros((H, W), np.float32)
    for i in nb.prange(H):
        for j in range(W):
            m = 0.; t = 1.5
            while t*res < reach:
                y = int(i+dy*t); x = int(j+dx*t)
                if y < 0 or x < 0 or y >= H or x >= W: break
                m = max(m, z[y, x]-z[i, j]-rise*t*res); t *= 1.09
            o[i, j] = m
    return o

def paint(S, P, W=1800, aspect=1.5, seed=7, kelp=True, below=150, strokes=True):
    rng = np.random.default_rng(seed); q = W/4500; t0 = time.time(); bent = getattr(P, "bend", None) is not None
    half, top = frame(S, P, aspect, below=below); v = view(S, P, W=W, aspect=aspect, half=half, y0=top, step=max(1., 1800/W)); H = v["H"]; sc = v["sc"]
    v = {k: (a.astype('f4') if k in 'rfz' else a) for k, a in v.items() if k not in 'XYIJ'}      # drop the mesh; only the per-pixel record is needed
    # sea surface: its own mesh at height zero, out to the horizon
    fs = np.concatenate([np.arange(0, 3000, 12.), np.geomspace(3000, 8900, 80)])[:, None]; xs = np.linspace(-half*1.2, half*1.2, 260)[None]
    sR = P.r_of(xs, fs); zero = np.zeros(np.broadcast_shapes(sR.shape, fs.shape)); sX, sY = P(sR, np.minimum(fs, 8900), zero, zero)
    sZ, _, _ = draw(np.broadcast_to(sX, zero.shape).astype("f8"), np.broadcast_to(sY, zero.shape).astype("f8"), np.broadcast_to(fs, zero.shape).astype("f8"), W, H, sc, -half, top)
    # ---- facts about the ground, computed on the map grid
    g = S.z*np.where(S.z < 0, S.c["ve_sea"], S.c["ve_land"]); res = S.res
    rough = np.sqrt(nd.gaussian_filter((S.z-nd.gaussian_filter(S.z, 6/res))**2, 7/res)); rock = sm(rough+.10*(nd.gaussian_filter(rng.random(rough.shape), 5)-.5)*17, .16, .55)*(S.z < 0)
    L = -.72*S.rt+.42*(-S.fw); L = L/np.hypot(*L)                       # sun: from the left and a little behind the viewer
    sh = np.exp(-shadow(g, res, L[0], -L[1], .62, 260.)/2.2); sh = nd.gaussian_filter(sh, 1.1)
    cav = np.clip((g-nd.gaussian_filter(g, 9/res))/7, -1, 1)*.6+np.clip((g-nd.gaussian_filter(g, 28/res))/22, -1, 1)*.6
    coral = S.c["style"] == "coral"; high = S.z-nd.gaussian_filter(S.z, 11/res); low = S.z-nd.gaussian_filter(S.z, 22/res)
    if coral: deep = sm(-S.z, 8.5, 12); rock = sm(rough, .16-.09*deep, .42-.22*deep)*sm(high, -.45+.3*deep, .05+.02*deep)*(S.z < 0)                   # coral covers the ridges; the channels between are sand
    weed = nd.gaussian_filter(sm(low, -.10, .10), 2/res)*sm(-S.z, 1.6, 2.6)*(1-sm(-S.z, 7, 9))*(1-sm(nd.gaussian_filter(S.z, 12/res)-nd.gaussian_filter(S.z, 90/res), .25, .6))*(1-nd.gaussian_filter(sm(rough, .16, .42), 25/res)) if coral else S.z*0
    dc = nd.distance_transform_edt(S.z < 0)*res if (S.z >= 0).any() else S.z*0+1e4
    rock, sh, cav, dc, weed = (t.astype('f4') for t in (rock, sh, cav, dc, weed)); okm = nd.gaussian_filter(S.ok.astype('f4'), 3); hz = max(np.argmax(np.isfinite(sZ[:, W*3//4])), 1)/H; full_sZ = sZ
    def shade(a, b):
        """Colours for picture rows a to b. Working in strips keeps memory use low."""
        r, f, z, m, sZ, Zv = (t[a:b] for t in (v['r'], v['f'], v['z'], v['mask'], full_sZ, v['Z'])); r0, f0, z0 = (np.nan_to_num(t).astype('f8') for t in (r, f, z)); e, n = S.to_map(r0, f0)
        look = lambda a, o=1: S.look(a.astype("f4"), e, n, o)
        bx_ = S.c["hires"]; inside = sm(np.minimum.reduce([e-bx_[0], bx_[2]-e, n-bx_[1], bx_[3]-n]), 0, 150)
        R, SH, CV, OK = look(rock)*inside, 1+(look(sh)-1)*inside, look(cav)*inside, look(okm)*inside
        # ---- slopes, with invented granite joints added on rough rock
        def slope(d): return ((S.height(e+d, n)-S.height(e-d, n))/(2*d), (S.height(e, n+d)-S.height(e, n-d))/(2*d))
        ve = np.where(z0 < 0, S.c["ve_sea"], S.c["ve_land"]); zx, zy = slope(1.8); bx, by = slope(14.); wide = sm(f0, 1500, 3000); zx, zy = zx*(1-wide)+bx*wide, zy*(1-wide)+by*wide
        crack = lambda a, k, sd: 1-np.abs(2*noise(e+z0*.8, n+z0*.5, a, sd, 3, k, 2.6)-1)
        j1 = noise(e, n, 3.4, 3, 3)*1.1+noise(e, n, 1.3, 4, 2)*.5 if coral else crack(7., .75, 3)*.6+crack(3., 2.2, 4)*.4; land = z0 > .6; steep = np.hypot(zx, zy); cliff = land*sm(steep, .55, 1.1)
        jy, jx = np.gradient(nd.gaussian_filter(j1, .8)); amp = 5.5*(R*.8+cliff*.6)/max(q, .3)*.55
        nx, ny = -zx*ve, -zy*ve; up = 1/np.sqrt(1+nx**2+ny**2)
        lam = (nx*L[0]*.78+ny*L[1]*.78+.62)*up+(-jx*1.0-jy*.6)*amp*.35
        lit = np.clip(lam, 0, 1.3)*(.35+.65*SH); sky = np.clip(.62+.38*up+.42*CV, .15, 1.25)
        d = np.maximum(-z0, 0); ns = noise(e, n, 60, 11); nf = noise(e, n, 9, 12)
        # ---- seabed colour
        sand = ramp(d, [(0, "e6d6a8"), (8, "cfd3ab"), (25, "a5cbbb"), (45, "8fbcc0"), (80, "5b91b0"), (150, "34578f"), (400, "231f52")])
        sand *= (1+.10*(ns-.5)+.05*np.sin((n*.8+e*.35+18*noise(e, n, 45, 5))/2.6)*(1-R)*sm(OK, .4, .9)*sm(-d, -60, -20))[..., None]
        life = noise(e, n, 16, 21); hue = noise(e, n, 38, 22)
        stone = ramp(d, [(0, "b99a72"), (12, "a88a6c"), (30, "877f78"), (55, "5f7288"), (90, "425b86"), (200, "2a2f66")])
        stone = mix(stone, ramp(hue, [(.35, "c06a4e"), (.5, "b98a4a"), (.65, "a85f78")]), .85*sm(life, .42, .66)*np.exp(-d/55)*np.clip(up*1.4-.2, 0, 1))
        stone = mix(stone, rgb("7d8a4a")*np.ones(3), .45*sm(noise(e, n, 25, 23), .5, .7)*np.exp(-(d/16)**2))
        sea = mix(sand, stone, np.clip(R*1.1+sm(steep, .5, 1.)*.7*(d > 3), 0, 1))
        if coral:                                         # colours follow the sanctuary's aerial photos of the reef
            sand = ramp(d, [(0, "f4e6bd"), (1.6, "ecdfb6"), (3, "bfe3cb"), (5.5, "7dd3c8"), (8.5, "45b9c0"), (12, "2a98b2"), (18, "1f6f9c"), (32, "1b3a78")])*(1+.14*(ns-.5)+.10*(nf-.5))[..., None]
            stone = ramp(d, [(0, "a98452"), (2.2, "9c7d47"), (4, "7d7f48"), (6.5, "527556"), (9, "3b6f6a"), (13, "2a5c74"), (20, "234c78")])
            stone = mix(stone, ramp(hue, [(.35, "b59a4a"), (.5, "96604a"), (.65, "80608a")]), .45*sm(life, .5, .72)*np.exp(-d/8)); stone = stone*(1+.35*(noise(e, n, 5, 24, 2)-.5))[..., None]
            sea = mix(sand, ramp(d, [(0, "7d7a45"), (3, "4f6b4a"), (6, "2f6560"), (10, "285a6c")]), .82*sm(look(weed)*inside+.5*(noise(e, n, 30, 25)-.5), .38, .62)*OK*sm(f0, 780, 980)*(1-sm(f0, 1350, 1750)))
            sea = mix(sea, stone, np.clip(R*1.15, 0, 1))
        # ---- land colour
        grass = mix(ramp(ns, [(.3, "a08d5c"), (.5, "c4ad74"), (.7, "b39a66")]), rgb("7f7a50")*np.ones(3), .8*sm(noise(e, n, 55, 31), .45, .62)); grass = mix(grass, rgb("47523a")*np.ones(3), .85*(sm(canopy(e, n, True), .1, .6) if land.any() else 0*z0))
        grass = mix(grass, rgb("8d8a68")*np.ones(3), .7*sm(f0, 1800, 3300)); grass = mix(grass, rgb("cdb58f")*np.ones(3), cliff)
        beach = land*sm(-z0, -3.5, -1.8)*(1-sm(steep, .12, .3)); grass = mix(grass, rgb("f0e2bd")*np.ones(3), beach)
        base = np.where(land[..., None], grass, sea)
        warm, cool = rgb("fff0d2")*1.22, np.where(land[..., None], rgb("9fb0cf"), rgb("6f9fd0"))*.80
        col = base*(warm*lit[..., None]*.78+cool*sky[..., None]*.60)
        glow = np.exp(-d/14)*(z0 < 0)*(.10+.16*sm(np.abs(2*noise(e, n, 11, 41, 2)-1)*-1, -.16, 0))*np.clip(lit, 0, 1); col = col+glow[..., None]*rgb("d8fff0")
        col = mix(col, ramp(d, [(0, "9fe0d4"), (30, "5fb0c0"), (80, "2f6ea8"), (200, "1c2a6a")]), (1-np.exp(-d/75))*(.15 if coral else .42)*(z0 < 0))
        # distance haze on land
        col = mix(col, rgb("c3d2dc")*np.ones(3), .62*sm(f0, 1500, 4300)*land)
        col = mix(col, rgb("16407c" if coral else "1b1d4e")*np.ones(3), .97*(sm(d, 17, 30) if coral else sm(-f0, -330, -170))*(z0 < 0))       # the near canyon falls away into the dark
        # ---- sky and sea surface
        yy = np.arange(a, b)[:, None]/H*np.ones((1, W)); xx = np.arange(W)[None]/W*np.ones((b-a, 1))
        cl = noise(xx*900, yy*2600, 130, 51, 5); skyc = ramp(yy/hz, [(0, "8fb4cf"), (.55, "c5d8dc"), (1, "f6ead0")]); skyc = mix(skyc, rgb("fffaf0")*np.ones(3), .75*sm(cl, .52, .70))
        img = np.where(m[..., None], col, skyc)
        under = np.isfinite(sZ) & (~m | (sZ < Zv-.5)); sf = np.where(under, sZ, 0); X = (np.arange(W)+.5)/sc-half; sr = X[None]*(getattr(P, "D")+np.minimum(sf, 8900))/P.D
        se, sn = S.to_map(sr, sf); swell = noise(se, sn, 90, 61, 4, .3, .35)
        veil = under*(.96*sm(sf, 1450, 2500)); surf_c = ramp(sf, [(1200, "4f9fb0"), (2300, "4488ac"), (5000, "7fb0c6"), (20000, "cfdcd8")])*(1+.22*(swell-.5))[..., None]
        surf_c = mix(surf_c, rgb("fff6e0")*np.ones(3), .30*sm(swell, .60, .74)*sm(sf, 1300, 2600)*(1-.8*sm(sf, 3000, 7000))); img = mix(img, surf_c, veil)
        # surf where rock and sand meet the sea
        shore = look(dc); foam = (z0 < .9)*np.exp(-shore/5.)*sm(noise(e, n, 7, 71), .33, .55)+.55*(z0 < 0)*np.exp(-((shore-13)/3.)**2)*sm(noise(e, n, 12, 72), .47, .6)
        img = mix(img, rgb("ffffff")*np.ones(3), np.clip(foam*inside*m, 0, .92)); img = np.clip(img, 0, 1).astype("f4")
        return img, veil > .5, under
    img = np.empty((H, W, 3), 'f4'); wet = np.empty((H, W), bool); under = wet.copy(); m = v['mask']; pad = 6
    for a in range(0, H, 200):
        b = min(a+200, H); lo, hi = max(a-pad, 0), min(b+pad, H); out = shade(lo, hi)
        for t, o in zip((img, wet, under), out): t[a:b] = o[a-lo:b-lo]
    print("underpainting", round(time.time()-t0, 1)); info = dict(v=v, half=half, top=top, bent=bent, H=H, sc=sc, sZ=sZ)
    if not strokes: return img, info
    # ---- strokes follow the forms: along edges in the picture, level on the sea and in the sky
    lum = nd.gaussian_filter(img.mean(2), 2.2*q+.6); gy, gx = np.gradient(lum); w = 7*q+1; Jxx, Jyy, Jxy = (nd.gaussian_filter(a, w) for a in (gx*gx, gy*gy, gx*gy)); ang = .5*np.arctan2(2*Jxy, Jxx-Jyy)+np.pi/2
    calm = wet | (~m & ~under); ang = np.where(calm, 0., ang); out = repaint(img, ang, q, rng, long=np.where(calm, 1.8, 1.))
    out = out*.72+img*.28
    plants(S, P, v, out, rng, q, top, half, S.sites, rough, kelp); print("strokes", round(time.time()-t0, 1))
    g_ = out.mean(2, keepdims=True); out = g_+(out-g_)*1.12; out = out+.10*(out-.5)*(1-np.abs(2*out-1))      # a touch more colour and contrast
    grain = nd.gaussian_filter(rng.normal(0, 1, (H, W)), .8)*.018; out = np.clip(out+grain[..., None], 0, 1)
    return out, info

_T = {}
def canopy(e, n, share=False):
    """Mapped tree height in metres at a point, or the share of nearby ground under trees."""
    if not _T: d = np.load(DATA/"trees.npz"); _T.update(h=d["h"], c=nd.gaussian_filter((d["h"] > 3).astype("f4"), 2.5), b=d["box"], res=float(d["res"]))
    b, q = _T["b"], _T["res"]; return bil(_T["c" if share else "h"], (b[3]-n)/q-.5, (e-b[0])/q-.5)

def place(S, P, v, r, f, h=None):
    e, n = S.to_map(r, f); g = S.exaggerate(S.height(e, n)); hs = S.exaggerate(S.height(e, n, S.smooth())); X, Y = P(r, f, g, hs)
    return (X-v["x0"])*v["sc"], (v["y0"]-Y)*v["sc"], e, n

def plants(S, P, v, out, rng, q, top, half, sites, rough, kelp):
    """Trees on land and kelp on shallow rough rock. Positions are invented within those zones."""
    k = P.base(1000.)[0] if hasattr(P, "base") else P.D/(P.D+1000); sc = v["sc"]; Z = v["Z"].astype("f8")
    if S.c["style"] == "coral": return
    N = 300000; f = rng.uniform(700, S.c["depth_far"]-50, N); r = rng.uniform(-1, 1, N)*half*1.1*(P.D+f)/P.D; keep = rng.random(N) < ((P.D+f)/(P.D+S.c["depth_far"])) # even spacing on the ground
    f, r = f[keep], r[keep]; x, y, e, n = place(S, P, v, r, f); z = S.height(e, n); t = canopy(e, n)
    keep = (z > 1.5) & (t > 2.5); o = np.argsort(-f[keep]); x, y, f, z, t = (a[keep][o] for a in (x, y, f, z, t)); m = len(x); s = P.D/(P.D+f)*sc*np.clip(t, 5, 20)*.58*rng.uniform(.8, 1.2, m)
    hz = sm(f, 1500, 4000)[:, None]*.55; dark, mid, lite = (c+(rgb("b9c9cf")-c)*hz for c in (rgb("26352a"), rgb("38492f"), rgb("5f6f42")))
    def dab(dx, dy, L, w, a, c, op): lay(out, np.stack([x+dx*s, y+dy*s, L*s, w*s, np.full(m, a)+rng.normal(0, .2, m), np.zeros(m), np.full(m, op), rng.random(m), f], 1), (c*rng.uniform(.85, 1.15, (m, 1))).astype("f4"), Z, 25.)
    dab(.35, .05, 1.5, .55, .1, dark*.8, .55); dab(0, -.45, 1.25, .95, 1.5, dark, .92); dab(-.08, -.62, 1.0, .7, 1.2, mid, .85); dab(-.2, -.8, .6, .36, .5, lite, .8)
    if not kelp: return
    N = 60000; f = rng.uniform(150, 1650, N); r = rng.uniform(-1, 1, N)*half*1.05*(P.D+f)/P.D; x, y, e, n = place(S, P, v, r, f); z = S.height(e, n); R = S.look(rough.astype("f4"), e, n)
    keep = (z < -4) & (z > -26) & ((R > .17) | ((S.look(S.ok.astype("f4"), e, n) < .5) & (z > -16))) & (rng.random(N) < sm(noise(e, n, 70, 91, 3), .43, .58)*.9)
    for s in sites: keep &= ~((np.hypot(r-s["r"], f-s["f"]) < s["radius"]*1.15) & (s["kind"] != "reef")) # leave named pinnacles, walls and sand clear
    o = np.argsort(-f[keep]); r, f, x, y, z = (a[keep][o] for a in (r, f, x, y, z)); zero = np.zeros(len(r)); X, Y = P(r, f, zero, zero); yt = (top-Y)*sc
    A, B = [], []; put = lambda *a: A.append(a)
    for i in range(len(r)):
        ph, hgt = rng.uniform(0, 6.3), (y[i]-yt[i])*rng.uniform(.72, 1.); M = max(4, int(hgt/(6*q+.6))); c = rgb("6a6224")*rng.uniform(.75, 1.2)+np.array([.10, .10, .01])*rng.random()
        t = np.linspace(0, 1, M); px = x[i]+10*q*t**2.2+2.2*q*np.sin(ph+t*5); py = y[i]-hgt*t
        for j in range(M-1):
            a = np.arctan2(py[j+1]-py[j], px[j+1]-px[j]); L = np.hypot(py[j+1]-py[j], px[j+1]-px[j])*1.6; cc = c*(.55+.75*t[j]); sd = 1 if (j+i) % 2 else -1
            put(px[j], py[j], L, 1.1*q+.35, a, 0, .55, rng.random(), f[i]); B.append(cc)
            put(px[j]+sd*2.4*q, py[j], 7*q+.5, 1.9*q+.35, a+sd*rng.uniform(.4, .9), .1*sd, .55*(.5+.5*t[j]), rng.random(), f[i]); B.append(cc*rng.uniform(.95, 1.4))
        for _ in range(4): put(px[-1]+rng.normal(7, 7)*q, py[-1]+rng.normal(0, 1.8)*q, rng.uniform(7, 17)*q, 2.0*q+.4, rng.normal(.05, .18), .05, .6, rng.random(), f[i]); B.append(rgb("a88a35")*rng.uniform(.75, 1.25))
    if A: lay(out, np.array(A, "f8"), np.clip(np.array(B), 0, 1).astype("f4"), Z, 14.)
    print("kelp plants", len(r), "trees", m)

def proj_for(tag): return Panorama(bend=Bend.load(DATA/"bend.npy"), **PANO) if tag == "bent" else Camera(D=2000, H=1000)

if __name__ == "__main__":
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 1800; tag = sys.argv[2] if len(sys.argv) > 2 else "bent"; S = Scene()
    im, i = paint(S, proj_for(tag), W); np.savez(DATA/f"frame_{tag}.npz", half=i["half"], top=i["top"], W=W, H=i["H"])
    Image.fromarray((im*255).astype("u1")).save(OUT/f"paint_{tag}.png")
