"""Looe Key, Florida: reads only our window of NOAA's 2016 laser survey (block 1, 1 m), and the sanctuary's buoy list."""
import re, io, json, sys, numpy as np, rasterio, urllib.request as U, pypdfium2 as pdfium
from rasterio.vrt import WarpedVRT; from rasterio.transform import from_origin; from rasterio.enums import Resampling; from pyproj import Transformer
from dem import ROOT, DATA, OUT
SRC = "/vsicurl/https://noaa-nos-coastal-lidar-pds.s3.amazonaws.com/dem/NGS_FL_keys_outer_reef_block1_2016_6365/keys_block1_mosaic.tif"
BUOYS = "https://nmsfloridakeys.blob.core.windows.net/floridakeys-prod/media/archive/mbuoy/mooringbuoy20140228.pdf"
def window(box, res):
    W, H = round((box[2]-box[0])/res), round((box[3]-box[1])/res)
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="60", GDAL_HTTP_MAX_RETRY="3"), rasterio.open(SRC) as s:
        with WarpedVRT(s, crs="EPSG:32617", transform=from_origin(box[0], box[3], res, res), width=W, height=H, resampling=Resampling.average, nodata=-9999) as v: a = v.read(1)
    return np.where((a < -9000) | (a > 9000), np.nan, a).astype("f4")
def buoys():
    pdf = pdfium.PdfDocument(U.urlopen(BUOYS, timeout=60).read()); t = "\n".join(p.get_textpage().get_text_range() for p in pdf)
    T = Transformer.from_crs(4326, 32617, always_xy=True); out = {}
    for k, a, b, c, d in re.findall(r"Looe Key (\d+)\s+(\d+)\D+?([\d.]+)\D+?(\d+)\D+?([\d.]+)", t): out[int(k)] = T.transform(-(int(c)+float(d)/60), int(a)+float(b)/60)
    return out
if __name__ == "__main__":
    c = json.load(open(ROOT/"src/site_looe.json")); near, far = window(c["hires"], 1.), window(c["far"], 6.)
    np.savez_compressed(DATA/"raw.npz", near=near, far=far); q = buoys(); json.dump(q, open(DATA/"buoys.json", "w"))
    print("buoys", len(q), "near", near.shape, "surveyed", np.isfinite(near).mean().round(3), "range", np.nanmin(near), np.nanmax(near), "| far", far.shape, np.isfinite(far).mean().round(3))
