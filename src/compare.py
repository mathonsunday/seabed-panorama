"""The side-by-side: the same ground drawn by an ordinary camera with plain shading, and the bent painting."""
import json, sys; from labels import *; from raster import view; from paint import proj_for
W = 2400; S = Scene(); C = proj_for("camera"); v = view(S, C, W=W); H = v["H"]
e, n = S.to_map(np.nan_to_num(v["r"]), np.nan_to_num(v["f"])); d = 3.; z = np.nan_to_num(v["z"])
zx, zy = (S.height(e+d, n)-S.height(e-d, n))/(2*d)*2, (S.height(e, n+d)-S.height(e, n-d))/(2*d)*2
s = np.clip((zx*.6*S.rt[0]*-1+zy*-.45+.66)/np.sqrt(1+zx**2+zy**2), 0, 1)[..., None]; t = np.clip(-z/90, 0, 1)[..., None]
c = np.where((z > 0)[..., None], [150, 160, 110], (1-t)*np.array([170, 205, 190])+t*np.array([20, 60, 110]))*(.35+.8*s); c[~v["mask"]] = 225
plain = Image.fromarray(c.clip(0, 255).astype("u1")); m = json.load(open(ROOT/"data/measure.json")); fr = dict(half=v["x0"]*-1, top=v["y0"], W=W)
def pair(a, b, ta, tb, path):
    cap = 120; o = Image.new("RGB", (2*W+40, H+cap), (247, 243, 234)); g = ImageDraw.Draw(o)
    for x, im, t in ((0, a, ta), (W+40, b, tb)): o.paste(im.resize((W, H), 3), (x, cap)); g.text((x+20, cap/2), t, font=font(58), fill=(34, 48, 70), anchor="lm")
    o.save(path, quality=92)
pc = lambda k: f'on average {100*m[k]["mean"]:.1f}% of each site is visible, at worst {100*m[k]["worst"]:.0f}%'
bent = Image.open(ROOT/"out/panorama.png"); A, B = pc("ordinary camera, 1000 m up"), pc("panorama view, bent")
pair(label(S, C, plain, fr, False), bent, "Ordinary render: "+A, "Bent and painted: "+B, ROOT/"out/compare.jpg")
cam = Image.open(ROOT/"out/paint_camera.png"); f2 = {k: float(x) for k, x in np.load(ROOT/"data/frame_camera.npz").items()}
pair(label(S, C, cam, f2, False), bent, "Ordinary camera, painted: "+A, "Bent and painted: "+B, ROOT/"out/compare_painted.jpg")
