"""Names, leader lines, title and notes. Places the names by search so they avoid each other and the sites."""
import sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scene import *; from project import *; from bend import Bend
F = "/System/Library/Fonts/Supplemental/"; BASK = F+"Baskerville.ttc"
def font(size, style="Regular"):
    for i in range(12):
        try: f = ImageFont.truetype(BASK, round(size), index=i)
        except OSError: break
        if f.getname()[1] == style: return f
    raise RuntimeError(f"Baskerville {style} not found")

def feet(d):
    a, b = d
    if a is None and b is None: return ""
    return f"to {b} ft" if a is None else f"{a} ft" if a == b else f"{a}\u2013{b} ft"

def arrange(A, size, W, H, busy, blocks=(), seed=1, rounds=40):
    """A: anchor points. size: label sizes. Returns label centres. Coordinate descent over candidate spots, several restarts."""
    n = len(A); u = W/3600; rng = np.random.default_rng(seed); C = []
    for i in range(n):
        c = [(A[i][0]+np.cos(t)*(size[i][0]*.5*abs(np.cos(t))+d*u), A[i][1]+np.sin(t)*(size[i][1]*.5+d*u)) for d in (26, 50, 85, 130, 185, 250) for t in np.linspace(0, 2*np.pi, 20, endpoint=False)]
        C.append([p for p in c if size[i][0]/2+20*u < p[0] < W-size[i][0]/2-20*u and size[i][1]/2+20*u < p[1] < H-size[i][1]/2-20*u])
    box = lambda i, p, m=0: (p[0]-size[i][0]/2-m, p[1]-size[i][1]/2-m, p[0]+size[i][0]/2+m, p[1]+size[i][1]/2+m)
    hit = lambda a, b: max(0, min(a[2], b[2])-max(a[0], b[0]))*max(0, min(a[3], b[3])-max(a[1], b[1]))
    def own(i, p):
        b = box(i, p, 4*u); x0, y0, x1, y1 = (int(max(v, 0)) for v in b); s = 60*float(busy[y0:y1+1, x0:x1+1].mean())
        s += np.hypot(p[0]-A[i][0], p[1]-A[i][1])/(55*u)+.6*(p[1] > A[i][1])
        s += sum(25 for j in range(n) if b[0]-9*u < A[j][0] < b[2]+9*u and b[1]-9*u < A[j][1] < b[3]+9*u)+sum(60 for q in blocks if hit(b, q) > 0)
        for j in range(n):                                              # a line running through another site's dot
            if j == i: continue
            v = (p[0]-A[i][0], p[1]-A[i][1]); t = np.clip(((A[j][0]-A[i][0])*v[0]+(A[j][1]-A[i][1])*v[1])/(v[0]**2+v[1]**2+1e-9), 0, 1); d0 = np.hypot(A[j][0]-A[i][0], A[j][1]-A[i][1])
            if np.hypot(A[i][0]+v[0]*t-A[j][0], A[i][1]+v[1]*t-A[j][1]) < 16*u < d0: s += 25
        return s
    O = [np.array([own(i, p) for p in C[i]]) for i in range(n)]; C = [np.array(c) for c in C]; best = None; Af = np.array(A, "f8"); Sf = np.array(size, "f8")
    near = [[j for j in range(n) if j != i and np.hypot(*(Af[i]-Af[j])) < 900*u] for i in range(n)]
    T = {(i, j): pairs(C[i], C[j], Af[i], Af[j], Sf[i], Sf[j], u) for i in range(n) for j in near[i] if j > i}
    row = lambda i, j, k: T[i, j][:, k] if i < j else T[j, i][k]
    for rs in range(12):
        P = [int(np.argmin(O[i]+rng.random(len(O[i]))*4*rs)) for i in range(n)]
        for _ in range(rounds):
            moved = False
            for i in rng.permutation(n):
                k = int(np.argmin(O[i]+sum(row(i, j, P[j]) for j in near[i])))
                if k != P[i]: P[i] = k; moved = True
            if not moved: break
        t = sum(O[i][P[i]] for i in range(n))+sum(T[i, j][P[i], P[j]] for i, j in T)
        if best is None or t < best[0]: best = (t, P)
    R = [tuple(C[i][k]) for i, k in enumerate(best[1])]
    over = sum(hit(box(i, R[i]), box(j, R[j])) > 0 for i in range(n) for j in range(i)); print("label cost", round(best[0], 1), "overlapping names", over)
    return R

