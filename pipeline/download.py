"""Download every source. Resumable, concurrent. Usage: python pipeline/download.py [group ...]"""
import concurrent.futures as cf, datetime, gzip, hashlib, json, sys, threading, time
import requests
from config import RAW, MANHATTAN, CONTEXT
UA = {"User-Agent": "manhattan3d-pipeline/0.1"}
SOC = "https://data.cityofnewyork.us"
lock = threading.Lock()

def record(name, path, **kw):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    entry = dict(file=path.name, bytes=path.stat().st_size, sha256=h.hexdigest(),
                 retrieved=datetime.date.today().isoformat(), **kw)
    d = RAW / "manifest"; d.mkdir(parents=True, exist_ok=True)
    (d / f"{name}.json").write_text(json.dumps(entry, indent=1))
    print(f"OK {name} {entry['bytes']/1e6:.1f}MB", flush=True)

def get(url, **kw):
    for i in range(5):
        try:
            r = requests.get(url, headers={**UA, **kw.pop("headers", {})}, timeout=(20, 180), **kw)
            if r.status_code in (200, 206): return r
            err = f"{r.status_code} {r.text[:200]}"
            if r.status_code in (400, 404): break
        except requests.RequestException as e: err = str(e)
        time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url}: {err}")

def bulk(name, url, parts=8):
    """Ranged parallel download of one large file."""
    out = RAW / url.rsplit("/", 1)[1]
    if (RAW / "manifest" / f"{name}.json").exists(): return
    n = int(requests.head(url, headers=UA, timeout=30, allow_redirects=True).headers["content-length"])
    step = 16 << 20; spans = [(a, min(a + step, n) - 1) for a in range(0, n, step)]
    tmp = out.with_suffix(".part"); done_f = out.with_suffix(".done")
    done = set(json.loads(done_f.read_text())) if done_f.exists() and tmp.exists() else set()
    if not tmp.exists():
        with open(tmp, "wb") as f: f.truncate(n)
    def one(s):
        if s[0] in done: return
        b = get(url, headers={"Range": f"bytes={s[0]}-{s[1]}"}).content
        assert len(b) == s[1] - s[0] + 1
        with lock:
            with open(tmp, "r+b") as f: f.seek(s[0]); f.write(b)
            done.add(s[0]); done_f.write_text(json.dumps(list(done)))
    with cf.ThreadPoolExecutor(parts) as ex: list(ex.map(one, spans))
    out.unlink(missing_ok=True); tmp.rename(out); done_f.unlink()
    record(name, out, url=url)

def socrata(name, ds, where=None, bbox=None, geom="the_geom", select=None, geo=True, page=20000):
    """Export a filtered dataset to newline-delimited GeoJSON features / JSON rows (gz)."""
    out = RAW / f"{name}.ndjson.gz"
    if (RAW / "manifest" / f"{name}.json").exists(): return
    if bbox:
        w, s, e, n = bbox
        poly = f"POLYGON(({w} {s},{e} {s},{e} {n},{w} {n},{w} {s}))"
        c = f"intersects({geom},'{poly}')"; where = f"({where}) AND {c}" if where else c
    q = {"$where": where} if where else {}
    total = int(get(f"{SOC}/resource/{ds}.json", params={**q, "$select": "count(*) as n"}).json()[0]["n"])
    ext = "geojson" if geo else "json"
    def pg(off):
        p = {**q, "$limit": page, "$offset": off, "$order": ":id"}
        if select: p["$select"] = select
        d = get(f"{SOC}/resource/{ds}.{ext}", params=p).json()
        return d["features"] if geo else d
    n = 0
    with cf.ThreadPoolExecutor(3) as ex, gzip.open(out, "wt", encoding="utf8", compresslevel=3) as f:
        for rows in ex.map(pg, range(0, total, page)):
            for r in rows: f.write(json.dumps(r, separators=(",", ":")) + "\n"); n += 1
    assert n == total, f"{name}: got {n} of {total}"
    meta = get(f"{SOC}/api/views/{ds}.json").json()
    record(name, out, url=f"{SOC}/d/{ds}", rows=n, where=where,
           source_updated=datetime.date.fromtimestamp(meta["rowsUpdatedAt"]).isoformat())

