"""Everything after the downloads, in order. python build.py [lobos|looe] [width]"""
import os, subprocess, sys, time; from pathlib import Path
here = Path(__file__).parent; site = sys.argv[1] if len(sys.argv) > 1 else "lobos"; W = sys.argv[2] if len(sys.argv) > 2 else "3600"
data, out = here.parent/"data"/site, f"../out/{site}"; [p.mkdir(parents=True, exist_ok=True) for p in (data, here/out)]
prepare = {"lobos": [["fetch_trees.py"], ["register_map.py"], ["make_sites.py"]], "looe": [["fetch_looe.py"], ["make_sites_looe.py"]]}[site]
have = {"fetch_trees.py": data/"trees.npz", "fetch_looe.py": data/"raw.npz"}
for a in (*prepare, ["bend.py"], ["measure.py"], ["paint.py", W, "bent"], ["labels.py", f"{out}/paint_bent.png", "bent", f"{out}/panorama.png"], ["paint.py", W, "camera"], ["compare.py"]):
    if a[0] in have and have[a[0]].exists(): continue
    t = time.time(); print("==", *a, flush=True); subprocess.run([sys.executable, *a], cwd=here, check=True, env={**os.environ, "SITE": site}); print(f"   {time.time()-t:.0f} s", flush=True)
