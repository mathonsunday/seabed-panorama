# Seabed panorama

Painted ski-area maps bend the mountain so that every run is visible in one picture. This project does the same for a dive area, automatically. It takes a depth survey and a list of places that must be visible, works out how to bend the ground, then paints it.

The first site is Point Lobos in California, with 26 dive sites, looking south from above Carmel Canyon.

![Beneath Point Lobos](out/panorama.png)

The same ground from an ordinary camera, then bent and painted:

![Comparison](out/compare.jpg)

[compare_painted.jpg](out/compare_painted.jpg) paints both views the same way, so only the bend and the viewpoint differ.

## What the bend does

An ordinary camera hides the far side of every pinnacle. Raising it uncovers them, but the sites shrink. The table gives the share of ground visible within 10 to 45 m of each site's centre (the radius is set per site), measured from the finished drawing.

| View | Average visible | Worst site | Sites' share of the picture |
|---|---|---|---|
| Ordinary camera, 1,000 m up | 90.6% | 54% | 1.9% |
| Ordinary camera, 2,500 m up | 99.1% | 88% | 1.1% |
| Ordinary camera, 4,000 m up | 99.9% | 98% | 0.8% |
| Panorama view, no bend | 97.1% | 78% | 1.6% |
| Panorama view, bent | 99.8% | 96% | 3.7% |

The "panorama view" looks down steeply at the front and flattens towards the horizon. Much of the gain in visibility comes from that alone. The bend uncovers the last hidden parts and makes the sites about twice as large.

The cost is distortion. Across the sea floor, most ground is drawn between 0.8 and 1.3 times its normal width, and between 0.55 and 2.2 times its normal height on the page. The bend swaps left and right for 3 of the 325 pairs of sites, and near and far for 8. The ground never folds over itself.

## What is real

- **Measured:** the shape of the seabed and land. 89% of the underwater ground in the detailed area comes from 1 m survey data. The rest is NOAA's smoother model. Sites with a hollow dot have little or no detailed survey.
- **From the dive map:** site names, positions and depths. Positions were found by matching the map's seabed texture to the survey. Two sites with published GPS positions land 19 m and 8 m from them.
- **Checked:** 12 sites have both a stated depth and enough survey to test it. 10 agree within 15 ft. Wall Street and Marco's Pinnacle do not: the survey is deeper than the map's shallowest figure at both.
- **Exaggerated:** heights are doubled under water and drawn 1.15 times on land. Pinnacles are drawn up to 1.4 times taller again.
- **Mapped from satellite images:** where the trees are and how tall they are. Individual trees are placed at random inside that cover.
- **Matched to photos by eye:** the colours of the land. Kelp is drawn thinner than in the photos, most of all in Whalers Cove, so it doesn't hide the seabed.
- **Invented:** each kelp plant, the seabed colours, clouds, surf and the finest cracks in the rock. Kelp is placed on rough rock 4 to 26 m deep, and in shallow coves the survey missed.

It is a picture, not a chart. Do not navigate or plan a dive with it.

## Run it

```bash
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements.txt
```
```bash
bash src/fetch.sh
```
```bash
.venv/bin/python src/build.py
```

The full build takes about six minutes on an Apple M5 with nothing else running. `build.py 1800` makes a half-size picture. Labels use the Baskerville font that comes with macOS.

```bash
.venv/bin/python -m pytest -q tests
```

## How it fits together

| File | Job |
|---|---|
| [dem.py](src/dem.py) | Merges the two elevation sources and records which cells were measured |
| [register_map.py](src/register_map.py), [make_sites.py](src/make_sites.py) | Line the dive map up with the survey, place the sites, check their depths |
| [project.py](src/project.py) | The ordinary camera and the panorama view |
| [bend.py](src/bend.py) | Finds the bend: a smooth shift of the ground sideways and up the page |
| [raster.py](src/raster.py) | Draws the ground and records which bit of ground each pixel shows |
| [measure.py](src/measure.py) | Produces the table above |
| [paint.py](src/paint.py), [brush.py](src/brush.py) | Colour, light, water, plants and brush strokes |
| [labels.py](src/labels.py), [compare.py](src/compare.py) | Names, title and the side-by-sides |

Another site needs its own version of [site_lobos.json](src/site_lobos.json), elevation files and a site list. `dem.py` currently reads fixed file names, so it would need editing. The reasons behind the design are in [DECISIONS.md](DECISIONS.md).

## Sources

- Meta and World Resources Institute, global canopy height map, about 1 m (CC BY 4.0).
- NOAA, 2013 California topobathy merge, dataset 2616 (1 m survey; public).
- NOAA NCEI, 1/9 arc-second topobathy tile n36x75 w122x00, 2023 (public).
- Point Lobos Foundation, printable dive map by Gary Banta, BAUE. Used for names, positions and depths. The map itself is not copied into the picture or included here.
