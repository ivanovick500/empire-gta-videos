#!/usr/bin/env python3
"""v2 assembler: 4K / native-vertical shots (crop at source resolution, then one clean downscale) + grad + avatar end card + subs.ass + narration."""
import json, subprocess, sys, os
W, H, FPS = 1080, 1920, 30
_T = json.load(open("timing.json"))
TOTAL, ENDC = _T["total"], _T["end_card"]
shots = json.load(open("shots.json"))
out = sys.argv[1] if len(sys.argv) > 1 else "out.mp4"
preset = sys.argv[2] if len(sys.argv) > 2 else "fast"
assert abs(sum(s["dur"] for s in shots) - TOTAL) < 0.06, sum(s["dur"] for s in shots)


def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", f], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    return int(s["width"]), int(s["height"])


inputs, fc, labels = [], [], []
for i, sh in enumerate(shots):
    w, h = probe(sh["f"])
    inputs += ["-ss", "%.3f" % sh["ss"], "-t", "%.3f" % sh["src"], "-i", sh["f"]]
    base = "[%d:v]setpts=(PTS-STARTPTS)*%.5f,fps=%d" % (i, sh["dur"] / sh["src"], FPS)
    if sh["kind"] == "L":
        cw = (int(h * 9 / 16) // 2) * 2
        x = "(iw-%d)*(%.3f+(%.3f)*min(t/%.3f,1))" % (cw, sh["fx0"], sh["fx1"] - sh["fx0"], sh["dur"])
        fc.append(base + ",crop=%d:%d:x='%s':y=0,scale=%d:%d:flags=lanczos,setsar=1,format=yuv420p[v%d]" % (cw, h, x, W, H, i))
    elif (w, h) == (W, H):
        fc.append(base + ",setsar=1,format=yuv420p[v%d]" % i)
    else:
        fc.append(base + ",scale=%d:%d:flags=lanczos,setsar=1,format=yuv420p[v%d]" % (W, H, i))
    labels.append("[v%d]" % i)
n = len(shots)
inputs += ["-loop", "1", "-framerate", "30", "-t", "%.3f" % TOTAL, "-i", "grad.png"]
inputs += ["-loop", "1", "-framerate", "30", "-t", "%.3f" % TOTAL, "-i", "/home/claude/work/avatar/avatar.png"]
inputs += ["-i", "narr_ln.wav"]
fc.append("".join(labels) + "concat=n=%d:v=1:a=0[vc]" % n)
fc.append("[vc][%d:v]overlay=0:0:format=auto[vg]" % n)
fc.append("[%d:v]scale=440:440,format=rgba[av]" % (n + 1))
fc.append("[vg]drawbox=x=0:y=0:w=iw:h=ih:color=0x0b1d3a@0.80:t=fill:enable='gte(t,%.3f)'[vd]" % ENDC)
fc.append("[vd][av]overlay=x=(W-w)/2:y=340:enable='gte(t,%.3f)'[vo]" % (ENDC + 0.1))
fc.append("[vo]ass=subs.ass,fade=t=in:st=0:d=0.3,fade=t=out:st=%.2f:d=0.45,format=yuv420p[vf]" % (TOTAL - 0.45))
open("fc.txt", "w").write(";\n".join(fc))
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostats"] + inputs + [
    "-filter_complex_script", "fc.txt", "-map", "[vf]", "-map", "%d:a" % (n + 2),
    "-af", "afade=t=out:st=%.2f:d=0.45" % (TOTAL - 0.45), "-t", "%.3f" % TOTAL, "-r", "30",
    "-c:v", "libx264", "-preset", preset, "-crf", "17", "-maxrate", "18M", "-bufsize", "36M", "-profile:v", "high", "-pix_fmt", "yuv420p",
    "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", out + ".tmp.mp4"]
r = subprocess.run(cmd)
if r.returncode == 0:
    os.rename(out + ".tmp.mp4", out)
    print("OK", out, round(os.path.getsize(out) / 1e6, 1), "MB")
else:
    print("FAIL", r.returncode)
    sys.exit(1)
