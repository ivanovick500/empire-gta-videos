#!/usr/bin/env python3
"""v2 shot table (4K / native vertical sources) -> shots.json + one preview sheet (mid-frame of every shot as a 9:16 crop)."""
import json, subprocess
from PIL import Image

# name, file, ss, dur, kind (L landscape crop, V native vertical, S still mp4), fx0, fx1  (fx = None -> auto from hot pixels / 0.5)
PLAN = [
    ("s0a_kilauea_v", "px/33378632.mp4", 0.6, 2.7, "V", None, None),
    ("s0b_iceland_sunset", "px/37829461.mp4", 5.0, 2.7, "L", "auto", None),
    ("s1a_molten_flow", "px/20217377.mp4", 0.8, 3.7, "L", "auto", None),
    ("s1b_steam_crater", "px/6497571.mp4", 3.0, 3.1, "L", 0.40, 0.60),
    ("s1c_fountain_bursts", "px/13438865.mp4", 2.5, 2.6, "L", "auto", None),
    ("s2a_gas_and_glow", "px/32163562.mp4", 1.0, 4.8, "L", 0.12, 0.42),
    ("s2b_bubbling_fountain", "px/13438865.mp4", 8.5, 6.2, "L", "auto", None),
    ("s3a_lava_river", "px/17675069.mp4", 2.0, 4.2, "L", "auto", None),
    ("s3b_lava_flow_bright", "px/20217377.mp4", 6.5, 4.0, "L", "auto", None),
    ("s3c_colima_explosion_v", "px/39904534.mp4", 2.5, 4.9, "V", None, None),
    ("s4a_radar", "kb/radar.mp4", 0.0, 2.9, "S", None, None),
    ("s4b_cracked_ground", "px/34287480.mp4", 2.0, 4.8, "L", 0.30, 0.70),
    ("s4c_steam_vent_v", "px/39707334.mp4", 3.0, 4.7, "V", None, None),
    ("s5a_sarychev", "kb/sarychev.mp4", 0.0, 4.0, "S", None, None),
    ("s5b_etna_plume_v", "px/29171249.mp4", 3.0, 3.4, "V", None, None),
    ("s5c_misr", "kb/misr.mp4", 0.0, 3.5, "S", None, None),
    ("end_cone_v", "px/40682184.mp4", 0.0, 7.0, "V", None, None),
]
T = json.load(open("timing.json"))
B = [0.0] + T["bounds"] + [T["total"]]
assert len(B) == len(PLAN) + 1, (len(B), len(PLAN))
PLAN = [(n, f, ss, round(B[i + 1] - B[i], 3), k, a, b) for i, (n, f, ss, d, k, a, b) in enumerate(PLAN)]
assert all(p[3] > 1.5 for p in PLAN), [p[3] for p in PLAN]
assert abs(sum(p[3] for p in PLAN) - T["total"]) < 0.01, sum(p[3] for p in PLAN)


def frame(f, t, vf, size):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", "%.2f" % t, "-i", f, "-frames:v", "1", "-vf", vf,
                        "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return r.stdout


def centroid(f, ss, dur):
    xs, tot = 0.0, 0.0
    w, h = 320, 180
    for q in (0.15, 0.5, 0.85):
        raw = frame(f, ss + dur * q, "scale=%d:%d" % (w, h), None)
        if len(raw) < w * h * 3:
            continue
        for y in range(0, h, 2):
            row = y * w * 3
            for x in range(0, w, 2):
                r, g, b = raw[row + x * 3], raw[row + x * 3 + 1], raw[row + x * 3 + 2]
                v = (r - b) - 90
                if r > 150 and v > 0:
                    xs += x * v
                    tot += v
    return (xs / tot / w) if tot > 0 else 0.5


shots = []
for name, f, ss, dur, kind, fx0, fx1 in PLAN:
    sh = {"name": name, "f": f, "ss": ss, "src": dur, "dur": dur, "kind": kind}
    if kind == "L":
        if fx0 == "auto":
            c = centroid(f, ss, dur)
            fx0 = round(min(max((c - 0.1583) / 0.6833, 0.0), 1.0), 3)
        sh["fx0"] = fx0
        sh["fx1"] = fx0 if fx1 is None else fx1
    shots.append(sh)
json.dump(shots, open("shots.json", "w"), indent=1)

TW, TH = 150, 267
tiles = []
for sh in shots:
    t = sh["ss"] + sh["dur"] * 0.5
    if sh["kind"] == "L":
        fx = (sh["fx0"] + sh["fx1"]) / 2
        vf = "crop=trunc(ih*9/16/2)*2:ih:(iw-ow)*%.3f:0,scale=%d:%d:flags=lanczos" % (fx, TW, TH)
    else:
        vf = "scale=%d:%d:flags=lanczos" % (TW, TH)
    raw = frame(sh["f"], t, vf, None)
    tiles.append(Image.frombytes("RGB", (TW, TH), raw) if len(raw) >= TW * TH * 3 else Image.new("RGB", (TW, TH), (90, 0, 0)))
cols = 9
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (TW + 3), rows * (TH + 3)))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (TW + 3), (i // cols) * (TH + 3)))
sheet.save("_preview.jpg", quality=84)
for i, sh in enumerate(shots):
    print(i, sh["name"], sh.get("fx0"), sh.get("fx1"))
