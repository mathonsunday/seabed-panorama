import sys, json, pathlib, numpy as np, pytest
R = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R/"src"))
from project import Camera, Panorama; from raster import view, visible_share; from scene import Scene, disc, bil; from bend import Bend, DX, DF, XMAX, FMAX
from paint import PANO; from dem import SITE, DATA, OUT

class Wall:
    """Flat ground at height 0 with one wall across it, 60 m high, 200 m away."""
    c = dict(depth_far=1500, ve_sea=1., ve_land=1.)
    def to_map(s, r, f): return np.asarray(r, "f8"), np.asarray(f, "f8")
    def height(s, e, n, a=None): return np.where(np.abs(n-200) < 6, 60., 0.)*np.ones_like(e)
    def smooth(s): return None
    def exaggerate(s, z): return z

def test_hidden_ground_matches_geometry():
    s, P = Wall(), Camera(D=500, H=200); v = view(s, P, W=900, half=500, y0=250, step=1.)
    # eye is 500 m before the front edge and 200 m up; its ray over the wall top lands at 700*200/140-500 = 500 m
    see = lambda f: visible_share(s, P, v, *disc(0., f, 10.))[0]
    assert see(100) > .98 and see(350) < .02 and see(450) < .02 and see(560) > .98

def test_sampling_matches_scipy():
    from scipy import ndimage as nd
    a = np.random.default_rng(0).random((40, 50)).astype("f4"); y, x = np.random.default_rng(1).uniform(0, 39, (2, 500))
    assert np.allclose(bil(a, y, x), nd.map_coordinates(a, [y, x], order=1), atol=1e-5)

@pytest.fixture(scope="module")
def S(): return Scene()
@pytest.fixture(scope="module")
def B(): return Bend.load(DATA/"bend.npy")

def test_bend_never_folds(B):
    P = Panorama(**PANO); f = np.arange(0, FMAX+1, DF)[:, None]; x = np.arange(-XMAX, XMAX+1, DX)[None]; u, a, g = B.F
    assert (np.diff(P.base(f)[1]+a, axis=0) > 0).all() and (np.diff(x+u, axis=1) > 0).all()

def test_no_bend_field_changes_nothing(B):
    z = Bend(np.zeros_like(B.F)); r, f, h = np.array([10., -300]), np.array([200., 900]), np.array([-30., 5])
    assert np.allclose(Panorama(**PANO)(r, f, h), Panorama(bend=z, **PANO)(r, f, h, h*.5))

@pytest.mark.skipif(SITE != "lobos", reason="Point Lobos coordinates")
def test_view_frame_round_trip(S):
    e, n = np.array([594900., 595200]), np.array([4042500., 4042900]); a = S.to_map(*S.to_view(e, n)); assert np.allclose(a, [e, n])
    assert S.to_view(e, n)[0][0] > S.to_view(e, n)[0][1]          # looking south, so west is on the right

@pytest.mark.skipif(SITE != "lobos", reason="Point Lobos dive map")
def test_depths_agree_with_the_dive_map(S):
    """Well-surveyed sites: the stated depth range lies within the surveyed one, give or take 15 ft (two known exceptions)."""
    bad = []
    for q in S.sites:
        a, b = q["depth_ft"]
        if q["measured"] < .5 or (a is None and b is None): continue
        z = -3.2808*S.height(*disc(q["e"], q["n"], q["radius"])); lo, hi = np.percentile(z, [1, 99])
        if not (lo-15 <= (a if a is not None else b) and (b if b is not None else a) <= hi+15): bad.append(q["name"])
    assert set(bad) <= {"Wall Street", "Marco's Pinnacle"}

def test_every_site_shows(S, B):
    P = Panorama(bend=B, **PANO); v = view(S, P, W=1000)
    assert min(visible_share(S, P, v, *disc(q["r"], q["f"], q["radius"]))[0] for q in S.sites) > .9
