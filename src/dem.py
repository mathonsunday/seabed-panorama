"""Elevation for the site, UTM 10N metres, row 0 = north, heights NAVD88 (0 is close to sea level).

Detail comes from NOAA's 2013 California land+sea merge (CSUMB sonar + coastal lidar, 1 m cells, with
holes where nothing was measured). Holes and far hills come from NOAA's 2023 1/9 arc-second model."""
import logging; logging.getLogger("tifffile").setLevel(logging.CRITICAL)
import numpy as np, tifffile
from scipy import ndimage as nd
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
import os
SITE = os.environ.get("SITE", "lobos"); DATA = ROOT/"data"/SITE; OUT = ROOT/"out"/SITE       # which place to work on
RAW = ROOT / "data/raw"
NOAA = RAW / "cud/ninth.tif"

def sample(path, X, Y):
    p = tifffile.TiffFile(path).pages[0]
    a = p.asarray().astype("f4")
    s = p.tags["ModelPixelScaleTag"].value[0]; t = p.tags["ModelTiepointTag"].value
    a[(a < -1e4) | (a > 1e4)] = np.nan
    return nd.map_coordinates(a, [(t[4]-Y)/s - .5, (X-t[3])/s - .5], order=1, cval=np.nan, prefilter=False)

def merge2013(box, res):
    """Area-average the 1 m tiles onto the grid. NaN where the merge has a hole."""
    x0, y0, x1, y1 = box; H, W = round((y1-y0)/res), round((x1-x0)/res)
    S = np.zeros((H, W)); C = np.zeros((H, W))
    for f in sorted((RAW/"tb").glob("10SEF*.tif")):
        p = tifffile.TiffFile(f).pages[0]; s = p.tags["ModelPixelScaleTag"].value[0]; t = p.tags["ModelTiepointTag"].value
        h, w = p.shape[:2]; c = np.floor((t[3]+(np.arange(w)+.5)*s-x0)/res).astype(int); r = np.floor((y1-(t[4]-(np.arange(h)+.5)*s))/res).astype(int)
        ci, ri = (c >= 0) & (c < W), (r >= 0) & (r < H)
        if not ci.any() or not ri.any(): continue
        a = p.asarray().astype("f8")[np.ix_(ri, ci)]; R, Q = np.meshgrid(r[ri], c[ci], indexing="ij")
        ok = np.isfinite(a) & (a > -1e4) & (a < 1e4) & (a != 0)
        np.add.at(S, (R[ok], Q[ok]), a[ok]); np.add.at(C, (R[ok], Q[ok]), 1)
    return np.where(C > 0, S/np.maximum(C, 1), np.nan)

def build(box, res):
    x0, y0, x1, y1 = box
    X, Y = np.meshgrid(np.arange(x0+res/2, x1, res), np.arange(y1-res/2, y0, -res))
    base, fine = sample(NOAA, X, Y), merge2013(box, res)
    ok = np.isfinite(fine)
    i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    d = np.where(ok, np.nan_to_num(fine)-base, 0)
    # carry the edge difference into the holes, fading over 60 m, so there is no step at the edge
    dist = nd.distance_transform_edt(~ok)*res
    edge = nd.gaussian_filter(d[tuple(i)], 4)*np.exp(-dist/30)
    return np.where(ok, np.nan_to_num(fine), base+edge).astype("f4"), ok, d
