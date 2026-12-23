"""The baked walk must stay in place, loop without a jump, and plant its feet: a planted foot may not slide on the ground."""
import gzip, json, struct, sys, numpy as np
b = gzip.open("public/tiles/people.bin").read(); n = struct.unpack("<I", b[:4])[0]; h = json.loads(b[4:4 + n]); N, F, W = h["nv"], h["frames"], h["walk"]; P = np.frombuffer(b, "<f2", N * F * 4, 4 + n).reshape(F, N, 4)[..., :3].astype(float); bad = 0
for p in h["people"]:
    l = p["lods"][0]; q = P[:W, l["v0"]:l["v0"] + l["nv"]]; y = q[..., 1]; torso = (y[0] > .9) & (y[0] < 1.3) & (np.abs(q[0, :, 2]) < .15)  # trunk only, no swinging hands
    drift = np.ptp(q[:, torso, 0].mean(1)); step = np.abs(np.diff(np.concatenate([q, q[:1]]), axis=0)).max((1, 2)); jump = step[-1] / step[:-1].max()
    g = q[..., 0] + (np.arange(W) * p["stride"] / W)[:, None]; sole = y[:-1] < .025; sole &= y[1:] < .025; slide = np.median(np.abs(np.diff(g, axis=0))[sole]) * W / p["period"]  # m/s of points in contact
    ok = drift < .12 and jump < 1.15 and slide < .25; bad += not ok; print("PASS" if ok else "FAIL", p["name"], f"drift {drift:.2f} m, loop jump x{jump:.2f}, foot slide {slide:.2f} m/s, speed {p['stride'] / p['period']:.2f} m/s")
sys.exit(bad > 0)
