"""Shared constants. Local frame: x=east, y=up, z=-north (metres), origin = ORIGIN in EPSG:32118."""
from pathlib import Path
from pyproj import Transformer
ROOT = Path(__file__).resolve().parent.parent
RAW, WORK = ROOT / "data/raw", ROOT / "data/work"
OUT = ROOT / "public/tiles"
CRS = "EPSG:32118"                        # NAD83 / New York Long Island, metres
FT = 1200 / 3937                          # US survey foot -> metre
ORIGIN_LL = (-73.985656, 40.748433)       # Empire State Building
to_m = Transformer.from_crs("EPSG:4326", CRS, always_xy=True)
to_ll = Transformer.from_crs(CRS, "EPSG:4326", always_xy=True)
OX, OY = to_m.transform(*ORIGIN_LL)
# (west, south, east, north)
MANHATTAN = (-74.050, 40.680, -73.905, 40.882)   # incl. Liberty, Governors, Roosevelt Is.
CONTEXT = (-74.090, 40.640, -73.870, 40.900)     # Brooklyn / Queens / Bronx / NJ skyline
