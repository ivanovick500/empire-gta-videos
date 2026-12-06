#!/usr/bin/env python3
"""Build subs.ass (captions, FACT pill, stamps, follow chip, end card text) for the volcano real-footage test."""
import re, json
from PIL import ImageFont

FONT = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
OFF, TAIL = 350, 550   # narration starts OFF ms into the video; video ends TAIL ms after the last word
_W = json.load(open("words_asr.json"))   # [[text, start_ms, end_ms], ...] from the transcription of narr_raw.wav
S = [int(w[1]) + OFF for w in _W]
EA = [int(w[2]) + OFF for w in _W]
TOTAL = EA[-1] + TAIL
ACC, WH, NAVY = "&H4DC9FF&", "&HFFFFFF&", "&H3A1D0B&"
CY = 1240

toks = open("narr_text.txt").read().split()
assert len(toks) == len(S), (len(toks), len(S))
for i in range(1, len(S)):
    if S[i] <= S[i - 1]:
        S[i] = S[i - 1] + 40
N = len(S)
E = []
for i, t in enumerate(toks):
    nxt = S[i + 1] if i + 1 < N else S[i] + 600
    if re.search(r"[.?!]$", t): e = min(nxt, S[i] + 700)
    elif t.endswith(","): e = min(nxt, S[i] + 600)
    else: e = nxt
    E.append(e)
E[-1] = TOTAL - 100

# ---- anchors by word index (scene starts, stamps, shot cuts) ----
SC = [S[12] - 300, S[31] - 300, S[55] - 300, S[82] - 300, S[109] - 300]   # FACT 1..5 start (300 ms before the number word)
ENDC = S[134] - 300                                                         # end card = CTA ("So, which volcano...")
SCENES = [(SC[0], SC[1], 1), (SC[1], SC[2], 2), (SC[2], SC[3], 3), (SC[3], SC[4], 4), (SC[4], ENDC, 5)]
ST = [("MAGMA = UNDERGROUND", 16, 21), ("LAVA = SURFACE", 22, 30), ("GAS + PRESSURE", 34, 43), ("BUBBLES FORM", 44, 54),
      ("RUNNY = LAVA FLOWS", 58, 70), ("STICKY = EXPLOSIVE", 71, 81), ("QUAKES · SWELLING · GAS", 86, 95),
      ("SOME BLASTS: NO WARNING", 96, 108), ("NOT WOOD ASH", 112, 115), ("ROCK + GLASS", 116, 123),
      ("JET ENGINE HAZARD", 125, 128), ("SATELLITES TRACK PLUMES", 130, 133)]
def _scene_end(t):
    for (a, b, n) in SCENES:
        if a <= t < b: return b
    return TOTAL
STAMPS = []
for k, (txt, f, l) in enumerate(ST):
    a, b = S[f], EA[l] + 150
    if k + 1 < len(ST): b = min(b, S[ST[k + 1][1]])
    STAMPS.append((txt, a, min(b, _scene_end(a))))
BOUNDS = [S[4] - 50, SC[0], S[16], S[22], SC[1], S[40], SC[2], S[62] - 100, S[71] - 100, SC[3], S[86] - 100, S[96] - 200, SC[4], S[116], S[124], ENDC]
json.dump({"total": TOTAL / 1000, "end_card": ENDC / 1000, "bounds": [round(b / 1000, 3) for b in BOUNDS]}, open("timing.json", "w"))


def ts(ms):
    cs = int(round(max(0, ms) / 10.0))
    h, r = divmod(cs, 360000); m, r = divmod(r, 6000); s, c = divmod(r, 100)
    return "%d:%02d:%02d.%02d" % (h, m, s, c)

F104 = ImageFont.truetype(FONT, 104)
F56 = ImageFont.truetype(FONT, 56)
F52 = ImageFont.truetype(FONT, 52)
F44 = ImageFont.truetype(FONT, 44)
def disp(t): return t.upper()

groups, cur = [], []
for i, t in enumerate(toks):
    cur.append(i)
    brk = bool(re.search(r"[.?!]$", t)) or (t.endswith(",") and len(cur) >= 2)
    if not brk and i + 1 < N:
        nxt = " ".join(disp(toks[j]) for j in cur + [i + 1])
        if F104.getlength(nxt) + 20 > 940 or len(cur) >= 4: brk = True
    if brk:
        groups.append(cur); cur = []
if cur: groups.append(cur)

