"""Mooring buoys as sites, and a check of the survey against divers' 1983 measurements of the ridges."""
import json, numpy as np; from dem import ROOT, DATA
q = {int(k): v for k, v in json.load(open(DATA/"buoys.json")).items()}; c = json.load(open(ROOT/"src/site_looe.json")); z = np.load(DATA/"raw.npz")["near"]; b = c["hires"]; out = []
for k, (e, n) in sorted(q.items()):
    if not (b[0]+30 < e < b[2]-30 and b[1]+30 < n < b[3]-30): continue
    i, j = int(b[3]-n), int(e-b[0]); w = z[i-12:i+13, j-12:j+13]
    if np.isfinite(w).mean() < .8: print("left out, not surveyed: buoy", k); continue
    if any(np.hypot(e-s["e"], n-s["n"]) < 5 for s in out): print("left out, same spot as another: buoy", k); continue
    out.append(dict(name=str(k), e=round(e, 1), n=round(n, 1), radius=12, kind="reef", depth_ft=[None, None]))
json.dump(out, open(DATA/"sites.json", "w"), indent=1); print(len(out), "buoys kept")
# Table 6.2, middle spur II: metres from the shallow end, depth of ridge top, depth of channel (Looe Key resource survey, 1983)
T = np.array([(90, 2.1, 4.9), (100, 2.4, 5.2), (110, 2.4, 5.8), (120, 3.0, 6.1), (130, 3.7, 7.3), (140, 4.6, 7.3), (150, 5.2, 7.6), (160, 5.8, 7.9), (170, 5.8, 8.2), (180, 6.1, 8.2), (190, 7.3, 8.5)])
from scipy import ndimage as nd
a = np.radians(c["look_at"]); u, v = np.array([np.cos(a), -np.sin(a)]), -np.array([np.sin(a), np.cos(a)]); r = np.arange(-150, 151, 1.); best = None
for s0 in range(-60, 61, 5):          # the table does not say where its zero is, so slide it along the reef's slope and keep the best fit
    G = []
    for t in T[:, 0]+s0:
        p = np.array([458850., 2714830.])[:, None]+u[:, None]*r+v[:, None]*t; y = -nd.map_coordinates(np.nan_to_num(z), [b[3]-p[1]-.5, p[0]-b[0]-.5], order=1); G.append(np.percentile(y, [15, 85]))
    G = np.array(G); e = np.abs(G-T[:, 1:]).mean()
    if best is None or e < best[0]: best = (e, s0, G)
print("ridge top / channel depth, divers 1983 then survey 2016 (m):"); [print(f"  {t[0]:.0f} m  {t[1]:.1f} / {t[2]:.1f}   {g[0]:.1f} / {g[1]:.1f}") for t, g in zip(T, best[2])]; print("mean difference", best[0].round(2), "m; ridge height", (T[:, 2]-T[:, 1]).mean().round(2), "vs", np.diff(best[2]).mean().round(2))
