"""How much of each site a picture shows, and what the bend costs. Writes data/measure.json."""
import json, sys; from raster import *; from scene import *; from project import *; from bend import Bend, XMAX; from paint import PANO

S = Scene(); B = Bend.load(ROOT/"data/bend.npy"); out = {}
views = {"ordinary camera, 1000 m up": Camera(2000, 1000), "ordinary camera, 1500 m up": Camera(2000, 1500), "ordinary camera, 2500 m up": Camera(2000, 2500), "ordinary camera, 4000 m up": Camera(2000, 4000),
         "panorama view, no bend": Panorama(**PANO), "panorama view, bent": Panorama(bend=B, **PANO)}
for nm, P in views.items():
    v = view(S, P, W=1200); H = v["H"]; sh = [visible_share(S, P, v, *disc(q["r"], q["f"], q["radius"])) for q in S.sites]; s = [a[0] for a in sh]
    ys = [(v["y0"]-a[2])*v["sc"]/H for a in sh]; n = np.isfinite(v["r"]); area = 0
    for q in S.sites: area += (n & (np.hypot(np.nan_to_num(v["r"])-q["r"], np.nan_to_num(v["f"])-q["f"]) < q["radius"])).sum()
    out[nm] = dict(mean=round(float(np.mean(s)), 3), worst=round(min(s), 2), worst_site=S.sites[int(np.argmin(s))]["name"], site_area_pct=round(100*area/(1200*H), 2), shares={q["name"]: round(a, 2) for q, a in zip(S.sites, s)})
    o = out[nm]; print(f'{nm:28} mean {o["mean"]:.3f}  worst {o["worst"]:.2f} ({o["worst_site"]})  sites fill {o["site_area_pct"]}% of picture')
# distortion of the bend itself, over the sea floor in the picture
P = views["panorama view, bent"]; x, f = np.meshgrid(np.arange(-700, 701, 5.), np.arange(0, 1500, 5.)); u, a, _ = B.at(x, f); A = P.base(f)[1]
Yf = np.gradient(A+a, axis=0)/np.gradient(A, axis=0); Xx = np.gradient(x+u, axis=1)/5
g = lambda q: [round(float(t), 2) for t in np.percentile(q, [5, 50, 95])]
r = np.array([[q["r"], q["f"]] for q in S.sites]); p0 = [views["panorama view, no bend"](*r.T, np.zeros(len(r)), np.zeros(len(r))), P(*r.T, np.zeros(len(r)), np.zeros(len(r)))]
flips = [int(sum(np.sign(p0[0][k][i]-p0[0][k][j]) != np.sign(p0[1][k][i]-p0[1][k][j]) for i in range(len(r)) for j in range(i))) for k in (0, 1)]
out["bend"] = dict(stretch_across=g(Xx), stretch_up=g(Yf), least_up=round(float(Yf.min()), 2), least_across=round(float(Xx.min()), 2), pairs=len(r)*(len(r)-1)//2, left_right_swaps=flips[0], near_far_swaps=flips[1]); print(out["bend"])
json.dump(out, open(ROOT/"data/measure.json", "w"), indent=1)