ev = []
for gi, g in enumerate(groups):
    ge = E[g[-1]] + 150
    if gi + 1 < len(groups):
        ge = min(ge, S[groups[gi + 1][0]] - 60)
    ge = max(ge, S[g[-1]] + 120)
    if gi + 1 < len(groups):
        ge = max(min(ge, S[groups[gi + 1][0]] - 60), S[g[-1]] + 20)
    for k, i in enumerate(g):
        a = S[i] - (60 if k == 0 else 0)
        b = S[g[k + 1]] if k + 1 < len(g) else ge
        txt = " ".join(("{\\c%s}" % (ACC if j == i else WH)) + disp(toks[j]) for j in g)
        pop = "\\fscx90\\fscy90\\t(0,110,\\fscx100\\fscy100)" if k == 0 else ""
        ev.append("Dialogue: 0,%s,%s,Cap,,0,0,0,,{\\an5\\pos(540,%d)%s}%s" % (ts(a), ts(b), CY, pop, txt))

def rr(w, h, r):
    return ("m {r} 0 l {a} 0 b {w} 0 {w} 0 {w} {r} l {w} {b} b {w} {h} {w} {h} {a} {h} l {r} {h} b 0 {h} 0 {h} 0 {b} l 0 {r} b 0 0 0 0 {r} 0"
            .format(r=r, a=w - r, w=w, h=h, b=h - r))

def pill(a, b, txt, x, y, font, h, padx, fill, fg, anchor="left", border=None, fill_alpha="&H00&", style="Pill", fad="\\fad(150,0)"):
    wd = int(font.getlength(txt) + len(txt) + 2 * padx)
    x0 = x if anchor == "left" else (x - wd // 2 if anchor == "center" else x - wd)
    bt = "\\bord%d\\3c%s" % (border[0], border[1]) if border else "\\bord0"
    ev.append("Dialogue: 1,%s,%s,%s,,0,0,0,,{\\an7\\pos(%d,%d)%s\\1c%s\\1a%s%s\\shad0\\p1}%s{\\p0}" % (ts(a), ts(b), style, x0, y, fad, fill, fill_alpha, bt, rr(wd, h, h // 2)))
    ev.append("Dialogue: 2,%s,%s,%s,,0,0,0,,{\\an5\\pos(%d,%d)%s\\1c%s}%s" % (ts(a), ts(b), style, x0 + wd // 2, y + h // 2 + 4, fad, fg, txt))

for (a, b, n) in SCENES:
    pill(a, b, "FACT %d/5" % n, 60, 250, F52, 84, 30, ACC, NAVY)
pill(9000, 11600, "+ FOLLOW", 1020, 250, F52, 84, 30, "&H3A1D0B&", WH, anchor="right", border=(4, WH), fill_alpha="&H30&")
for (txt, a, b) in STAMPS:
    pill(a, b, txt, 540, 390, F56, 100, 40, "&H3A1D0B&", WH, anchor="center", border=(5, ACC), fill_alpha="&H28&", style="Stamp")

# credit line (whole video) and end card text
ev.append("Dialogue: 3,%s,%s,Small,,0,0,0,,{\\an5\\pos(540,1480)\\1a&H50&}Footage: Pexels · NASA (free to use)" % (ts(0), ts(TOTAL)))
ev.append("Dialogue: 2,%s,%s,Brand,,0,0,0,,{\\an5\\pos(540,900)\\fad(300,0)}WORLD REVEALED DAILY" % (ts(ENDC + 100), ts(TOTAL)))
ev.append("Dialogue: 2,%s,%s,Small,,0,0,0,,{\\an5\\pos(540,990)\\fad(300,0)}Discover what you can't see." % (ts(ENDC + 300), ts(TOTAL)))
pill(ENDC + 600, TOTAL, "LIKE · SUBSCRIBE · FOLLOW", 540, 1560, F44, 84, 40, ACC, NAVY, anchor="center", fad="\\fad(300,0)")

hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Anton,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,1,0,1,9,4,5,40,40,0,1
Style: Pill,Anton,52,&H003A1D0B,&H003A1D0B,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: Stamp,Anton,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,0,0,5,0,0,0,1
Style: Brand,Anton,96,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,2,0,1,6,3,5,0,0,0,1
Style: Small,Inter,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,3,2,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open("subs.ass", "w", encoding="utf-8").write(hdr + "\n".join(ev) + "\n")
print("events", len(ev), "groups", len(groups))
print(" | ".join(" ".join(disp(toks[j]) for j in g) for g in groups))
