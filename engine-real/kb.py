#!/usr/bin/env python3
"""Ken Burns for still photos: smooth sub-pixel push-in rendered with PIL and piped to ffmpeg (1080x1920, 30 fps)."""
import json, math, os, subprocess, sys
from PIL import Image

W, H, FPS = 1080, 1920, 30
specs = json.load(open("kb.json"))
only = sys.argv[1:]
os.makedirs("kb", exist_ok=True)


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)


for s in specs:
    if only and s["name"] not in only:
        continue
    out = "kb/%s.mp4" % s["name"]
    if os.path.exists(out):
        print("skip", out)
        continue
    im = Image.open(s["file"]).convert("RGB")
    cb = s.get("cut_bottom", 0)
    if cb:
        im = im.crop((0, 0, im.width, int(im.height * (1 - cb))))
    iw, ih = im.size
    n = int(round(s["dur"] * FPS))
    (cx0, cy0, h0), (cx1, cy1, h1) = s["a"], s["b"]
    p = subprocess.Popen(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "16", "-pix_fmt", "yuv420p", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    for k in range(n):
        t = ease(k / max(1, n - 1))
        cx = (cx0 + (cx1 - cx0) * t) * iw
        cy = (cy0 + (cy1 - cy0) * t) * ih
        bh = (h0 + (h1 - h0) * t) * ih
        bw = bh * W / H
        if bw > iw:
            bw = iw
            bh = bw * H / W
        x0 = min(max(cx - bw / 2, 0), iw - bw)
        y0 = min(max(cy - bh / 2, 0), ih - bh)
        fr = im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + bw, y0 + bh))
        p.stdin.write(fr.tobytes())
    p.stdin.close()
    rc = p.wait()
    if rc == 0:
        os.rename(out + ".tmp.mp4", out)
        print("ok", out, n, "frames", flush=True)
    else:
        print("FAIL", out, rc)
        sys.exit(1)
