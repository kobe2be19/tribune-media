"""Render a Tribune social video from a JSON spec.

usage: python3 render_spec.py spec.json

spec = {
  "label": "THE NUMBER",                       # small caps label under the masthead
  "cover": {                                    # first frame = cover (never black)
     "image": "/path/photo.jpg",                # Commons or Pexels photo
     "lines": [["Five games.", "regular"], ["One point each.", "champ"]],
     "kicker": "THE WINNERS WENT TO THE BASKET",
     "credit": "MACKEY ARENA · PHOTO: MATTWLEFT / CC BY-SA 4.0, WIKIMEDIA COMMONS (CROPPED)"
  },
  "scenes": [
     {"type": "statement", "lines": [["text", "regular|italic|champ|gray"]], "dur": 3.0},
     {"type": "number", "value": "22.6", "unit": "feet", "caption": "AVERAGE DISTANCE", "dur": 3.0},
     {"type": "list", "title": "Last night", "rows": [["NEVADA 57", "56 WASHINGTON ST."]], "dur": 4.0},
     {"type": "bars", "title": "Threes made", "items": [["HAWKS", 19, "19/42"], ["KNICKS", 11, "11/39"]], "dur": 4.0}
  ],
  "music": {"file": "/path/Fourth Quarter.mp3", "start": 111},
  "out": "/path/out.mp4"
}
Total length = 0.8 s cover + scenes + 2.2 s end card.
"""
import sys, json, os, subprocess, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *
from PIL import Image, ImageEnhance
import numpy as np

SPEC = json.load(open(sys.argv[1]))
INTRO = 0.8
STYLE = {"regular": ("Caslon-Regular", IVORY), "italic": ("Caslon-Italic", IVORY),
         "champ": ("Caslon-Italic", CHAMP), "gray": ("Caslon-Regular", GRAY)}

def cover_image(path):
    src = Image.open(path).convert("RGB")
    s = max(W / src.width, H / src.height)
    im = src.resize((int(src.width * s) + 1, int(src.height * s) + 1), Image.LANCZOS)
    x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
    im = ImageEnhance.Color(im.crop((x0, y0, x0 + W, y0 + H))).enhance(0.85)
    yy = np.linspace(0, 1, H)[:, None, None]
    shade = np.clip(0.35 + 0.65 * (yy - 0.35) / 0.65, 0.35, 1.0)
    top = np.clip(0.55 - yy * 2.5, 0, 0.55)
    a = (np.asarray(im).astype(np.float32) * (1 - 0.82 * shade) * (1 - top)).clip(0, 255).astype(np.uint8)
    return Image.fromarray(a)

COVER = cover_image(SPEC["cover"]["image"])
SCENES = SPEC["scenes"]
starts = []; t0 = INTRO
for sc in SCENES:
    starts.append(t0); t0 += sc.get("dur", 3.0)
END0 = t0
TOTAL = END0 + 2.2

def lines_block(d, lines, cy, a, size=96, rise=0.0):
    n = len(lines); lh = size * 1.25
    for i, (txt, st) in enumerate(lines):
        fn, c = STYLE.get(st, STYLE["regular"])
        para(d, W / 2, cy + (i - (n - 1) / 2) * lh, txt, font(fn, size), c, a, maxw=900, rise=rise)

