"""Landmark finishes: marks single buildings in public/tiles/buildings.bin so the facade shader gives them their real materials.
Run after export_raw.py; safe to run again. The number goes in the table's 'src' column (which the shader does not otherwise use) as 100 + look."""
import json, numpy as np
from config import *
LOOK = {  # bin: (look, name)
    1088469: (1, "One World Trade Center: blue mirror glass"), 1086510: (2, "7 World Trade Center: pale blue glass"), 1088797: (2, "3 World Trade Center"), 1088795: (2, "4 World Trade Center"),
    1087485: (3, "8 Spruce Street: rippled stainless steel"), 1087167: (4, "Woolworth Building: cream terracotta, green copper crown"), 1001018: (5, "40 Wall Street: green copper crown")}
A = json.loads((WORK / "buildings.json").read_text()); T = np.fromfile(OUT / "buildings.bin", "<f4").reshape(-1, 12); assert len(T) == len(A); ix = {a["bin"]: i for i, a in enumerate(A)}
T[:, 9] = [a["src"] for a in A]
for b, (k, name) in LOOK.items(): T[ix[b], 9] = 100 + k; print(ix[b], name, "height", round(A[ix[b]]["h"], 1))
T.tofile(OUT / "buildings.bin")
