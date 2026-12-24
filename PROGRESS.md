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

## Milestone 3: whole island (in progress)
- 367 detailed tiles, 45,164 Manhattan buildings; far layer for all of Manhattan; 134,376 simplified buildings in the other boroughs and New Jersey; real coastline to the horizon.
- Surveyed bridge decks, with towers and cables for the Brooklyn, Manhattan, Williamsburg, George Washington, Triborough and Queensboro bridges.
- 81,263 park trees from the canopy height map. Central Park drives are car-free.
- Flying and walking with collision, brought forward from milestone 4 (10 checks with real input).
- Fixed: a tile that unloaded and loaded again crashed the animation loop. Fixed: dropped tiles leaked 540-790 MB per round trip of the island. Now 337 MB heap and 633 MB GPU, flat over three round trips (`tests/test_roam.mjs`).

- Colour and light rebalanced against a real photo of the Brooklyn Bridge view (`tools/colour.mjs`). Sky fill light was several times too strong. Darkest 1 % of the image 0.43 -> 0.22 (photo 0.03), median brightness 0.80 -> 0.50 (photo 0.46), mean saturation 0.13 -> 0.24 (photo 0.28). Shadows are still lighter than in the photo.
- Colours a little stronger by day at the user's request: final saturation 1.22 -> 1.40, fading back to 1.22 at night, where street light and screens were already strong. Mean saturation of the picture: brownstone street 0.24 -> 0.27, Central Park 0.28 -> 0.33, midtown from above 0.21 -> 0.23. 1.55 was tried and made the park neon green
- Fixed: glass towers turned solid navy at a distance, and buildings outside Manhattan had black roofs (division by zero). Glass now has silver, gray, blue, green and bronze tints and the same reflection term near and far.

- Street signs: 7,019 signs with 850 real names from the city centerline file, on real sidewalk corners, sharing the signal pole where there is one. Ten sampled crossings checked against OpenStreetMap signals (`tests/test_signs.py`).
- Landmark finishes: One World Trade Center (blue mirror glass), 3, 4 and 7 WTC, 8 Spruce Street (rippled steel), Woolworth Building and 40 Wall Street (green copper crowns).
- Fixed: elevated roads and bridge ramps buckled between levels, because survey points of roads above and below were mixed. Each deck now keeps only points a drivable grade can join.

- Times Square: 167 framed displays laid out on the surveyed walls that face the square, with news ribbons, changing adverts and visible diodes up close. The artwork is for invented brands, built from CC0 pictures. Wall positions are real; which screen hangs where, and its size, is an approximation.

- Night lighting: windows vary by building, floor and room and stay as separate glints at any distance; 78,000 street lamps as light points; skyline reflected in the rivers; headlight pools and glints; necklace lights on the suspension bridges; lit crowns; windows on One World Trade Center.

- People: 32 textured, animated pedestrians from the Microsoft Rocketbox library (MIT), feet matched to walking speed, two detail levels, loaded after the city appears.
- Cars: new bodies with wheel arches, curved cabins, spoked wheels, seams, lamps, grilles and mirrors. No openly licensed realistic car set was found, so these are original and generic.
- Fixed: objects lower than about 2.4 m cast no shadow.
- Speed with the new people and cars (same method as below): Top of the Rock 275 fps, Fifth Avenue 241, Times Square at night 214, W 46 St 234.

- St. Patrick's Cathedral: hand-built on the surveyed plan (`src/cathedral.js`, checked by `tests/test_cathedral.mjs`): openwork spires, rose window, tracery, buttresses, slate roofs, floodlit at night. Tower stage heights and ornament are approximations; the surveyed block still handles collision.
- Speed with the cathedral: Top of the Rock 267 fps, Fifth Avenue 233, Times Square at night 214, W 46 St 230. A mid-range GPU is still unmeasured.

- Search and building cards: every city address point and 5,447 named places; flies to a clear view, tints the building, shows height, floors, year, use and other addresses; "Stand outside" drops to the pavement; clicking any building identifies it (`src/find.js`, `tests/test_find.mjs`, `tests/test_places.py`).

