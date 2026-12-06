import json, os, subprocess, sys, time
d = json.load(open("px_files.json"))
which = sys.argv[1]          # prev | best
ids = sys.argv[2:] or list(d)
idx = {"prev": 0, "mid": 1, "best": 2}[which]
outdir = "px/prev" if which == "prev" else "px"
for i in ids:
    out = "%s/%s.mp4" % (outdir, i)
    if os.path.exists(out) and os.path.getsize(out) > 200000:
        continue
    url = "https://videos.pexels.com/video-files/" + d[i][idx]
    r = subprocess.run(["curl", "-sS", "-L", "--max-time", "300", "-o", out + ".part", "-w", "%{http_code} %{size_download}", url], capture_output=True, text=True)
    code, size = (r.stdout.split() + ["0", "0"])[:2]
    if code == "200" and int(size) > 200000:
        os.replace(out + ".part", out)
        print(i, which, "ok", round(int(size) / 1e6, 1), "MB", flush=True)
    else:
        print(i, which, "FAIL", code, size, r.stderr[:100], flush=True)
        if os.path.exists(out + ".part"):
            os.remove(out + ".part")
