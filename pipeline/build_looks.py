"""Landmark finishes: marks single buildings in public/tiles/buildings.bin so the facade shader gives them their real materials.
Run after export_raw.py; safe to run again. The number goes in the table's 'src' column (which the shader does not otherwise use) as 100 + look."""
import json, numpy as np
from config import *
LOOK = {  # bin: (look, name)
    1088469: (1, "One World Trade Center: blue mirror glass"), 1086510: (2, "7 World Trade Center: pale blue glass"), 1088797: (2, "3 World Trade Center"), 1088795: (2, "4 World Trade Center"),
    1087485: (3, "8 Spruce Street: rippled stainless steel"), 1087167: (4, "Woolworth Building: cream terracotta, green copper crown"), 1001018: (5, "40 Wall Street: green copper crown"),
    1090184: (6, "220 Central Park South: limestone"), 1015219: (6, "Macy's: limestone upper blocks"), 1035381: (7, "Grand Central Terminal: limestone, green copper roofs")}
# glass and metal towers whose finish everybody knows: glass colour + kind of wall (src/facade.js)
GRAY, BLUE, GREEN, SILVER, BRONZE = range(5); GLASS, PALE_PIERS, DARK_PIERS, PALE_BANDS, DARK_BANDS = (0, 5, 10, 15, 20)
FINISH = {1035794: (BRONZE + GLASS, "Trump Tower: dark bronze glass"), 1090825: (SILVER + GLASS, "One Vanderbilt"), 1090180: (SILVER + GLASS, "Central Park Tower"), 1023728: (BRONZE + PALE_PIERS, "111 West 57th Street: terracotta piers, bronze"), 1088565: (BLUE + GLASS, "One57"), 1090777: (GRAY + GLASS, "53 West 53rd Street"), 1087268: (BLUE + GLASS, "Bank of America Tower"),
    1091010: (BRONZE + DARK_PIERS, "270 Park Avenue"), 1088961: (SILVER + GLASS, "30 Hudson Yards"), 1090274: (GRAY + GLASS, "50 Hudson Yards"), 1089664: (BLUE + GLASS, "Manhattan West"), 1089972: (GRAY + GLASS, "Manhattan West"), 1090122: (GRAY + GLASS, "The Spiral"), 1036465: (BRONZE + DARK_PIERS, "Seagram Building"),
    1035732: (GREEN + GLASS, "Lever House"), 1083875: (GREEN + GLASS, "United Nations Secretariat"), 1014387: (BRONZE + DARK_PIERS, "One Penn Plaza"), 1087186: (GRAY + PALE_BANDS, "New York Times Building: pale ceramic rods"), 1026318: (GRAY + GLASS, "Deutsche Bank Center"), 1025451: (SILVER + GLASS, "Hearst Tower"),
    1036474: (GRAY + PALE_BANDS, "Citigroup Center: aluminium bands"), 1036467: (GREEN + GLASS, "599 Lexington Avenue"), 1035071: (BRONZE + GLASS, "9 West 57th Street"), 1036082: (GRAY + PALE_PIERS, "General Motors Building: white marble piers"), 1022706: (GRAY + PALE_PIERS, "1251 Avenue of the Americas: limestone piers"), 1022693: (BRONZE + PALE_PIERS, "1221 Avenue of the Americas"),
    1022678: (GRAY + PALE_PIERS, "1211 Avenue of the Americas"), 1022709: (GRAY + PALE_PIERS, "Time-Life Building"), 1081406: (BRONZE + DARK_PIERS, "CBS Building: black granite piers"), 1034196: (BRONZE + PALE_PIERS, "Grace Building: travertine"), 1086160: (SILVER + PALE_BANDS, "731 Lexington Avenue"), 1001021: (SILVER + PALE_PIERS, "28 Liberty Street: aluminium piers"),
    1001068: (BRONZE + DARK_BANDS, "One Liberty Plaza: black steel bands"), 1087239: (BLUE + GLASS, "200 West Street"), 1023157: (GRAY + PALE_PIERS, "Equitable Center"), 1083346: (GRAY + PALE_BANDS, "55 Water Street"), 1085630: (GRAY + PALE_PIERS, "MetLife Building: precast concrete piers"),
    1088798: (SILVER + PALE_BANDS, "9/11 Memorial Museum pavilion: bands of steel and glass")}