### Measured performance (2560x1440, Chrome, WebGPU, frame cap off, RTX 5080)
| View | fps before | fps now | median ms now | draw calls before -> now | M triangles before -> now |
|---|---|---|---|---|---|
| Top of the Rock | 129 | 309 | 3.2 | 999 -> 622 | 22.0 -> 13.2 |
| Fifth Avenue (36th) | 113 | 290 | 3.4 | 964 -> 647 | 26.1 -> 15.7 |
| Times Square, night | 102 | 270 | 3.6 | 1103 -> 735 | 28.9 -> 16.5 |
| Central Park | 102 | 233 | 4.3 | 1226 -> 739 | 25.5 -> 17.1 |
| Brooklyn Bridge | 127 | 400 | 2.5 | 552 -> 452 | 10.8 -> 7.2 |

(Central Park and Brooklyn fps are computed from the median frame time.)

- Main cause: tree, car and people buffers were marked `DynamicDrawUsage`, and three.js uploads such buffers whole in every pass of every frame. 21.5 MB per frame -> 0.75 MB.
- Far Manhattan, the other boroughs and the far ground are merged into large blocks; pieces under a loaded tile are hidden with a lookup texture.
- Distant trees, water tanks and rooftop units have low-triangle versions.
- The frame is still limited by the processor (draw submission), not the graphics card. **Mid-range hardware has not been measured**, so the 60 fps target is likely but unproven.
- `tools/cost.mjs` and `tools/profile.mjs` show where frame time goes.

## Glass, building detail, parks, Statue of Liberty
- Glass walls trace their reflection through a height and colour map of the real city, so they show blue sky and the buildings opposite instead of flat grey (`src/mirror.js`, `pipeline/build_mirror.py`).
- 689,734 details: fire escapes, cornices, window air-conditioners, awnings, stoops, hydrants; park benches, lamps, bins, fences, walls, flower beds and rock outcrops from OpenStreetMap. Grass blades grow within 34 m of a low camera (`src/details.js`, `src/grass.js`).
- Statue of Liberty: torch at 92.99 m, facing 147 degrees, on the star fort (`src/liberty.js`, `tests/test_liberty.mjs`).
- Fixed on review: air-conditioners and cornices floating beside stepped walls (115,999 dropped), giant blue flag bars, speckled awnings, grass not filling after a jump, landmark finishes lost when tiles are rebuilt (now automatic and tested).

Measured at 2560x1440, Chrome, WebGPU, RTX 5080 (far above mid-range; mid-range is still unmeasured):
| View | fps before | fps now | 99 % ms | draw calls | M triangles | GPU MB |
|---|---|---|---|---|---|---|
| Top of the Rock | 269 | 257 | 4.5 | 696 | 16.3 | 853 |
| Fifth Avenue | 239 | 224 | 5.6 | 789 | 21.8 | 894 |
| Times Square, night | 214 | 194 | 5.9 | 945 | 22.6 | 901 |
| 46th Street, aerial | 235 | 225 | 5.3 | 706 | 17.7 | 966 |

Three laps of the island: heap 429-432 MB, GPU 799-801 MB, no growth. The hitch on the first lap is gone since the warm-up frame (see "Agreed order of work").
## Time and weather panel, quality presets, tour
- Panel (T): time slider with real sunrise and sunset, "Run the day", "New York now", date (seasons), weather, graphics quality (`src/panel.js`).
- Weather blends over 3 s. Falling rain, drop rings in puddles, and wet streets that mirror signs, tail lights and shopfronts by screen-space tracing (`src/rain.js`, `src/wet.js`). Fog covers the sky too.
- Low, Medium, High, Ultra apply live; Auto starts at High and steps down when frames are slow (`src/quality.js`).
- Ten-shot tour, morning to night (`src/tour.js`). `tests/test_panel.mjs` covers all of this (20 checks).
- Fixed: flat false land in the Hudson and harbour where the city's water map stops at the state line.

2560x1440, RTX 5080 (far above mid-range): clear, High: 246 / 221 / 197 / 219 fps (Top of the Rock, Fifth Avenue, Times Square, 46th Street). Rain: Times Square 202, Fifth Avenue 217. At the same resolution, Low: 247 Times Square, 297 Top of the Rock; Ultra: 193 and 217. Low also renders at 0.75 scale in use, which these figures leave out.

