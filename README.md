# Concrete Jungle

An explorable 3D Manhattan in the browser, built with Three.js (WebGPU) from open geodata.

**Live page:** https://matanbe20.github.io/concrete-jungle/

**Status: in progress.** You can fly, walk and drive around the whole island, with simplified real buildings for Brooklyn, Queens, the Bronx and New Jersey. Midtown has had the most visual work. Hand-detailed landmarks, address search, the guided tour and quality presets are not published yet. See [PROGRESS.md](PROGRESS.md) and [PLAN.md](PLAN.md).

Viewpoints: add `?v=topofrock`, `?v=fifth`, `?v=times`, `?v=street46`, `?v=park` or `?v=dumbo` to the address. Use a desktop browser with WebGPU. Browsers without it fall back to WebGL2, which has only been checked from one viewpoint.

## Run it
The generated city tiles are not in the repository. Build them first; this downloads several GB.
```
npm install
uv sync
uv run python pipeline/download.py
uv run python pipeline/build_dem.py
uv run python pipeline/build_buildings.py
uv run python pipeline/twins.py            # takes out footprints recorded twice
uv run --with osmium python pipeline/park_download.py   # benches, fences, hydrants, rocks from OpenStreetMap
uv run python pipeline/met.py; uv run python pipeline/library.py; uv run python pipeline/washington.py   # stairs and plazas -> src/*.json
uv run --with osmium python pipeline/quarters_osm.py data/raw/nyc.osm.pbf data/work/quarters_osm.json  # shops and street names in Chinatown and Koreatown
uv run --with osmium --with pyproj python pipeline/wtc_osm.py && uv run python pipeline/wtc.py   # memorial pools, Oculus, plaza trees and lamps -> src/wtc.json
uv run --with osmium --with pyproj python pipeline/hudson_osm.py   # piers, ships, aircraft, trees and lamps along the Hudson from OpenStreetMap
uv run --with osmium --with pyproj python pipeline/water_osm.py    # shoreline and piers of the whole map, New Jersey included
uv run --with osmium --with pyproj python pipeline/subway_osm.py   # subway entrances: the MTA's list, and OpenStreetMap's stairs and passages
uv run --with osmium --with pyproj python pipeline/rock_osm.py   # Rockefeller Center: plaza, flagpoles, garden beds and pools from OpenStreetMap
uv run --with osmium --with pyproj python pipeline/yards_osm.py  # Hudson Yards: square, gardens and building outlines from OpenStreetMap
uv run --with osmium --with pyproj python pipeline/lake_osm.py  # Central Park round the Lake and Vista Rock: terrace, bridges, castle parts from OpenStreetMap
uv run --with osmium --with pyproj python pipeline/highline_osm.py && uv run python pipeline/highline.py  # the High Line's layout for src/highline.js (after build_tiles.py, before export_raw.py)
uv run python pipeline/bethesda.py && uv run python pipeline/belvedere.py  # their layout for src/bethesda.js and src/belvedere.js (after build_tiles.py)
uv run python pipeline/rock.py            # heights of the sunken plaza from the lidar; writes src/rock.json
uv run python pipeline/build_tiles.py     # also places the subway stairs (pipeline/subway.py) and cuts their openings
uv run python pipeline/build_subway.py    # station signs (needs Windows' Arial Bold)
uv run python pipeline/hudson.py         # Little Island, ships and aircraft for src/hudson.js -> src/hudson.json
uv run python pipeline/terminal.py       # Grand Central's terrace outline and viaduct heights
uv run python pipeline/bridges.py  # road heights and streets below the three big bridges -> src/bridges.json
uv run python pipeline/build_details.py  # fire escapes, cornices, awnings, park furniture
uv run python pipeline/build_letters.py  # outlines of the lettering on Macy's and Trump Tower (needs Windows fonts)
uv run python pipeline/build_terraces.py  # trees on Trump Tower's surveyed terraces
uv run python pipeline/build_quarters.py  # Chinese and Korean signs, lanterns (needs Windows fonts msjhbd, malgunbd)
uv run python pipeline/build_walks.py
uv run python pipeline/build_context.py
uv run python pipeline/build_svf.py
uv run python pipeline/export_raw.py
node pipeline/pack.mjs
uv run python pipeline/build_mirror.py   # city map that glass buildings reflect
node pipeline/liberty.mjs                # Statue of Liberty figure
uv run python pipeline/build_find.py     # address search
uv run python pipeline/build_signs.py    # street-name signs
uv run python pipeline/build_night.py    # street-lamp points, lamp map, skyline map
uv run python pipeline/people_download.py && node pipeline/people.mjs   # pedestrians
uv run python pipeline/build_ads.py      # billboard artwork (invented brands)
uv run python pipeline/build_screens.py  # Times Square screens on the real walls
uv run --with osmium --with pyproj python pipeline/theatres_osm.py      # Broadway theatres: names, places, outlines
uv run python pipeline/theatres.py && uv run python pipeline/build_shows.py  # their street fronts; invented shows
uv run python pipeline/build_market.py   # pictures for the curved market display (invented companies and figures)
uv run python pipeline/skyline_svg.py    # the loading screen's skyline, from the real buildings
npm run dev
```
`npm test` runs the sun-position and landmark accuracy tests. `node tests/test_carphysics.mjs` measures the car (acceleration, braking, cornering); `node tests/test_drive.mjs` and `node tests/test_drive_input.mjs` drive it in the city, `node tools/drivesmooth.mjs` records frame times at speed. With the dev server running, `node tests/test_controls.mjs` checks movement `node tests/test_find.mjs` checks address search, `node tests/test_cathedral.mjs` checks St. Patrick's, `node tests/test_liberty.mjs` checks the Statue of Liberty, `node tests/test_details.mjs` checks street and park details, `node tests/test_panel.mjs` checks the panel, presets and tour, and `node tests/test_roam.mjs` flies the island three times and checks for errors and memory growth.