def draw(im, d, t, g):
    if t < INTRO:
        im.paste(COVER)
        a = 1.0 if t < 0.5 else 1 - (t - 0.5) / 0.3
        c = SPEC["cover"]
        text(d, (W / 2, 150), "THE SUBSTITUTION TRIBUNE", font("Inter-SemiBold", 30), IVORY, a, spacing=7)
        d.line([(W / 2 - 60, 196), (W / 2 + 60, 196)], fill=col(CHAMP, a), width=2)
        text(d, (W / 2, 236), SPEC.get("label", "THE TRIBUNE"), font("Inter-Medium", 24), IVORY, a, spacing=6)
        lines_block(d, c["lines"], 1330, a, size=112)
        if c.get("kicker"):
            text(d, (W / 2, 1540), c["kicker"], font("Inter-SemiBold", 28), IVORY, a, spacing=5)
        if c.get("credit"):
            text(d, (W / 2, 1830), c["credit"], font("Inter-Medium", 17), IVORY, 0.75 * a, spacing=2)
        if t > 0.5:
            im.paste(Image.blend(im, Image.new("RGB", (W, H), BG), (t - 0.5) / 0.3))
        return
    chrome(d, SPEC.get("label", "THE TRIBUNE"), t, TOTAL)
    for sc, s0 in zip(SCENES, starts):
        s1 = s0 + sc.get("dur", 3.0)
        a = env(t, s0, s1)
        if a <= 0:
            continue
        rise = (1 - ease((t - s0) / 0.6)) * 30
        ty = sc["type"]
        if ty == "statement":
            lines_block(d, sc["lines"], 860, a, size=sc.get("size", 90), rise=rise)
        elif ty == "number":
            text(d, (W / 2, 760 + rise), sc["value"], font("Caslon-Regular", 260), IVORY, a)
            if sc.get("unit"):
                text(d, (W / 2, 960), sc["unit"], font("Caslon-Italic", 84), CHAMP, a)
                text(g.d, (W / 2, 960), sc["unit"], font("Caslon-Italic", 84), CHAMP, 0.5 * a); g.used = True
            if sc.get("caption"):
                para(d, W / 2, 1110, sc["caption"], font("Inter-Medium", 28), SLATE, a, maxw=860)
        elif ty == "list":
            if sc.get("title"):
                para(d, W / 2, 470, sc["title"], font("Caslon-Italic", 70), IVORY, a, maxw=880)
            rows = sc["rows"]; top = 640
            for i, (l, r) in enumerate(rows):
                u = ease((t - s0 - 0.2 - i * 0.15) / 0.5) * a
                y = top + i * 96
                text(d, (W / 2 - 30, y), l, font("Inter-SemiBold", 36), IVORY, u, anchor="rm", spacing=2)
                text(d, (W / 2, y), "·", font("Inter-Medium", 36), SLATE, u)
                text(d, (W / 2 + 30, y), r, font("Inter-Medium", 36), GRAY, u, anchor="lm", spacing=2)
        elif ty == "bars":
            if sc.get("title"):
                para(d, W / 2, 500, sc["title"], font("Caslon-Italic", 70), IVORY, a, maxw=880)
            items = sc["items"]; mx = sc.get("max") or max(v for _, v, _ in items)
            p = ease((t - s0 - 0.3) / 1.2)
            for i, (lab, v, disp) in enumerate(items):
                y = 720 + i * 190
                c = CHAMP if i == 0 else SLATE
                text(d, (90, y - 50), lab, font("Inter-SemiBold", 26), IVORY, a, anchor="lm", spacing=4)
                w = max(2, 740 * (v / mx) * p)
                d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, a))
                g.d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, 0.35 * a)); g.used = True
                text(d, (90 + w + 30, y + 5), disp, font("Caslon-Regular", 54), IVORY, a, anchor="lm")
    endcard(d, t, END0, TOTAL)

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--preview":
        # contact sheet of key moments for checking before a full render
        ts = [0.2] + [s0 + 1.2 for s0 in starts] + [END0 + 1.2]
        ims = [frame(x, TOTAL, draw).resize((270, 480)) for x in ts]
        sheet = Image.new("RGB", (270 * len(ims), 480))
        for i, x in enumerate(ims):
            sheet.paste(x, (270 * i, 0))
        sheet.save(SPEC["out"][:-4] + "_preview.png"); print("preview", SPEC["out"][:-4] + "_preview.png"); sys.exit(0)
    out = SPEC["out"]
    silent = out[:-4] + ".silent.mp4"
    render(silent, TOTAL, draw)
    m = SPEC.get("music")
    if m:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-ss", str(m.get("start", 0)), "-i", m["file"],
               "-map", "0:v", "-map", "1:a", "-c:v", "copy",
               "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={TOTAL - 1.5:.2f}:d=1.5",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
               "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    os.remove(silent)
    print("wrote", out, round(TOTAL, 1), "s")