- Glass toned down after feedback that towers looked like one giant mirror: panes reflect 18-34 % (was 26-50 %), floor bands are mostly matte and tinted, interiors show more.

- Pedestrians: they now walk only on strips of real pavement between the surveyed curb and the first wall or lawn (`pipeline/build_walks.py`); 1,280 people checked at eight places, none on roadway or inside a building (before: 31 and 62). The recorded walk's own forward motion is removed, which fixed the long sliding steps and the jump back (`tests/test_walk.py`). Some people stand, text or talk. Times Square holds up to 7,000 (3,300 drawn in the default view).
- Chrysler Building crown modelled by hand (`src/chrysler.js`): seven terraced arches a side, triangular windows, eagles, needle; lit at night.
- Glass toned down a second time: panes reflect 10-21 %, and half of the reflection is a soft blur instead of a sharp mirror image.
- Cost of the Times Square crowd on the RTX 5080 at 2560x1440: 5.3 -> 8.5 ms a frame (about 119 fps, measured while other programs were also using the GPU).

- Flatiron Building modelled by hand (`src/flatiron.js`, about 100,000 triangles, about 1 ms a frame): nine units a side, six oriels on floors 7-14, stone base with both lobby entrances, arcade, cornice, balustrade, prow statues and the glass prow shop. Bays and storefronts follow the Landmarks Preservation Commission presentation of 13 April 2021; carved ornament is a procedural pattern, not the real motifs. `tests/test_flatiron.mjs` checks it against the surveyed outline and height.
- Metropolitan Museum entrance modelled by hand (`src/met.js`, `pipeline/met.py`, about 143,000 triangles, about 0.1 ms a frame): 27 walkable steps fitted to the height survey (within 0.05 m where tested), Hunt's entrance block, the wings on the surveyed outline, the paved plaza with both fountains, planting beds, trees and flagpoles. Facade heights are scaled from a photograph on the surveyed width; banners, carving, niche figures, handrail positions and the planes' exact spots are approximations. `tests/test_met.mjs` walks up the stairs.
- Empire State Building modelled by hand (`src/empire.js`, `tests/test_empire.mjs`): setbacks from cross-sections of the city's 3D survey, window bays with steel mullions, Fifth Avenue entrance, winged mast, antenna in tiers; tower lights follow the date (white on ordinary nights, traditional colours on some holidays).
- New York Public Library modelled by hand (`src/library.js`, `pipeline/library.py`, `tests/test_library.mjs`): portico with name, statues and lanterns, wings, Bryant Park side, fountains, walkable terrace and steps, sculpted lions (`src/sculpt.js`).
- Washington Square: the arch modelled by hand at its published size and walkable underneath, fountain with steps and jets, paving everywhere that is not a mapped lawn (`src/washington.js`, `pipeline/washington.py`, `tests/test_washington.mjs`).
- Glass towers no longer turn into flat pale blue boxes from afar: walls with stone or metal piers and bands besides all-glass ones, mottled panes, machinery floors; 36 well-known towers have their real finish (`pipeline/build_looks.py`), One Vanderbilt among them.
- Brooklyn, Manhattan and George Washington Bridges modelled by hand on their surveyed road heights (`src/crossings.js`, `pipeline/bridges.py`, `tests/test_bridges.mjs`): towers, cables, stays, trusses, anchorages and approaches; walkable promenade and walkways, moving traffic. Roadways that the survey had but the tiles laid on the ground are raised again.
- Chinatown and Koreatown (`src/quarters.js`, `pipeline/build_quarters.py`, `pipeline/quarters_osm.py`, `tests/test_quarters.mjs`): about 1,200 Chinese and Korean signs on the surveyed shop walls, trades from the shops OpenStreetMap maps, lanterns over Mott, Pell, Doyers and Bayard Streets, Kimlau War Memorial, statues of Lin Zexu, Confucius and Sun Yat-sen, bilingual street signs and Korea Way, more people.
- Shop windows everywhere show goods and posters. Fixed: cars and people near the edge of a map tile could float until the next tile had loaded.
- Macy's at Herald Square (`src/macys.js`): 1902 Broadway front, 34th and 35th Street sides, caryatid entrance, pale western blocks with the upright name, the red corner sign, window displays. The James Gordon Bennett Memorial (`src/herald.js`), which the survey had as a plain box, has its niche, Minerva, bell and ringers.
- Trump Tower and Billionaires' Row (`src/row.js`): bronze glass, terraces with trees, Fifth Avenue entrance and clock; 53 West 53rd's tapering slabs and One57's curved caps by hand; open floors on 432 Park, plain glass faces on 111 West 57th, limestone on 220 Central Park South. `tests/test_midtown.mjs` checks outlines, heights, terrace trees and that no surveyed wall shows through.
- Times Square plazas are now checked for obstacles every metre, so nobody stands inside the small structures there.
- Grand Central Terminal (`src/terminal.js`, `pipeline/terminal.py`): 42nd Street front with clock and Mercury group, green copper roofs, upper terrace with balustrades, shops and corner marquee with the eagle below, floodlit at night; the Park Avenue Viaduct is back up on its three steel arches (its roadway had been laid on the ground).
- Duffy Square (`src/duffy.js`, `pipeline/duffy.py`): 27 red glass steps that glow at night and can be climbed, ticket windows on 47th Street, Father Duffy before his cross; the false hill in the terrain is gone. `tests/test_terminal.mjs` checks both places against the survey.

