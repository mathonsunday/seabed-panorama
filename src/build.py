"""Everything after the downloads, in order. python build.py [width]"""
import subprocess, sys, time; from pathlib import Path
here = Path(__file__).parent; (here.parent/"out").mkdir(exist_ok=True); W = sys.argv[1] if len(sys.argv) > 1 else "3600"
first = [] if (here.parent/"data/trees.npz").exists() else [["fetch_trees.py"]]
for a in (*first, ["register_map.py"], ["make_sites.py"], ["bend.py"], ["measure.py"], ["paint.py", W, "bent"], ["labels.py", "../out/paint_bent.png", "bent", "../out/panorama.png"], ["paint.py", W, "camera"], ["compare.py"]):
    t = time.time(); print("==", *a, flush=True); subprocess.run([sys.executable, *a], cwd=here, check=True); print(f"   {time.time()-t:.0f} s", flush=True)
