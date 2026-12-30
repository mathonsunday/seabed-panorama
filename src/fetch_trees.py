"""Tree heights at about 1 m, from the Meta / World Resources Institute canopy height map (CC BY 4.0). Reads only our window."""
import json, math, numpy as np, rasterio, rasterio.warp as rw
from rasterio.vrt import WarpedVRT; from rasterio.transform import from_origin; from rasterio.enums import Resampling
from dem import ROOT, DATA, OUT
b = json.load(open(ROOT/"src/site_lobos.json"))["far"]; res = 3.
lon, lat = rw.transform("EPSG:26910", "EPSG:4326", [(b[0]+b[2])/2], [(b[1]+b[3])/2]); lon, lat = lon[0], lat[0]
z = 9; x = int((lon+180)/360*2**z); y = int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*2**z)
qk = "".join(str(((x >> i) & 1)+2*((y >> i) & 1)) for i in range(z-1, -1, -1))
url = f"/vsicurl/https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/{qk}.tif"; print(url)
with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="40", GDAL_HTTP_MAX_RETRY="2"), rasterio.open(url) as s:
    print(s.crs, s.res, s.shape, s.overviews(1))
    W, H = int((b[2]-b[0])/res), int((b[3]-b[1])/res)
    with WarpedVRT(s, crs="EPSG:26910", transform=from_origin(b[0], b[3], res, res), width=W, height=H, resampling=Resampling.average) as v: a = v.read(1).astype("f4")
a[(a < 0) | (a > 100)] = 0; np.savez_compressed(DATA/"trees.npz", h=a, box=b, res=res)
print(a.shape, "share with trees over 3 m", (a > 3).mean().round(3), "95th percentile height", np.percentile(a[a > 3], 95))
