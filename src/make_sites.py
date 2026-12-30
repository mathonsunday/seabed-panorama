"""Place the Point Lobos dive sites on the grid.

Pixel positions were read off the reserve's printable dive map. The map is north-up; its scale and
origin come from matching its seabed texture to the survey (register_map.py). Depths are the map's own,
in feet, and are not used in the fit, so comparing them with the survey is a real check."""
import json, numpy as np
from pyproj import Transformer
from dem import ROOT, build
T = Transformer.from_crs(4326, 26910, always_xy=True)
# name, px, py, shallowest ft, deepest ft, kind, radius m
S = [("Worm Patch",560,816,30,30,"sand",15),("Sand Channel",554,706,30,70,"sand",30),("Middle Reef",579,721,None,None,"reef",30),
("Hole-in-the-Wall",533,663,60,60,"reef",15),("Lone Metridium",499,608,None,None,"reef",15),("Rock Garden",428,570,40,90,"reef",35),
("Sea Mount",516,566,None,None,"reef",15),("Three Sisters",419,516,70,115,"pinnacle",25),("Granite Point Wall",630,604,55,70,"wall",30),
("Beto's Reef",502,497,90,120,"reef",25),("Q-Tip",592,444,100,100,"reef",12),("Barn",662,460,40,75,"pinnacle",30),
("Crossroads",584,340,None,None,"reef",20),("Wall Street",604,238,80,130,"wall",30),("Thumbs Up",679,288,50,100,"pinnacle",35),
("Twin Peaks",285,353,None,170,"pinnacle",25),("The Road",374,397,None,None,"pinnacle",25),("Shortcut Reef",323,480,None,None,"pinnacle",25),
("Great Pinnacle",242,424,42,160,"pinnacle",35),("Taco",302,533,60,80,"reef",20),("Marco's Pinnacle",251,549,7,100,"pinnacle",35),
("Bluefish Secret Pass",271,610,60,60,"sand",15),("Bluefish Cove",245,703,None,None,"sand",45),("Montana",502,230,110,170,"pinnacle",35),
("Coal Chute Cavern",724,789,None,None,"cave",15),("Boat Ramp",480,885,None,None,"shore",10)]
gp = T.transform(-(121+56.616/60), 36+31.513/60); wp = T.transform(-121.939561, 36.521187)
mx = (wp[0]-gp[0])/(560-242); my = (gp[1]-wp[1])/(816-424)
def place(px, py):
    e0,n0,sx,sy,k = json.load(open(ROOT/"data/map_fit.json"))
    return e0+(px-400)*sx+(py-450)*k, n0-(py-450)*sy+(px-400)*k
if __name__ == "__main__":
    print("metres per map pixel, east-west and north-south:", round(mx,3), round(my,3))
    out = []
    print("published GPS vs registered map, m:", [tuple(round(a-b) for a,b in zip(place(*p),g)) for p,g in (((242,424),gp),((560,816),wp))])
    c = json.load(open(ROOT/"src/site_lobos.json")); p = ROOT/"data/site_lobos.npz"; res = 1.5; b0 = c["hires"]
    if p.exists(): z, sv = (np.load(p)[k] for k in ("z", "ok"))
    else: z, sv, _ = build(b0, res); np.savez(p, z=z, ok=sv)
    print(f"{'site':22}{'stated ft':>12}{'survey ft within radius':>26}{'surveyed':>10}")
    for n,px,py,a,b,k,R in S:
        e, nn = place(px, py); i, j = np.mgrid[:z.shape[0], :z.shape[1]]
        m = np.hypot(b0[0]+(j+.5)*res-e, b0[3]-(i+.5)*res-nn) <= R; w = z[m]*-3.2808; lo, hi = np.percentile(w, [1, 99]); share = sv[m].mean()
        ok = "no stated depth" if a is None and b is None else "not enough survey" if share < .5 else "ok" if lo-15 <= (a if a is not None else b) and (b if b is not None else a) <= hi+15 else "DIFFERS"
        print(f"{n:22}{str(a)+'-'+str(b):>12}{lo:14.0f}{hi:8.0f}{share:12.2f}   {ok}")
        out.append(dict(name=n, e=round(e,1), n=round(nn,1), radius=R, kind=k, depth_ft=[a,b]))
    json.dump(out, open(ROOT/"data/sites.json","w"), indent=1)