## Agreed order of work (December 2026)
1. Performance: stutter on the first flight, WebGL2 fallback, evidence for mid-range cards
   - Done: a warm-up frame behind the loading screen. Longest frame of the first flight at 2560x1440 on the RTX 5080: 1,286 and 1,556 ms without, 29 and 51 ms with it (`tools/hitch.mjs`, `?nowarm` for the control). Costs 3-9 s of loading and about 220 MB of graphics memory: to be trimmed
   - Done, asked for on the way: loading no longer freezes the tab. Before, on the live site with an empty cache: 38 s of frozen page out of about 50, longest freeze 21.9 s. After: ready in 17 s, longest pause 0.18 s. Materials compile in the background, geometry and textures reach the graphics card in portions with the GPU's pace (`src/start.js`), statues are carved (`src/figures.js`) and pictures decoded in workers. This replaces the warm-up frame; the first flight stays smooth (longest frame 34 ms, `tools/hitch.mjs`). Measured with `tools/load.mjs` and `tools/loadprof.mjs` on the RTX 5080. The WebGL2 fallback still pauses up to 1.9 s and needs about 28 s.
   - Done: less work per frame for the same picture (`src/smooth.js`, `tests/test_smooth.mjs`). 2560x1440, RTX 5080 (far above mid-range), other programs open, so graphics times are the best of 40 frames, summed over the passes (`tools/gputime.mjs`), and processor times are medians
     - Graphics card: the main pass starts from the depth pass's depth, so hidden walls are not shaded: Top of the Rock 4.3 -> 3.1 ms, Fifth Avenue 4.4 -> 3.5, Times Square 4.7 -> 3.7, Central Park 5.1 -> 4.3 (`?nodepth` for the control)
     - Processor: far shadow layers are redrawn every 3rd and 8th frame or when the view has drifted, and the distant city is drawn in blocks twice as wide (`?far1` for the control): Times Square 7.2 -> 5.7 ms a frame, Top of the Rock 5.3 -> 4.0
     - Evenness: lists of trees, lamps and parked cars are renewed a few kinds a frame instead of all at once, and motion follows the screen's own clock. Longest frame of the fast flight 51 -> 28.5 ms, 99 % 34 -> 24 ms
     - Ambient occlusion has its own place in its sampling cycle; it used to depend on how many shadow layers were drawn
   - Done: new loading screen: logo, percentage from the real work done, real step names, Manhattan's skyline from the building data lighting up from the Battery northward (`pipeline/skyline_svg.py`). `tests/test_load.mjs`.
   - WebGL2 fallback run for the first time (`?webgl`, Fifth Avenue view): starts and draws without errors; other views, night and speed still to be checked