def usgs(_=None):
    """3DEP 1 m bare-earth DEM (public domain); windowed remote read, resampled to 2 m in local CRS."""
    if (RAW / "manifest/dem.json").exists(): return
    import numpy as np, rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling
    from rasterio.transform import from_origin
    from config import CRS, to_m
    B = "https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/"
    T = [f"{B}NY_CMPG_2013/TIFF/USGS_one_meter_{t}_NY_CMPG_2013.tif" for t in ("x58y451","x58y452","x58y453","x59y451","x59y452","x59y453")]
    T += [f"{B}NJ_NE6County_B23/TIFF/USGS_1M_18_{t}_NJ_NE6County_B23.tif" for t in ("x58y451","x58y452","x58y453","x59y453")]
    w, s, e, n = CONTEXT; x0, y0 = to_m.transform(w, s); x1, y1 = to_m.transform(e, n)
    res = 2.0; W, H = int((x1 - x0) / res), int((y1 - y0) / res); tr = from_origin(x0, y1, res, res)
    def one(u):
        with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MULTIRANGE="YES", CPL_VSIL_CURL_CHUNK_SIZE=1 << 20, GDAL_HTTP_MAX_RETRY=5, GDAL_HTTP_RETRY_DELAY=2, GDAL_CACHEMAX=512):
            with rasterio.open(u) as r, WarpedVRT(r, crs=CRS, transform=tr, width=W, height=H, resampling=Resampling.average, nodata=-9999) as v:
                a = v.read(1).astype("float32"); print("dem", u[-34:], "valid", round(float((a > -999).mean()), 3), flush=True); return a
    with cf.ThreadPoolExecutor(5) as ex: arrs = list(ex.map(one, T))
    m = np.full((H, W), np.nan, "float32")
    for a in arrs: k = np.isnan(m) & (a > -999); m[k] = a[k]
    p = RAW / "dem_2m.tif"
    with rasterio.open(p, "w", driver="GTiff", width=W, height=H, count=1, dtype="float32", crs=CRS, transform=tr, nodata=float("nan"), compress="deflate", predictor=3, tiled=True) as o: o.write(m, 1)
    record("dem", p, url=T)

def overture(theme, typ, name, cols, where=""):
    if (RAW / "manifest" / f"{name}.json").exists(): return
    import duckdb
    w, s, e, n = CONTEXT; out = RAW / f"{name}.parquet"; R = "2026-12-16.0"
    c = duckdb.connect(); c.execute("INSTALL httpfs;LOAD httpfs;INSTALL spatial;LOAD spatial;SET s3_region='us-west-2';SET threads=6;SET memory_limit='6GB'")
    src = f"s3://overturemaps-us-west-2/release/{R}/theme={theme}/type={typ}/*"
    c.execute(f"COPY (SELECT {cols} FROM read_parquet('{src}',hive_partitioning=1) WHERE bbox.xmin<{e} AND bbox.xmax>{w} AND bbox.ymin<{n} AND bbox.ymax>{s} {where}) TO '{out.as_posix()}' (FORMAT parquet)")
    record(name, out, url=src, release=R)

def overpass(name, body, bbox=MANHATTAN):
    if (RAW / "manifest" / f"{name}.json").exists(): return
    w, s, e, n = bbox; q = f"[out:json][timeout:120][bbox:{s},{w},{n},{e}];({body});out geom;"
    for i in range(5):      # Overpass sheds load with 429/502/504; back off and retry
        r = requests.post("https://overpass-api.de/api/interpreter", data={"data": q}, headers=UA, timeout=150)
        if r.ok: break
        print("overpass", name, r.status_code, "retry", flush=True); time.sleep(10 * (i + 1))
    r.raise_for_status()
    p = RAW / f"{name}.json"; p.write_bytes(r.content); record(name, p, url="https://overpass-api.de", query=q)

def canopy():
    """Meta/WRI 1 m canopy height (CC BY 4.0): only the window over Manhattan is read."""
    if (RAW / "manifest/canopy.json").exists(): return
    import os, rasterio
    from rasterio.windows import from_bounds
    from rasterio.warp import transform_bounds
    u = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/032010110.tif"; p = RAW / "canopy.tif"
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY=5, GDAL_HTTP_RETRY_DELAY=2, GDAL_HTTP_USERAGENT=UA["User-Agent"]), rasterio.open("/vsicurl/" + u) as r:
        w = from_bounds(*transform_bounds("EPSG:4326", r.crs, *MANHATTAN), r.transform).round_offsets().round_lengths(); a = r.read(1, window=w)
        with rasterio.open(p, "w", driver="GTiff", width=a.shape[1], height=a.shape[0], count=1, dtype="uint8", crs=r.crs, transform=r.window_transform(w), compress="deflate", tiled=True) as o: o.write(a, 1)
    record("canopy", p, url=u, license="CC BY 4.0, Meta and World Resources Institute")

