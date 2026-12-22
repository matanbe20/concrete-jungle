# Progress

## Milestone 1: data pipeline (done)
- 45,164 Manhattan buildings; 43,333 use the city's surveyed 3-D model, 119 newer towers use OSM building parts, the rest are footprint extrusions at the city's recorded height.
- `tests/test_accuracy.py`: all pass (12 landmarks: height within 2 %, worst MetLife -1.81 %; position within 5 m, worst outline 2.6 m). `tests/test_sun.mjs`: 6/6 pass.
- Terrain against 520 surveyed spot heights: median +0.09 m, 5th/95th percentile -0.45/+0.53 m.

## Milestone 2: Midtown slice, 34th to 59th St (done)
Review rounds a to i, each from fixed viewpoints. Main flaws found and fixed:
| Round | Flaws found | Fix |
|---|---|---|
| a-b | black walls, blown-out bloom, blue-white wash, empty streets | vertex format, sky-occlusion map, props, traffic |
| c | blue shadows, crude LED walls, speckled windows, hard horizon, 22 M triangles | white balance, flat per-building data, lamp-light map |
| d-e | blocky cars, no people, floating roof pieces, lawn in Times Square | lofted vehicles, pedestrians, wall culling against the neighbour's real roof, plaza class |
| f-g | parked cars missing, curved facades blank, side walls blank | pool bug, chained facets, lot-line windows |
| h-i | sunset tint on all day, repeated/cropped ads, Empire State hidden from Fifth Ave view | reversed smoothstep, artwork selection, viewpoint moved to 5th Ave near 36th St |

A pipeline bug in round g silently dropped 2,692 buildings. The accuracy test caught it; the build now stops if more than 20 buildings end up without geometry.

### Measured performance (2560x1440, Chrome, WebGPU, frame cap off)
**GPU: RTX 5080. This is far above a mid-range card, so these numbers do not show the target is met.**
| View | fps | median ms | 99 % ms | draw calls | M triangles |
|---|---|---|---|---|---|
| Top of the Rock | 244 | 4.1 | 4.9 | 232 | 14.6 |
| Fifth Avenue (47th) | 188 | 5.3 | 5.8 | 258 | 11.3 |
| Times Square, night | 174 | 5.7 | 6.6 | 307 | 15.7 |
| 46th Street, aerial | 217 | 4.6 | 5.7 | 243 | 13.3 |

Midtown tiles only (25). JS heap 164-232 MB.

## Still open
- Whole island, surrounding boroughs and New Jersey, bridges, islands, Central Park, hand-detailed landmarks
- Walking with collision, tour, search, picking, controls, quality presets
- Long-flight memory test, WebGL2 fallback (never run)
