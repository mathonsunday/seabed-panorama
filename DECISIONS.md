# Decisions

The main design choices, what else was considered, and what would change each one. Claude made them without asking first. The format comes from [ai-coding-kit](https://github.com/mathonsunday/ai-coding-kit/blob/main/templates/DECISIONS.md).

## The bend

| # | What Decision Is This | Chosen Approach | Alternatives Not Picked (and Why) | Rationale | Known Trade-offs / Limits | What Would Reverse It |
|---|---|---|---|---|---|---|
| 1 | How to bend the ground | Two smooth shifts, sideways and up the page, found by an optimiser that trades hidden ground against distortion | • *Raise the camera*: shows everything from 4,000 m, but the sites shrink to 0.8% of the picture<br>• *Several cameras stitched together*: needs seams hidden by hand | One set of weights handles all 26 sites, and the cost of each bend can be measured | Some ground is stretched to over twice its height on the page | A site where smooth shifts can't uncover something without obvious warping |
| 2 | Pinnacle height | Fixed at 1.4 times before the optimiser runs | • *Let the optimiser choose*: it cut the Great Pinnacle to half height, because a flat pinnacle hides nothing | The pinnacles are the subject | Great Pinnacle stays 4% hidden | - |
| 3 | How visibility is judged | Counted from the finished drawing, pixel by pixel | • *Use the optimiser's own estimate*: it is approximate, and the optimiser is tuned to please it | The check is independent of the thing being checked | Ground within 2.5 m of the visible surface counts as visible | - |
| 4 | Viewpoint | From the north, looking south, 44° down at the front and flattening to the horizon | • *From the land*: headland hides the coves<br>• *Flat map view*: no horizon, no sense of depth | The ground rises away from the canyon, so it faces the viewer | South is up, the reverse of most maps | - |

## The ground

| # | What Decision Is This | Chosen Approach | Alternatives Not Picked (and Why) | Rationale | Known Trade-offs / Limits | What Would Reverse It |
|---|---|---|---|---|---|---|
| 5 | Elevation source | NOAA 2013 merge at 1 m, with gaps filled from NOAA's 2023 model | • *2023 model alone*: too smooth; it puts the top of the Great Pinnacle at 56 ft, against 42 ft on the dive map and 45 ft in the merge<br>• *USGS 2 m sheets*: stop north of Point Lobos<br>• *The original sonar files*: the server no longer responds | Sharpest data still online | 11% of the underwater ground has no detailed survey | The original sonar files becoming available |
| 6 | Unsurveyed ground | Left smooth, with a hollow dot on the label | • *Invent rock there*: would look measured | Keeps guesses visible as guesses | Barn and Thumbs Up look like sand although the dive map's depth ranges there suggest steep rock | New survey data |
| 7 | Site positions | Dive map matched to the survey by seabed texture | • *Scale it from two GPS points*: about 15 m off in the middle | Uses the whole map | Boat Ramp lies outside the matched part, so its position is less certain | Published GPS for more sites |

## The painting

| # | What Decision Is This | Chosen Approach | Alternatives Not Picked (and Why) | Rationale | Known Trade-offs / Limits | What Would Reverse It |
|---|---|---|---|---|---|---|
| 8 | How it is painted | Colours computed from depth, slope and light, then rebuilt from brush strokes that follow the forms | • *An image-generating model*: could move or invent rock | Every rock stays where the survey puts it | Less loose than a hand painting | You preferring a looser look over exact shapes |
| 9 | Water | Clear near the viewer; the surface fades in behind the headland | • *Show the surface everywhere*: hides the subject<br>• *No surface*: the coast reads as a drained landscape | Shows the seabed and still looks like a coast | The fade is not physical | - |
| 10 | Trees, land colour and kelp | Trees from a 1 m canopy height map; land colours matched to photos by eye; kelp kept thin | • *Trees placed by rule*: used in the first version. Photos showed it put scattered trees on green meadow where there is dense pine forest, and the reverse | The land now follows the real forest edge | Each tree and kelp plant is still invented. Kelp is thinner than in photos, so the seabed shows | A kelp canopy survey for the same area |
| 11 | Name placement | Search over 120 spots per name, avoiding other names, sites and crossing lines | • *By hand*: would need redoing after each change to the bend | No names overlap | Names can still cover rock that isn't a listed site | - |

## The coral reef

| # | What Decision Is This | Chosen Approach | Alternatives Not Picked (and Why) | Rationale | Known Trade-offs / Limits | What Would Reverse It |
|---|---|---|---|---|---|---|
| 12 | Which reef | Looe Key, Florida | • *Molokini, Hawaii*: more dramatic, but no published site positions found<br>• *Molasses Reef, Florida*: also has buoy positions, but no diver measurements to check against were found | 1 m survey, published buoy positions and a 1983 survey by divers | Sites are numbered buoys, not named places | A reef with published names and positions |
| 13 | What to retune | Nothing in the bend. Framing now fits every site across, and leaves room for a horizon where there are no hills | • *Tune the bend for low ground*: every site already showed | Shows how far the method carries over | Near and far swap for 31 of 666 pairs | A site where the unchanged bend fails |
| 14 | Coral and sand | Coral on rough, raised ground; sand in the channels; seagrass on low rises, but not on broad banks | • *Reuse the granite look*: wrong colours, and cracks that coral doesn't have | The sanctuary's photos show coral ridges, pale channels and bare banks | Seagrass patches are guessed | A habitat map lined up with the survey |
| 15 | Past the survey's edge | Slopes down smoothly to 32 m offshore, level inshore | • *Leave a gap*: a hole in the foreground | A study of the reef describes a drop to about 30 m | The front slope is smoother than the real one | A sonar survey of the deep slope |
