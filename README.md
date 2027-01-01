# Seabed panorama

**These pictures show dive sites.** A ski map shows you every run on a mountain. These show you the dive sites on a stretch of seabed: where each one is, and the rock or reef that divers go there to see. The water is drawn clear so you can see the bottom.

Painted ski maps bend the mountain so that no run is hidden behind a ridge. This project bends the seabed for the same reason, automatically. It takes a depth survey and a list of dive sites, works out how to bend the ground so they all show, then paints it.

See the pictures on a phone-friendly site, no GitHub account needed: **[seabed-panorama.vercel.app](https://seabed-panorama.vercel.app)**

## What you are looking at

| On a ski map | On these pictures |
|---|---|
| The runs | The dive sites, each marked with a white dot |
| The mountain | The seabed: rock pinnacles, walls, coral ridges and sand channels |
| The lifts that get you there | The boat ramp at Point Lobos, and the mooring buoys at Looe Key |

**Point Lobos, California: 25 named dive sites.** Each dot is a dive site, such as the Great Pinnacle, a granite tower that rises from 160 ft deep to 42 ft. The numbers under the names are depths in feet. A hollow dot means the seabed there has little or no detailed survey. The 26th dot is the boat ramp.

![Beneath Point Lobos](out/lobos/panorama.png)

**Looe Key, Florida: one coral reef, and the 37 mooring buoys where boats tie up to dive it.** Each dot is a buoy, and its number is the buoy's number, not a depth. The spots have no names here, so the buoys stand in for dive sites. What divers come to see is the row of long coral ridges with sand channels between them.

![Looe Key Reef](out/looe/panorama.png)

These are pictures, not charts. Do not navigate or plan a dive with them.

## How it works

An ordinary camera hides the far side of anything tall. Raising it uncovers the hidden ground, but the sites shrink. This project makes two changes instead:

1. **The panorama view** looks down steeply at the front and flattens towards the horizon.
2. **The bend** shifts the ground smoothly, sideways and up the page, to uncover what is still hidden and give the sites more room. An optimiser finds it by weighing hidden ground against distortion.

The same bend settings are used at both places. The painted look is not shared: rock with kelp and coral with sand each have their own rules.

In the tables below, a "site" is one dot: a dive site or the boat ramp at Point Lobos, a mooring buoy at Looe Key. They give the share of ground visible around each site's centre, measured from the finished drawing. The radius is 10 to 45 m, set per site.

## Point Lobos

Looking south from above Carmel Canyon. The same ground from an ordinary camera, then bent and painted:

![Point Lobos comparison](out/lobos/compare.jpg)

[compare_painted.jpg](out/lobos/compare_painted.jpg) paints both views the same way, so only the bend and the viewpoint differ.

| View | Average visible | Worst site | Sites' share of the picture |
|---|---|---|---|
| Ordinary camera, 1,000 m up | 90.6% | 54% | 1.9% |
| Ordinary camera, 2,500 m up | 99.1% | 88% | 1.1% |
| Ordinary camera, 4,000 m up | 99.9% | 98% | 0.8% |
| Panorama view, no bend | 97.1% | 78% | 1.6% |
| Panorama view, bent | 99.8% | 96% | 3.7% |

Much of the gain in visibility comes from the panorama view alone. The bend uncovers the last hidden parts and makes the sites about twice as large.

The cost is distortion. Across the sea floor, most ground is drawn between 0.8 and 1.3 times its normal width, and between 0.55 and 2.2 times its normal height on the page. The bend swaps left and right for 3 of the 325 pairs of sites, and near and far for 8. The ground never folds over itself.

### What is real at Point Lobos

- **Measured:** the shape of the seabed and land. 89% of the underwater ground in the detailed area comes from 1 m survey data. The rest is NOAA's smoother model. Sites with a hollow dot have little or no detailed survey.
- **From the dive map:** site names, positions and depths. Positions were found by matching the map's seabed texture to the survey. Two sites with published GPS positions land 19 m and 8 m from them.
- **Checked:** 12 sites have both a stated depth and enough survey to test it. 10 agree within 15 ft. Wall Street and Marco's Pinnacle do not: the survey is deeper than the map's shallowest figure at both.
- **Exaggerated:** heights are doubled under water and drawn 1.15 times on land. Pinnacles are drawn up to 1.4 times taller again.
- **Mapped from satellite images:** where the trees are and how tall they are. Individual trees are placed at random inside that cover.
- **Matched to photos by eye:** the colours of the land. Kelp is drawn thinner than in the photos, most of all in Whalers Cove, so it doesn't hide the seabed.
- **Invented:** each kelp plant, the seabed colours, clouds, surf and the finest cracks in the rock. Kelp is placed on rough rock 4 to 26 m deep, and in shallow coves the survey missed.

## Looe Key

Looking inshore from deep water. The same ground from an ordinary camera, then bent and painted:

![Looe Key comparison](out/looe/compare.jpg)

| View | Average visible | Worst site | Sites' share of the picture |
|---|---|---|---|
| Ordinary camera, 1,000 m up | 98.0% | 87% | 0.3% |
| Panorama view, no bend | 99.9% | 98% | 0.5% |
| Panorama view, bent | 100.0% | 100% | 1.2% |

The reef is low, so little was hidden to begin with. Here the bend mostly makes the sites larger. It swaps near and far for 31 of the 666 pairs of buoys, and left and right for 1.

### What is real at Looe Key

- **Measured:** the shape of the reef, from a 1 m laser survey made in 2016. The survey stops at about 20 m deep, so the slope in front of the reef is a guess.
- **Checked:** divers measured the ridges and channels in 1983. Their 11 pairs of depths along one ridge differ from the survey by 0.3 m on average. Their table doesn't give an exact position, so the line was slid along the slope to its best fit.
- **From the sanctuary's 2014 list:** buoy positions. Buoy 34 is outside the survey and 39 shares a spot with 38, so both are left out.
- **Exaggerated:** heights are tripled.
- **Matched to aerial photos by eye:** colours, and where the bare sand is.
- **Guessed:** the exact seagrass patches, which follow small rises in the seabed. Coral texture is invented.

## Run it

```bash
uv venv -p 3.12 .venv && uv pip install -p .venv/bin/python -r requirements.txt
```
```bash
bash src/fetch.sh
```
```bash
.venv/bin/python src/build.py lobos
```
```bash
.venv/bin/python src/build.py looe
```

`fetch.sh` is only needed for Point Lobos; the Looe Key build downloads its own data. Each full build takes about four to six minutes on an Apple M5. Add a width, as in `build.py looe 1800`, for a smaller picture. Labels use the Baskerville font that comes with macOS.

```bash
SITE=lobos .venv/bin/python -m pytest -q tests
```
```bash
SITE=looe .venv/bin/python -m pytest -q tests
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

Another site needs a settings file like [site_looe.json](src/site_looe.json), a script that fetches its elevation like [fetch_looe.py](src/fetch_looe.py), a site list, and a line in [build.py](src/build.py). `paint.py` has two looks, granite and coral. A different kind of seabed needs a new one. The reasons behind the design are in [DECISIONS.md](DECISIONS.md).

## Sources

- Meta and World Resources Institute, global canopy height map, about 1 m (CC BY 4.0).
- NOAA, 2013 California topobathy merge, dataset 2616 (1 m survey; public).
- NOAA NCEI, 1/9 arc-second topobathy tile n36x75 w122x00, 2023 (public).
- Point Lobos Foundation, printable dive map by Gary Banta, BAUE. Used for names, positions and depths. The map itself is not copied into the picture or included here.
- NOAA National Geodetic Survey, Florida Keys Outer Reef Block 1, 2016, dataset 6365 (1 m laser survey; public).
- Florida Keys National Marine Sanctuary, mooring buoy list, February 2014. Its aerial photos were used for colour and are not included here.
- Looe Key National Marine Sanctuary Resource Survey, chapter 6, table 6.2 (1983 ridge measurements).
