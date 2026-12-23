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
NO_SHOPS = (1088798, 1089308)  # memorial museum; the unfinished base of 2 World Trade Center
A = json.loads((WORK / "buildings.json").read_text()); T = np.fromfile(OUT / "buildings.bin", "<f4").reshape(-1, 12); assert len(T) == len(A); ix = {a["bin"]: i for i, a in enumerate(A)}
T[:, 9] = [a["src"] for a in A]
for b, (k, name) in LOOK.items(): T[ix[b], 9] = 100 + k; T[ix[b], 3] = 6 if k in (6, 7) else T[ix[b], 3]; print(ix[b], name, "height", round(A[ix[b]]["h"], 1))
for b, (k, name) in FINISH.items(): T[ix[b], 9] = 110 + k; T[ix[b], 3] = 4  # drawn as a curtain wall
for b in NO_SHOPS: T[ix[b], 6] = 0
print("finishes", len(FINISH)); T.tofile(OUT / "buildings.bin")