FINISH |= {1090832: (SILVER + GLASS, "125 Greenwich Street"), 1090192: (BLUE + GLASS, "50 West Street: curved blue glass"), 1089698: (BLUE + GLASS, "111 Murray Street"), 1089771: (SILVER + GLASS, "One Manhattan Square"), 1090860: (GRAY + GLASS, "45 Park Place"), 1090115: (GRAY + GLASS, "19 Dutch Street"),
    1000874: (GRAY + GLASS, "180 Maiden Lane"), 1000020: (SILVER + GLASS, "17 State Street: curved mirror glass"), 1088442: (GRAY + DARK_BANDS, "123 Washington Street"), 1090257: (GRAY + PALE_BANDS, "161 Maiden Lane: bare concrete floors, unfinished")}
# stone, concrete and metal grids of Lower Manhattan: numbers of GRID in src/facade.js
GRID = {1000058: (0, "225 Liberty Street"), 1000057: (0, "200 Liberty Street"), 1000059: (0, "200 Vesey Street"), 1000060: (0, "250 Vesey Street"), 1090562: (1, "130 William Street: dark concrete, arched windows"), 1000005: (2, "1 New York Plaza"), 1085517: (3, "33 Thomas Street: no windows"), 1001004: (4, "60 Wall Street"),
    1089428: (5, "30 Park Place: limestone"), 1000830: (5, "20 Exchange Place: limestone"), 1000815: (5, "1 Wall Street: limestone"), 1001677: (5, "Thurgood Marshall Courthouse: granite"), 1001007: (6, "70 Pine Street: buff brick"), 1001228: (6, "140 West Street: buff brick"), 1001027: (7, "140 Broadway: black aluminium"), 1075702: (7, "55 Church Street: black glass"),
    1090475: (8, "25 Park Row"), 1089791: (8, "5 Beekman Street"), 1001674: (8, "26 Federal Plaza"), 1001389: (9, "375 Pearl Street: white ribs"), 1087947: (10, "10 Barclay Street"),
    1085935: (11, "Chelsea Piers: blue steel"), 1012255: (11, "Chelsea Piers: blue steel"), 1012253: (12, "Pier 57"), 1012249: (12, "Pier 40"), 1012261: (12, "Pier 76"), 1027180: (12, "Pier 88"), 1070114: (12, "Pier 90"), 1088917: (12, "Pier 92"), 1027184: (12, "Pier 94"), 1087587: (12, "Passenger ship terminal"), 1089010: (12, "Pier 84"), 1027181: (12, "Pier 83"), 1089013: (12, "Pier 86"), 1089014: (12, "Pier 86"), 1085492: (8, "Pier A")}
# Rockefeller Center: Indiana limestone piers, dark aluminium between the windows
ROCK = {1076262: "30 Rockefeller Plaza", 1083859: "50 Rockefeller Plaza", 1083860: "International Building", 1083861: "1270 Avenue of the Americas", 1083862: "Radio City Music Hall", 1077284: "30 Rockefeller Plaza, studios", 1077286: "1 Rockefeller Plaza", 1077287: "1230 Avenue of the Americas", 1082656: "La Maison Francaise", 1075692: "British Empire Building", 1034506: "10 Rockefeller Plaza"}; GRID |= {b: (14 if b in (1082656, 1075692) else 13, n) for b, n in ROCK.items()}
NO_SHOPS = (*ROCK, 1085935, 1012255, 1012253, 1012249, 1012261, 1027180, 1070114, 1088917, 1027184, 1087587, 1089014, 1085492, 1085517, 1001389, 1000057, 1000058, 1000059, 1000060, 1088798, 1089308)  # memorial museum; the unfinished base of 2 World Trade Center
A = json.loads((WORK / "buildings.json").read_text()); T = np.fromfile(OUT / "buildings.bin", "<f4").reshape(-1, 12); assert len(T) == len(A); ix = {a["bin"]: i for i, a in enumerate(A)}
T[:, 9] = [a["src"] for a in A]
for b, (k, name) in LOOK.items(): T[ix[b], 9] = 100 + k; T[ix[b], 3] = 6 if k in (6, 7) else T[ix[b], 3]; print(ix[b], name, "height", round(A[ix[b]]["h"], 1))
for b, (k, name) in FINISH.items(): T[ix[b], 9] = 110 + k; T[ix[b], 3] = 4  # drawn as a curtain wall
for b, (k, name) in GRID.items(): T[ix[b], 9] = 140 + k; T[ix[b], 3] = 5  # plain walls, no cornice
for b in NO_SHOPS: T[ix[b], 6] = 0
print("finishes", len(FINISH), "grids", len(GRID)); T.tofile(OUT / "buildings.bin")