## Data and licences
| Source | Used for | Terms |
|---|---|---|
| NYC Open Data: building footprints, 3-D Building Model, PLUTO, centerlines, roadbed, sidewalks, parks, hydrography, elevation points, Forestry Tree Points, AddressPoint, CommonPlace | buildings, streets, ground, trees | NYC Admin Code 23-502 and 23-504: no licence required, no warranty. The data here has been reprojected, cleaned and simplified |
| USGS 3DEP 1 m elevation | terrain | public domain |
| OpenStreetMap | newer tower shapes, signals, paths, bridges; park benches, lamps, fences, walls, rocks, flower beds and hydrants (BBBike extract) | © OpenStreetMap contributors, ODbL |
| Overture Maps buildings | New Jersey buildings | ODbL |
| Canopy height map, Meta and World Resources Institute | position and height of park trees | CC BY 4.0 |
| Natural Earth 10 m land | coastline beyond the mapped area | public domain |
| "Statue Of Liberty Bronze Model" by jerryfisher | the statue's figure | CC BY 4.0, [notice](public/licenses/statue-of-liberty.txt) |
| [MTA Subway Entrances and Exits: 2024](https://data.ny.gov/Transportation/MTA-Subway-Entrances-and-Exits-2024/i9wp-a4ja/about_data), Metropolitan Transportation Authority | place, station and lines of the subway stairs | No licence is stated on the dataset page; used under the MTA's [data terms](https://www.mta.info/developers/terms-and-conditions) (free, own copy, no claim of accuracy). This project is not affiliated with, licensed or endorsed by the MTA |
| Microsoft Rocketbox | pedestrians and walk cycles | MIT, [notice](public/licenses/microsoft-rocketbox.txt) |
| Poly Haven | surface textures, product and landscape pictures in the billboards | CC0 |

City data is provided by the City of New York without warranty; this project is not affiliated with the City.

## Known inaccuracies
- Flatiron Building and the Metropolitan Museum's Fifth Avenue front are modelled by hand on the surveyed outline. Their carved ornament, statues and banners are approximations, and the Met's facade heights are scaled from a photograph.
- Empire State Building: massing follows the city's 3D survey. Window bays, ornament, the entrance and the antenna's equipment are proportioned from photographs. Night colours follow a fixed list of traditional dates, not the building's actual lighting calendar.
- New York Public Library: outline, terrace and roof heights are surveyed; the number of steps is counted from photographs, and statues, lions, ornament and banners are approximations.
- Washington Square Arch: built to its published size (73.5 ft high); the city's survey, which records it as one solid block, reads 20.5 m. Its carving is an approximation. The fountain's outline is mapped; its steps, piers and jets are judged from photographs.
- One World Trade Center: base and roof corners are surveyed; the 541.3 m tip, 1,776 ft, and the fins at its base are published sizes ([Wikipedia](https://en.wikipedia.org/wiki/One_World_Trade_Center)). The antenna's cages, the entrances and the lobby are judged from photographs. The survey still shows low site buildings beside it that are gone today; they are left out.
- World Trade Center site: pools, Oculus outline and 1,062 trees are from OpenStreetMap. Published sizes: the Oculus's 330 ft skylight ([Architectural Record](https://www.architecturalrecord.com/articles/11556-world-trade-center-transportation-hub)) and 114 rafters ([Wikipedia](https://en.wikipedia.org/wiki/World_Trade_Center_station_(PATH))), and the arts centre's 160 x 160 x 117 ft marble cube on a 21 ft base ([Wikipedia](https://en.wikipedia.org/wiki/Perelman_Performing_Arts_Center)). The curves of the Oculus, the depth of the pools (9.1 m), parapets and marble veining are judged from photographs. The names on the parapets are only suggested as rows of cut letters. The city's terrain survey shows open building pits here; they are levelled from the ground around them. Most light posts on the plaza stand at regular spacing, not at surveyed positions.
- Lower Manhattan: 21 stone, concrete and metal towers (Brookfield Place, 33 Thomas Street, 130 William, 1 New York Plaza, 60 Wall, 70 Pine, 20 Exchange Place, 140 Broadway and others) have their own wall colour, window size and spacing, judged from photographs; the exact number of windows per floor is not surveyed. 161 Maiden Lane is shown as bare concrete and glass, unfinished.
- The Winter Garden: the 3D survey has its glass vaults only in pieces. Their radii, heights and steps are read from those pieces and the vaults rebuilt as half circles; the glazing pattern follows photographs. The hall behind the glass is only hinted at.
- Doubled buildings: 34 footprints in the city's record repeat the height of the tower beside them, although the 3D survey shows a low roof or the tower itself there (the Winter Garden was a 197 m block). They are taken out where the survey covers at least 85 % of the footprint (`pipeline/twins.py`).
- Glass towers: 48 well-known ones have their real kind of wall (glass, stone or metal piers, bands) and glass colour. No open data gives this for the others, so theirs is picked by age.
- Weather is a look, not a forecast: "New York now" sets the real time and date, not the current weather. Reflections in wet streets only show things that are on screen.
- Fire escapes, cornices, window air-conditioners, awnings and stoops are placed by rule from each building's age and use. Yours may differ.
- Park rocks have their mapped outline but an estimated height. Some shrubs and flowers are filled in by rule inside mapped beds.
- The Statue of Liberty's figure is a scan of a small bronze replica, scaled to the real 46 m. The fort and terraces follow the mapped plan; the pedestal is modelled by hand.
- Glass towers reflect the sky and a simplified map of the city (8 m squares), not every window. Cars, trees and people do not appear in them.
- Street lamps stand on real streets, but their spacing is regular, not surveyed. Which windows are lit is random, by building use and hour.
- Times Square: the displays of the Marriott Marquis (101 x 24 m), TSX Broadway (59.5 x 27.8 m) and 701 Seventh Avenue (about 1,670 m2, height estimated) follow published sizes, and One Times Square has its one tall north front (98 m here, 107 m published; the panels are 10 m wide, wider than the surveyed wall). The other screens hang on real walls with invented sizes. All adverts are invented.
- The curved Nasdaq display at Broadway and 43rd Street stands on the surveyed round corner of 4 Times Square. Its height (36.6 m) is the commonly quoted 120 ft; its width (28.5 m) follows the drum and is about 3 m more than one listing gives. The name is in plain lettering, the window pattern is approximate, and the companies, prices and index are invented, not market data
- 36 Broadway theatres stand on their real street walls with their real names in plain lettering. Marquees, signs, posters and doors follow one general pattern, not each house's own design, and the facades behind them are generic. All shows are invented.
- 44 tall recent buildings are plain extrusions of their footprint, without setbacks.
- Some floor counts and construction years are estimated where the records are blank.
- Facade materials, window layouts, shop signs and rooftop equipment are generated by rule from age, use and height. They are not copies of the real facades. All signs are fictional.
- Brooklyn, Queens, Bronx and New Jersey buildings are simplified blocks with their recorded height; the smallest are left out. 23,013 New Jersey buildings have no recorded height and use their floor count or a 7.5 m default.
- Park trees stand where a 1 m canopy height map shows canopy, one per roughly 5 m, so positions within dense woods and all park tree species are approximate.
- Macy's, Trump Tower, 53 West 53rd Street, One57 and the James Gordon Bennett Memorial stand on their surveyed outlines and heights; what the survey does not show is worked out from photographs. The diagonal frame of 53 West 53rd is approximate, caryatids and bronzes are simplified, names are in plain lettering without logos, and shop displays are invented.
- Grand Central Terminal keeps its surveyed outline, roofs, terrace, viaduct road heights and the 66.0 m top of its sculpture group; the 13 ft clock is a published size. Column, window and arch sizes are scaled from photographs, sculpture and relief are simplified, the side walls' window rhythm, the shops and the inside of the arches are approximate, and there is no interior. No cars drive on the viaduct yet.
- The red steps in Duffy Square follow the surveyed outline and 16 ft height, with the published 27 steps. The terrain survey had a false hill there, which is levelled from the ground around it. Ticket windows, boards and the Father Duffy statue are simplified from photographs.
- Shop signs in Chinatown and Koreatown carry invented names. Kind of trade and language follow the nearest shop in OpenStreetMap, so a given shop front is typical rather than exact. The lanterns over Mott, Pell, Doyers and Bayard Streets are shown as reported in 2021; statues there are simplified.
- The Brooklyn, Manhattan and George Washington Bridges follow surveyed road heights (within 0.6 m of every survey point) and published tower sizes; members, ornament and the height of the Brooklyn Bridge promenade above its roads are judged from photographs. In Brooklyn their approaches come down to the ground earlier than in reality, no trains run on the Manhattan Bridge, and the New Jersey half of the George Washington Bridge mirrors the New York half. The other bridges are simpler and carry no traffic.
- The Williamsburg and Queensboro Bridges follow surveyed road heights too (within 1.1 m of every survey point) and their published spans and tower heights. Sources disagree on the Williamsburg towers (310, 333 or 335 ft); 310 ft above high water is used. The number of truss panels, the bracing, the ornament and the split of the deck into lanes are judged from photographs, the height of the Williamsburg footpaths above the road as well. No trains run on the Williamsburg Bridge, the Manhattan ramps of the Queensboro Bridge are plain surveyed surfaces, and the Guastavino vaults under its approach are not built.
- Street lamps are placed at regular spacing along real curbs, not at surveyed positions. Cars and people are simulated.
- Search covers the city's address points (62,991 of 63,245; the others are duplicates, have no house number, or belong to a building that is not in the model). Year built, floors and use come from tax records, which are approximate for older buildings. Social-service listings are left out of the place names on purpose.
- Subway: 602 street stairs, shifted slightly where needed to fit on the pavement. The opening lies within 5 m of the MTA's point for 597 of them (worst 6.4 m), the top step within 5 m of OpenStreetMap's entrance for 597 (`tests/test_subway_places.py`); measured from the top step, 55 are more than 5 m from the MTA's point, mostly because that point marks the lower end of the flight. Which way they lead down is mapped in OpenStreetMap for 207; for the other 395 it is inferred (along the kerb, away from the crossing). All have the same railings, two green globes and the same width unless mapped; real ones differ, and many have no globes. The stairs end at a landing: stations are not modelled. Not shown: lifts, station houses (72nd Street, Bowling Green), entrances inside buildings, stairs up to elevated stations, and 5 stairs for which no room was found. The posters over the signs are invented.
- Rockefeller Center: the outline of the sunken plaza, its stairs, the 97 flagpoles, garden beds and pools are from OpenStreetMap, heights from the lidar terrain, building walls from the city's survey. The rink matches the published 122 by 59 ft within 3 %, Atlas the published 45 ft within 5 %. Prometheus, Atlas and the garden fountains are simplified sculptures after photographs; the carved and coloured reliefs over the doors are reduced to one gilded panel. Which country's flag flies on which pole is not known, and some flags are simplified to plain bars. Goods in the shop windows are generic
- Hudson Yards: the lidar terrain predates the platform over the rail yard, so the Public Square and the ground around it are set to 9.4 m, level with 15 Hudson Yards' surveyed ground and 33rd Street, and Eleventh Avenue runs straight between its surveyed ends. The Vessel stands on its surveyed place and has the published height, widths, 80 landings, 154 flights and about 2,500 steps; the curve of its outline, the depth of the cladding and the lift are judged from photographs, its stairs cannot be climbed, and the nets added in 2024 are missing. The Shed has its mapped outline and published height; it is shown with its shell parked and the plaza open, and the pattern of its cushions is after photographs. The observation deck of 30 Hudson Yards is not modelled
- Both city sources caught some towers half-built. Where OpenStreetMap maps volumes far taller than the city's record (20 buildings, among them 10 and 55 Hudson Yards, 270 Park Avenue and 425 Park Avenue), those volumes and heights are used (`build_buildings.py` lists them). Their floor counts are estimates from the height unless given in `pipeline/overrides.json`
- Central Park: Bethesda Terrace, the fountain, Bow Bridge and Belvedere Castle stand on their mapped outlines at lidar levels, with the published sizes (fountain 26 ft high and 96 ft across, angel 8 ft, bridge 87 ft of iron and 142 ft of balustrade). Carving, tiles, tracery and window details are simplified after photographs, and the lamps round the plaza and on the castle's deck are placed by eye. The real fountain is closed for restoration from August 2026 to summer 2027; here it runs. The shape of rock outcrops between their mapped edge and top is not surveyed
- High Line: outline from NYC Parks, deck height from the city's 37 surveyed spot heights on it (within 0.11 m), paths and stair positions from OpenStreetMap; the line comes out 2,336 m long, 2.33 km is published. North of 30th Street the outline is a strip 10.4 m wide round the mapped path. Girders, railings, columns (placed about every 16 m, kept off the streets), benches, planting and stair towers are after photographs, not surveyed. Clear heights inside the buildings it runs through (5 m) and the underside of The Standard (17.5 m above sea level) are estimated. Missing: the Spur over Tenth Avenue, the sunken seats at 17th Street, the stairs through the deck at Gansevoort and 14th Street, lifts, art
- Guggenheim Museum: circles, blocks and roof levels are fitted to the city's 3D survey (`tests/test_guggenheim.mjs`, within 0.3 m). One buildings database gives the tower as 184 ft high; the survey shows its roof about 135 ft above the pavement, and that is used. The dark gaps between the bands, windows, entrance, planters and lettering are scaled from photographs; the sunken court along the pavement, the garden side and the inside are missing
- The Christmas tree stands from mid November to early January; its height (22.5 m) and lights are typical, not those of a given year. From October to April the plaza is a rink, the rest of the year bare paving
- Rowhouses: tax records call most old rowhouses apartment buildings, because they were divided later. Houses built 1821 to 1920, at most five storeys high and under 7.15 m wide (a little more for lower ones) are therefore taken as rowhouses, wider ones as tenements (`rowhouse` in `pipeline/build_buildings.py`). Position, width and height of each house are surveyed. Not surveyed, but chosen by rule: colour, on which side the door is, arched or straight windows, bays, front gardens, and whether a stoop still stands; it is drawn wherever the pavement leaves room (6,366 of 7,703 fronts). In reality many were removed
- Flower beds are drawn round about six in ten street trees before rowhouses; the trees themselves are from the city's tree map
- Tenements and prewar blocks: width, height, storeys and whether there is a shop come from the city's data. Not surveyed, but chosen by rule: the colour of the stone trim, bands and lintels, how many storeys the limestone base of a prewar block has (by its height), and where on the street wall the front door is
- Radio City Music Hall: marquee and two neon signs are scaled from photographs, in plain lettering; the show announced on it is invented
- Hudson shore: outlines of piers, floating docks, Little Island, ships and aircraft are from NYC Open Data and OpenStreetMap; deck heights come from the lidar terrain where it shows the deck, otherwise 2.35 m is assumed. Not surveyed: where each pile and stone stands, the kind of railing (one kind for Battery Park City, one for Hudson River Park), and 378 of the 873 lamps (a row every 23 m where none is mapped). Pier buildings have the right outline and height with a typical wall: blue steel at Chelsea Piers, white panels at the passenger terminal. Little Island's height between its known points follows the number of steps mapped on its stairs; its 115 pots stand on a regular grid, while the real island has 132.
- The Intrepid, Growler, Concorde, Lilac, Sherman Zwicker, John J. Harvey and Frying Pan lie where OpenStreetMap maps them, modelled from photographs and simplified; aircraft on deck have mapped outlines but plain bodies and paint. The cruise ship at Pier 88, the boats in the marinas and every moving boat are invented, as are their liveries.

Driving:

- The car is an invented saloon, not a real model. Its physics are a simulation with plausible figures (1,560 kg, rear-wheel drive), checked against ordinary road-car values, not measured from a car.
- It has no engine sound, no damage, and nobody can be hurt: people step aside and cars are pushed away.
- Traffic lights and signs do not bind you. One-way streets only decide which way you start.
- Up to the Brooklyn, Manhattan and Williamsburg Bridges one drives from the street on the Manhattan side. Where the surveyed roadway and the surveyed street do not meet there (by 0.3 to 3 m), a sloping piece of road was added. The far ends, and both ends of the Queensboro and George Washington Bridges, have no ramps: the road stops at an invisible barrier.
- The arch and colonnade of the Manhattan Bridge are drawn as an ordinary building, so one drives around them, not through.
- Tunnels, the FDR Drive under its decks and car parks cannot be entered.

## Moving around

Press / or use the box at the top left to find an address or place. Click any building to see its height, floors, year built and use.

The button at the top right (or T) opens time, date, weather and graphics quality. Auto quality starts at High and steps down until the frame rate holds. "Take the tour" plays ten camera moves from morning to night; the arrow keys skip between places and Esc ends it.

Click the city and move the mouse (or drag) to look; Esc frees the mouse. WASD or the arrow keys move, Shift is faster, E and Q go up and down, the wheel sets flying speed. F switches between flying and walking at street level, 1 to 5 jump to viewpoints, `[` and `]` step the time by half an hour. On a touch screen, one finger looks and two fingers move. `node tests/test_controls.mjs` checks this with real input (dev server running).

"Drive a car" puts you in the nearest lane, seen from behind. W is gas, S brakes and then reverses, A and D steer, Space is the handbrake, R puts the car back onto the street, F gets out. The mouse looks around the car and the wheel moves the camera nearer or farther. A game controller works (triggers and left stick), and touch screens get buttons. Get back in with the same button while you are within 60 m of the car.