@nb.njit(cache=True)
def pairs(P, Q, a, b, s, t, u):
    """Cost of every pair of spots: names overlapping, leaders crossing, a leader running through the other name."""
    def o(ax, ay, bx, by, cx, cy): return (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
    M = np.zeros((len(P), len(Q))); m = 10*u
    for i in range(len(P)):
        px, py = P[i]
        for j in range(len(Q)):
            qx, qy = Q[j]; c = 0.
            if abs(px-qx) < (s[0]+t[0])/2+m and abs(py-qy) < (s[1]+t[1])/2+m: c += 80
            if o(a[0], a[1], px, py, b[0], b[1])*o(a[0], a[1], px, py, qx, qy) < 0 and o(b[0], b[1], qx, qy, a[0], a[1])*o(b[0], b[1], qx, qy, px, py) < 0: c += 30
            h1 = h2 = False
            for k in range(12):
                w = k/12
                h1 |= abs(a[0]+(px-a[0])*w-qx) < t[0]/2 and abs(a[1]+(py-a[1])*w-qy) < t[1]/2
                h2 |= abs(b[0]+(qx-b[0])*w-px) < s[0]/2 and abs(b[1]+(qy-b[1])*w-py) < s[1]/2
            M[i, j] = c+20*h1+20*h2
    return M

def spot(S, P, fr, r, f):
    e, n = S.to_map(r, f); X, Y = P(r, f, S.exaggerate(S.height(e, n)), S.exaggerate(S.height(e, n, S.smooth()))); sc = fr["W"]/(2*fr["half"])
    return float(np.median(X)+fr["half"])*sc, float(fr["top"]-np.median(Y))*sc

def label(S, P, img, fr, title=True):
    """title=False leaves out the title, the notes and the place names, for the comparison pictures."""
    W, H = img.size; u = W/3600; name, small = font(43*u, "SemiBold Italic"), font(34*u, "Italic"); wide = font(40*u, "Italic")
    A = [spot(S, P, fr, *disc(q["r"], q["f"], q["radius"]*.6)) for q in S.sites]; M = ImageDraw.Draw(img)
    size = []
    for q in S.sites:
        a = M.textlength(q["name"], name); b = M.textlength(feet(q["depth_ft"]), small); size.append((max(a, b)+6*u, (84 if feet(q["depth_ft"]) else 46)*u))
    g = np.asarray(img.convert("L"), "f4")/255; from scipy import ndimage as nd; busy = np.abs(g-nd.gaussian_filter(g, 12*u))
    places = [(t, *spot(S, P, fr, *S.to_view(np.array([float(e)]), np.array([float(n)])))) for t, e, n in (S.c["places"] if title else [])]
    sp = lambda t: " ".join(t.upper()); blocks = []
    for t, x, y in places: w = M.textlength(sp(t), wide); blocks.append((x-w/2, y-30*u, x+w/2, y+30*u))
    C = arrange(A, size, W, H, busy, blocks)
    halo = Image.new("L", (W, H), 0); ink = Image.new("RGBA", (W, H), (0, 0, 0, 0)); h, k = ImageDraw.Draw(halo), ImageDraw.Draw(ink); cream = (255, 250, 232, 255)
    def text(x, y, t, f, fill=cream, anchor="mm", st=5): h.text((x, y), t, font=f, fill=255, anchor=anchor, stroke_width=round(st*u)); k.text((x, y), t, font=f, fill=fill, anchor=anchor)
    for q, a, c, s in zip(S.sites, A, C, size):
        e = (min(max(a[0], c[0]-s[0]/2), c[0]+s[0]/2), min(max(a[1], c[1]-s[1]/2), c[1]+s[1]/2)); r = 7*u; d = np.hypot(e[0]-a[0], e[1]-a[1])
        if d > r*1.5:
            p = (a[0]+(e[0]-a[0])*r/d, a[1]+(e[1]-a[1])*r/d); h.line([p, e], fill=190, width=max(3, round(8*u))); k.line([p, e], fill=cream, width=max(1, round(2.6*u)))
        h.ellipse([a[0]-r*1.7, a[1]-r*1.7, a[0]+r*1.7, a[1]+r*1.7], fill=200); open_ = q["measured"] < .5
        k.ellipse([a[0]-r, a[1]-r, a[0]+r, a[1]+r], fill=None if open_ else cream, outline=cream, width=max(1, round(2.6*u)))
        dep = feet(q["depth_ft"]); text(c[0], c[1]-(19*u if dep else 0), q["name"], name)
        if dep: text(c[0], c[1]+22*u, dep, small)
    for t, x, y in places: text(x, y, sp(t), wide, (232, 246, 250, 235), st=3)
    if title:
        ty, ink1, ink2 = (105*u, (38, 58, 84, 255), (52, 74, 100, 255)) if not S.c.get("horizon") else (.16*H, cream, cream)     # no hills: the title sits on the open water
        text(W-110*u, ty, S.c["title"], font(128*u, "Regular"), ink1, "rm", 0); text(W-112*u, ty+87*u, S.c["subtitle"], font(44*u, "Italic"), ink2, "rm", 0)
        for i, l in enumerate(S.c["notes"]): text(60*u, H-(len(S.c["notes"])-i)*42*u-12*u, l, font(32*u, "Italic"), (235, 240, 250, 255), "lm", 3)
    halo = halo.filter(ImageFilter.GaussianBlur(5*u)).point(lambda v: int(min(255, v*1.35)*.62))
    img = Image.composite(Image.new("RGB", (W, H), (22, 34, 58)), img.convert("RGB"), halo); img.paste(ink, (0, 0), ink); return img

if __name__ == "__main__":
    src, tag, dst = sys.argv[1:4]; S = Scene(); fr = {k: float(v) for k, v in np.load(DATA/f"frame_{tag}.npz").items()}; from paint import proj_for
    im = Image.open(src).convert("RGB"); fr["W"] = im.size[0]; label(S, proj_for(tag), im, fr, title=tag == "bent").save(dst)