def plain(name, url, fn, **kw):
    if (RAW / "manifest" / f"{name}.json").exists(): return
    p = RAW / fn; p.write_bytes(get(url).content); record(name, p, url=url, **kw)

M = MANHATTAN
GROUPS = {
 "model": [lambda: bulk("multipatch", "https://s-media.nyc.gov/agencies/oti/DA_WISE_Multipatch.zip"),
           lambda: bulk("citygml", "https://s-media.nyc.gov/agencies/oti/DA_WISE_GML.zip")],
 "nyc": [lambda: socrata("footprints", "5zhs-2jue", bbox=CONTEXT),
         lambda: socrata("pluto", "64uk-42ks", "borocode='1'", geo=False, select="bbl,address,bldgclass,landuse,numfloors,yearbuilt,yearalter1,yearalter2,numbldgs,histdist,landmark,bldgarea,retailarea,officearea,resarea,unitsres,latitude,longitude")],
 "find": [lambda: socrata("addresses", "uf93-f8nk", "boroughcode='1'", page=50000),
         lambda: socrata("places", "t95h-5fsr", "boroughcode='1'")],
 "streets": [lambda: socrata("centerline", "inkn-q76z", bbox=M),
         lambda: socrata("roadbed", "i36f-5ih7", bbox=M, page=5000),
         lambda: socrata("sidewalk", "52n9-sdep", bbox=M, page=5000),
         lambda: socrata("spots", "9uxf-ng6q", bbox=M)],
 "land": [lambda: socrata("shoreline", "59xk-wagz", bbox=CONTEXT),
         lambda: socrata("hydro", "pjs3-c3z5", bbox=CONTEXT, page=1000),
         lambda: socrata("hydrostruct", "6hbv-tek4", bbox=CONTEXT),
         lambda: socrata("parks", "y6ja-fw4f", bbox=CONTEXT, page=5000),
         lambda: socrata("openspace", "b7j8-z8a7", bbox=M, page=5000),
         lambda: socrata("treepoints", "hn5i-inap", "tpstructure='Full'", bbox=M, geom="location", geo=False, select="dbh,genusspecies,tpcondition,location", page=50000),
         lambda: socrata("trees", "uvpi-gqnh", "borocode='1'", geo=False, select="tree_dbh,status,spc_common,latitude,longitude")],
 "dem": [usgs],
 "canopy": [canopy],
 "coast": [lambda: plain("ne_land", "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_land.geojson", "ne_10m_land.geojson", license="public domain, Natural Earth")],
 "overture": [lambda: overture("buildings", "building", "ov_buildings", "id,height,num_floors,min_height,names.primary AS name,class,sources[1].dataset AS src,ST_AsWKB(geometry) AS wkb")],
 "osm": [lambda: overpass("osm_bridges", 'way["man_made"="bridge"];way["bridge"]["highway"~"motorway|trunk|primary|secondary"];'),
         lambda: overpass("osm_landmarks", 'nwr["bridge:support"];nwr["name"~"^(Statue of Liberty|Vessel|TKTS|Bethesda Fountain|Belvedere Castle|Washington Square Arch|Prometheus|Wollman Rink|Charging Bull|Little Island|Bow Bridge)$"];way["man_made"="bridge"]["name"];'),
         lambda: overpass("osm_parts", 'way["building:part"];relation["building:part"];'),
         lambda: overpass("osm_street", 'node["highway"~"traffic_signals|crossing|street_lamp"];way["natural"="wood"];way["leisure"~"pitch|garden"];way["highway"~"footway|path|cycleway"]["footway"!="sidewalk"];node["natural"="tree"];')],
}
if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True); fail = []
    jobs = [j for g in (sys.argv[1:] or GROUPS) for j in GROUPS[g]]
    with cf.ThreadPoolExecutor(3) as ex:
        for f in [ex.submit(j) for j in jobs]:
            try: f.result()
            except Exception as x: fail.append(x); print("FAIL", str(x)[:400], flush=True)
    sys.exit(bool(fail))