2. Downtown: One World Trade Center and its antenna, memorial pools, Oculus, accuracy of the Lower Manhattan towers (Woolworth crown included)
   - Done: One World Trade Center (`src/onewtc.js`, `tests/test_onewtc.mjs`): eight tapering faces, louvred base with its glass fins, four entrances, parapet, communications rings, cage mast and beacon. Walkers no longer pass through its walls: the survey stored it inside out, as it did two other towers, and `export_raw.py` turns all three round
   - Done: the rest of the World Trade Center site (`src/wtc.js`, `pipeline/wtc.py`, `pipeline/wtc_osm.py`, `tests/test_wtc.mjs`): both memorial pools cut into the plaza with falling water, void and bronze parapets that glow at night; granite paving, mapped trees, light posts; the Oculus with its 114 ribs and skylight; the marble cube of the Perelman arts centre; the museum pavilion's steel and glass
   - Known gaps there: no interiors, 2 World Trade Center is the low base of its plan, the station's street furniture and flags are generic
   - Done: Lower Manhattan towers: 21 stone, concrete and metal finishes and 10 more glass ones (`GRID` in `src/facade.js`, `pipeline/build_looks.py`), Woolworth's unbroken cream piers, the Winter Garden built from surveyed radii (`src/winter.js`), 34 doubled blocks taken out (`pipeline/twins.py`), `tests/test_downtown.mjs`
   - Known gaps there: crowns of 70 Pine and 20 Exchange Place are the survey's plain shapes; 111 Washington Street and smaller towers keep a finish chosen by age
   - Done, asked for on the way: Times Square screens are light sources (`src/screenlight.js`): each display and marquee lights streets, walls, cars and people in the average colour of the picture it shows. Displays with a published size are modelled (Marriott Marquis, TSX Broadway, 701 Seventh Avenue, One Times Square) and run round corners. Street lamps inside the square are dimmed
   - Done: 32 kinds of people instead of 16 (one figure replaced; people in uniform are rarer). The crowd is now one table sent once a frame, which paid for all of the above: Times Square at night 6.4 ms a frame before and after (2560x1440, RTX 5080, crowd uploads were 7.4 ms before that change)
   - Done: 36 Broadway theatres (`src/theatres.js`, `pipeline/theatres.py`, `pipeline/build_shows.py`): marquee with bulbs, upright name sign, posters, poster cases, lobby doors; 16 invented shows; `tests/test_square.mjs`
   - Done, asked for on the way: the curved Nasdaq display on the round corner of 4 Times Square (`src/market.js`, `pipeline/build_market.py`): four changing scenes, moving price tape, windows, light on the street. Companies and figures are invented.
   - Known gaps there: every theatre has the same kind of front; Todd Haimes and the houses inside larger buildings (Marquis, Minskoff, Circle in the Square, Palace) have none; no queues before the show
   - Done: a personal picture on one of the tall screens, on the owner's computer only: git-ignored folder, code only in the development build, and the publishing script leaves it out and checks that it is gone. Not published unless the owner says so
   - Done, asked for on the way: the Hudson shore from the Battery to Inwood (`pipeline/hudson_osm.py`, `pipeline/hudson.py`, `src/hudson.js`, `tests/test_hudson.mjs`): level pier decks on piles, granite quay with tide line, stone embankment north of 72nd Street, two kinds of railing, lamps, Greenway bike path; Little Island with its concrete pots; Intrepid, Growler, Concorde, four historic ships; marinas, ferries, tug, sailing boats
   - Fixed with it: New Jersey's shoreline and piers now come from OpenStreetMap (`pipeline/water_osm.py`); the lidar terrain had drawn false sandbars in the river. Five map tiles holding only pier ends were missing (Piers 59 to 62). Street light of Brooklyn and Queens is back in the night light map, now written by `build_night.py` alone
   - Known gaps there: one kind of railing per stretch, no playgrounds, kiosks or pier canopies, no kayaks, the 69th Street transfer bridge ruin is missing
   - Done, asked for on the way: subway stairs (`pipeline/subway_osm.py`, `pipeline/subway.py`, `pipeline/build_subway.py`, `src/subway.js`, `tests/test_subway.mjs`): 602 real openings in the pavement at the MTA's listed entrances, with steps, tiled walls and a lit landing one can walk down to, green railings, globe lamps that glow at night, a sign with the station's name and lines; pedestrians, trees and street furniture keep clear
   - Cost of the stairs at 2560x1440 on the RTX 5080: Times Square 8.8 ms with, 8.3 ms without; 46th Street no measurable difference. Same picture in WebGL2
   - Known gaps there: one design for all, stations not modelled, no lifts or station houses (72nd Street, Bowling Green), nobody walks up or down, no stairs up to elevated stations, the globes do not light the pavement
