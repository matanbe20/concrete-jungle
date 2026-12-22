# 3D Manhattan: plan

## Principle
Every building comes from a surveyed record. Nothing is invented: if a value (height, year, floors) is
missing it is derived by a documented rule and flagged `estimated` in the data and in the UI.
Facade *appearance* is procedural (no open facade imagery exists); building shape, position, height,
age, use and floor count are real.

## Sources (verified 2026-12-22)
| Layer | Source | Licence |
|---|---|---|
| Footprints, roof height, ground elevation | NYC Open Data `5zhs-2jue` | NYC Admin Code 23-502(d): no licence requirement or use restriction; source/version may have to be named |
| Real roof shapes, setbacks | OTI 3-D Building Model (`tnru-abg2`), multipatch, 2014 survey | same |
| Year, use, floors, address | PLUTO 26v3 `64uk-42ks` | same |
| Roadbed, sidewalk, parks, shoreline, hydrography, spot elevations | NYC Planimetric Database | same |
| Centerlines, direction, lanes, widths | CSCL `inkn-q76z` | same |
| Street trees | 2015 Tree Census `uvpi-gqnh` | same |
| Bare-earth terrain | USGS 3DEP 1 m (NYC 2013, NJ 2023) | US public domain |
| New Jersey massing, gaps | Overture 2026-12-16 (OSM + others) | ODbL, attribution and share-alike |
| Signals, crossings, bridges, park paths | OpenStreetMap | ODbL |

Rejected: the city float DEM (26 GB) and integer DEM (1 ft steps terrace the streets); 3DEP 1 m replaces
them. The DCP per-district download page is now a dead redirect; the OTI original it derives from works.

## Building geometry: which record wins
1. The current footprint file decides **what exists** (updated daily).
2. A 2014 3D model building is used when it matches by `DOITT_ID`/`BIN` and its height agrees with the current record.
3. Otherwise (built or altered since 2014) the current footprint is extruded to its surveyed roof height.
4. Hand-detailed landmarks replace 2 or 3 at the same position and height.

## Renderer: WebGPU (three.js r188, pinned), WebGL 2 fallback
- r188 removed the WebGL GTAO and TRAA passes; both live on only as TSL nodes for `WebGPURenderer`.
- TSL compiles to WGSL and GLSL, so one shader source covers the fallback.
- `SunLight` has only 2 cascades, so shadows use `CSMShadowNode`.
- Reversed depth is needed for a 0.1 m to 40 km range.

## Runtime architecture
- Local frame: metres, x east, y up, z south; origin at the Empire State Building; EPSG:32118; NAVD88 heights.
- 512 m tiles. One merged, quantised, meshopt-compressed mesh per layer per tile, so a tile costs a few draw calls.
- Each vertex carries a building index into a per-tile attribute texture (style, floors, floor height, year, tint, seed).
- One facade material for the whole city: style selects KTX2 texture-array layers; the window grid is computed
  from the real floor count; windows use interior mapping and night lighting.
- LOD0 full model + rooftop objects; LOD1 model without small detail; LOD2 whole-city massing, always loaded, so
  the horizon is never empty. Transitions are dithered.
- Trees, lamps, signals, tanks, HVAC and cars are instanced. Streaming has a fixed memory budget with LRU eviction.
- Picking, search and collision use the same building index.

## Risks
| Risk | Mitigation |
|---|---|
| 2014 model misses recent towers | rule 3 + hand-modelled landmarks; count reported in README |
| Test GPU (RTX 5080) is far above mid-range | report raw numbers and GPU-time, and never present them as mid-range results |
| Procedural facades look repetitive | per-building seed, bay width, trims, ground-floor retail by PLUTO use |
| Shader cost of interior mapping at 1440p | distance fade to baked average; quality presets |
| NJ heights are partly estimated | flagged; background only |
| ODbL share-alike | OSM/Overture-derived files kept separate and attributed |

## Milestones (3+ screenshot review rounds each)
1. **Data**: download, clean, tile; accuracy tests on position and height.
2. **Midtown slice** 34th to 59th St at final quality: facades, streets, light, night, Times Square, landmarks.
3. **Whole island**: all tiles, streaming, LOD, bridges, Central Park, islands, far shores.
4. **Experience**: walking, tour, search, weather, traffic, UI.
5. **Performance**: presets, long-flight memory test, measured report.

Fixed viewpoints: Top of the Rock south, Brooklyn Bridge Park, Fifth Avenue street level, Times Square night,
Central Park from above.
