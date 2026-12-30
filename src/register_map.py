"""Register the reserve's dive map to the survey by matching seabed texture. Writes data/map_fit.json."""
import json, numpy as np, pypdfium2 as pdfium
from scipy import ndimage as nd, optimize as op
from dem import ROOT, DATA, OUT, NOAA, sample
pg = pdfium.PdfDocument(ROOT/"data/raw/ptlobos.pdf")[0]
W = pg.get_width(); im = pg.render(scale=950/W*1.0).to_pil().convert("L")
a = np.asarray(im).astype("f4"); print("page", a.shape)
x0,y0,x1,y1 = 30,185,920,640                       # underwater part of the panel
def rough(g, s): 
    h = g - nd.gaussian_filter(g, s); return np.log(nd.gaussian_filter(h*h, s/2)+1e-3*np.var(h))
m = rough(a, 5)[y0:y1:2, x0:x1:2]; py,px = np.mgrid[y0:y1:2, x0:x1:2].astype("f8")
box=(593700,4041500,596000,4043700); r=2.
X,Y=np.meshgrid(np.arange(box[0]+1,box[2],r),np.arange(box[3]-1,box[1],-r)); z=sample(NOAA,X,Y)
gy,gx=np.gradient(z,r); sh=(gx-gy)/np.sqrt(1+gx**2+gy**2)
t = rough(nd.gaussian_filter(sh,1), 3)
def f(p, full=False):
    e0,n0,sx,sy,k = p
    E = e0+(px-400)*sx+(py-450)*k; N = n0-(py-450)*sy+(px-400)*k
    s = nd.map_coordinates(t,[(box[3]-N)/r-.5,(E-box[0])/r-.5],order=1,mode="nearest")
    return -np.corrcoef(s.ravel(), m.ravel())[0,1]
import make_sites as M
e=M.gp[0]+(400-242)*M.mx; n=M.gp[1]-(450-424)*M.my
start=[e,n,M.mx,M.my,0.]; print("correlation, two-point fit", -f(start))
best=min(((f([e+dx,n+dy,s,s,0]),dx,dy,s) for dx in range(-60,61,10) for dy in range(-60,61,10) for s in (1.10,1.13,1.16,1.19,1.22)))
print("coarse",best)
o=op.minimize(f,[e+best[1],n+best[2],best[3],best[3],0],method="Nelder-Mead",options=dict(initial_simplex=[[e+best[1]+a_,n+best[2]+b_,best[3]+c_,best[3]+d_,k_] for a_,b_,c_,d_,k_ in ((0,0,0,0,0),(12,0,0,0,0),(0,12,0,0,0),(0,0,.03,0,0),(0,0,0,.03,0),(0,0,0,0,.02))],maxiter=500))
print("correlation, registered",-o.fun,o.x.round(4)); json.dump(list(o.x),open(DATA/"map_fit.json","w"))