3. Rockefeller Center and Radio City: done (`pipeline/rock_osm.py`, `pipeline/rock.py`, `src/rock.js`, `src/radiocity.js`, `tests/test_rock.mjs`)
   - Sunken plaza one can walk down to, restaurants behind glass, red granite wall with falling water, gilded Prometheus, rink with skaters (October to April), 97 flags, Channel Gardens with fountains and lit shops, Atlas, the entrances of 30 Rockefeller Plaza and the International Building, the Christmas tree in season, Radio City's marquee and neon signs. The eleven buildings of the center got their pale limestone with dark window strips
   - Cost at 2560x1440 on the RTX 5080 (far above mid-range): 7.71 ms with, 7.57 ms without. Same picture in WebGL2; one browser crash while loading WebGL2 with a mistyped view name, not seen again in four further loads, cause unknown
   - Fixed with it: a failed download is tried again up to three times and an unknown view in the address no longer stops the start (`src/retry.js`, `tests/test_retry.mjs`)
   - Known gaps there: skaters walk rather than glide, reliefs over the doors missing, no roof gardens, no Top of the Rock deck details, no angels in the Channel Gardens at Christmas, the tree does not light the plaza
4. Ordinary buildings: brownstones, tenements, prewar blocks (doorways, stoops, cornices, storefronts)
   - Brownstones done (`src/rowhouse.js`, `rowhouse` in `pipeline/build_buildings.py`, `pipeline/build_details.py`, `tests/test_rowhouse.py`): 6,450 rowhouses had been drawn as tenements, now recognised by their width. 7,703 fronts with one of 16 stone colours each; 6,366 tall stoops with solid side walls, domed posts and handrail; arched doors with lantern, parlour windows with iron grilles or stone hoods, round and angled bays, railed areas, 3,148 fenced flower beds round street trees. The crowd walks round the stoops
   - Frame time there about the same as at Rockefeller Center in the same run (14.6 against 13.7 to 14.8 ms, while another program used the graphics card; to be repeated on an idle machine)
   - Known gaps there: the visitor walks through stoops instead of up them; one stoop design; no door under the stoop; no house numbers
   - Tenements and prewar blocks (`src/doorway.js`, `src/facade.js`, `pipeline/build_details.py`, `tests/test_doors.py`), checked against photos of Orchard Street and 450 West End Avenue: stone lintels, sills and bands in four trim colours; 17,497 street doors (tenements, and prewar blocks under 8 m wide) beside the shops; 3,617 limestone portals with lanterns, under the canopy where there is one; limestone bases of one to three storeys with a belt course; every shop has a glass door down to the pavement, and by day its window shows the goods instead of a pale glow
   - Known gaps there: two tenement door designs and one portal; corner shops have no corner entrance; no roll-down shutters; fire escapes are all black
   - Asked for with a photo of an Upper West Side side street: rows of brownstones wherever they really stand (old rowhouse blocks, from the city's building class and year built). Each house its own colour (brown, cream, pink, grey-blue, dark grey); tall stoop with solid sloping side walls, carved newel posts with domed caps and a handrail; arched doorway and parlour windows with iron grilles; rounded and angled bays; heavy cornice; railed area by the basement door, potted shrubs, wall lanterns. On the pavement: street trees in planted beds with low iron fences and flowers
5. Vessel and Hudson Yards: done (`src/vessel.js`, `src/shed.js`, `pipeline/yards.py`, `pipeline/yards_osm.py`, `tests/test_yards.mjs`)
   - The Vessel built flight by flight, copper cladding that reflects sky, towers and paving; the square raised from the old rail yard (2.8 m) to street level; The Shed with its cushioned shell; 20 towers that the city's survey caught half-built now have their full mapped height
   - Manhattan Bridge repainted: it was pale grey-blue, photos show a deep slate blue with pale trusses and cables
   - Also fixed: glass faces that were drawn black because they were wound inside out (3,910 m2 across the city, now 56), and steep glass fronts drawn as blank roof
   - Open there: observation deck of 30 Hudson Yards, tracks in the western yard, climbing the Vessel
   Central Park: done (`src/bethesda.js`, `src/belvedere.js`, `pipeline/bethesda.py`, `pipeline/belvedere.py`, `pipeline/lake_osm.py`, `tests/test_lake.mjs`)
   - Bethesda Terrace with both staircases, the arcade and its tiled ceiling, the fountain with the angel; Bow Bridge with its published 87 ft iron span; Belvedere Castle part by part on Vista Rock. All of it can be walked
   - Rock outcrops everywhere: darker, jointed, closed at the sides. Lakes and ponds no longer glare white at low angles. The lamps in the parks now light the ground at night
   - Open there: the other bridges of the Lake (Oak, Balcony), Cherry Hill Fountain, Loeb Boathouse, rowing boats, the inside of the castle
   Williamsburg and Queensboro Bridges: done (`src/eastbridges.js`, shared parts in `src/bridgekit.js`, `pipeline/bridges.py`, `tests/test_bridges.mjs`)
   - Williamsburg: braced steel towers with the outer roads running through their legs, trusses 40 ft deep, four cables with suspenders over the river only, granite anchorages, both red footpaths above the roads. Queensboro: five cantilever spans with their real lengths, double deck, arched frames over the upper road, dark towers with finials, granite piers, kiosks. Cars on every road, people on the footpaths, all of it can be walked
   - Open there: subway trains, the Guastavino vaults (Bridgemarket), the ramps at Second Avenue, the tram towers beside the Queensboro Bridge
   Guggenheim Museum: done (`src/guggenheim.js`, `pipeline/guggenheim.py`, `tests/test_guggenheim.mjs`)
   - The spiral in four bands that lean outward with dark gaps between them, glass dome, the long wall on Fifth Avenue with its lettering, small rotunda with its bronze-edged roof on the pointed slab, round bay, limestone tower; lit windows at night. One can walk under the overhang to the doors
   - Open there: sunken court along the pavement, the inside
   High Line: done (`src/highline.js`, `pipeline/highline.py`, `pipeline/highline_osm.py`, `tests/test_highline.mjs`)
   - All 2.3 km from Gansevoort to 34th Street: plank walkway, old tracks in the grasses, trees, benches, charcoal girders and railings over the streets, visitors, low lights at night. It runs through 450 West 14th Street and Chelsea Market and under The Standard, which now stands on its legs. Six stair towers lead up; all of it can be walked
   - Open there: the Spur over Tenth Avenue, the sunken seats at 17th Street, the stairs through the deck at Gansevoort and 14th Street, lifts, art
   Next: UN
6. Street life (bus lanes and stops, seated people, viaduct traffic), seasons, sound

## Driving (done)
- `src/carphysics.js` (tyres, springs, gearbox, ABS, traction and stability control at 1 ms steps), `src/roads.js` (ground, kerbs, walls, trees and parked cars from the loaded tiles), `src/drive.js` (collisions, chase camera, dashboard, keyboard, touch, game controller), `src/mycar.js` (the car), `src/ramps.js` with `tools/ramps.mjs` (road between bridge decks and streets)
- Measured in the simulation: 0 to 100 km/h in 6.3 s, 230 km/h top speed, 100 to 0 in 38 m dry and 57 m wet, 0.97 g in a corner, 11.2 m turning circle
- Traffic waits for the car and gets pushed aside when hit, people step out of its way
- 2560x1440, RTX 5080, frame cap 60: no frame over 34 ms in 75 s at up to 140 km/h; driving costs 0.3 ms a frame. Heap level over three laps of the city. Not measured on a mid-range card, nor with a real game controller or phone
- Open there: engine sound, damage, the Manhattan Bridge arch and colonnade (drawn as an ordinary building), ramps at the other bridge ends

## Still open
- Street details seen in reference photos: red bus lanes, bollards, bus stops, mottled concrete sidewalks
- Hand-detailed landmarks (see 5), traffic on the Park Avenue Viaduct and the other bridges, people sitting on the red steps, more review rounds
- Performance work; WebGL2 fallback beyond the one view checked
