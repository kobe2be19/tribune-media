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
     {"type": "bars", "title": "Threes made", "items": [["HAWKS", 19, "19/42"], ["KNICKS", 11, "11/39"]], "dur": 4.0},
     {"type": "point", "dur": 1.4,                # one analytical point with one bar graph
        "context": {"title": "HOME vs AWAY",       # optional, on the first point: up to 3 [label, value]
                    "items": [["HALF", "23-26"], ["FINAL", "55-51"]]},
        "lines": [["The bench", "regular"], ["got real minutes.", "champ"]],
        "graph": {"title": "BENCH MINUTES", "items": [["HOME", 48, "48"], ["AWAY", 20, "20"]]}},
     {"type": "feature", "dur": 1.6,              # closing: a simplified view of one app feature
        "feature": "Rotation plan",                # a key of FEATURES in features.py
        "lines": [["Plan the bench", "regular"], ["before tip-off.", "champ"]]},
     {"type": "endcard", "kind": "app", "hook": "The coaching app for the bench.", "dur": 1.5}
  ],
  "endcard": {"kind": "app", "hook": "The coaching app for the bench.", "dur": 1.5},
  # endcard kinds: "app" (Substitution + hook + SUBSTITUTION.APP), "tribune"
  # (masthead + headline + TRIBUNE.SUBSTITUTION.APP), or "none" (no trailing card;
  # daily social from Dec 17, 2026). Prefer a last scene of type "endcard", or set
  # top-level "endcard". Top-level false/null also means none. Duration defaults to
  # 1.5 s when a card is used (was 2.2); kind "none" adds 0 s.
  "music": {"file": "/path/Fourth Quarter.mp3", "start": 111},
  "out": "/path/out.mp4"
}
Total length = 0.2 s cover + scenes + end card (0 s when kind is "none").
Every video is exactly 6 s total. Scene durations are scaled up or down to fit.
point: up to 2 lines of about 20 characters and a graph of 2 or 3 items [label, value, display].
feature: the feature name, its simplified view, and up to 2 decision lines of about 22 characters.
The cover is 6 identical frames from frame 0, then a hard cut into the first scene, which is already
animating on its first frame. Use Buffer thumbnailOffset 0.

THEME: "dark" = the Tribune look (default again from Dec 5, 2026): black field, ivory Caslon serif,
champagne accents, slate/gray supporting text, tracked small-caps labels. Write labels, kickers, credits and
list/bar labels in CAPITALS as in the example above; headlines in sentence case.
Line styles: "regular" = ivory, "italic" = ivory italic, "champ" = champagne italic, "gray" = gray.
"theme": "white" = the Nike-app direction tried Dec 4-5, 2026 (white page, bold black Inter Tight, sentence
case everywhere, black pill end card). Kept for reference; not used for Tribune social posts.
"""
import sys, json, os, subprocess, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *
from features import FEATURES
from PIL import Image, ImageEnhance
import numpy as np

SPEC = json.load(open(sys.argv[1]))
from datetime import datetime, timedelta, timezone
# Dark (Tribune) theme is the default again from Dec 5, 2026. The white theme (Dec 4-5) is opt-in only.
THEME = SPEC.get("theme", "dark")
INTRO = 0.2  # 6 frames at 30 fps: long enough to survive re-encoding, short enough to cut straight in
FIN, FOUT = 0.1, 0.08  # quick fades for the 6 s format
LEAD = 0.05  # the first scene opens this far into its fade-in, so it is visible on the cut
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
# If the last scene is an endcard, it IS the trailing card (no second automatic one).
_raw_scenes = SPEC["scenes"]
_last = _raw_scenes[-1] if _raw_scenes else None
_inline_end = _last is not None and _last.get("type") == "endcard"
SCENES = _raw_scenes[:-1] if _inline_end else list(_raw_scenes)
if _inline_end:
    END_CFG = dict(_last)
elif "endcard" in SPEC:
    _ec = SPEC["endcard"]
    END_CFG = {"kind": "none"} if _ec is False or _ec is None else dict(_ec)
else:
    # Legacy default when neither an inline nor top-level endcard is set.
    END_CFG = {"kind": "app"}
END_CFG.setdefault("kind", "app")
END_DUR = 0.0 if END_CFG.get("kind") == "none" else float(END_CFG.get("dur", 1.5))
TOTAL_LEN = 6.0
for sc in SCENES:
    ty = sc.get("type")
    if ty in ("point", "feature") and not 1 <= len(sc.get("lines", [])) <= 2:
        raise SystemExit(f"{ty} scene needs 1 or 2 lines")
    if ty == "point":
        if not 2 <= len(sc.get("graph", {}).get("items", [])) <= 3:
            raise SystemExit("point scene needs a graph with 2 or 3 items")
        if len((sc.get("context") or {}).get("items", [])) > 3:
            raise SystemExit("point context takes at most 3 items")
    if ty == "feature" and sc.get("feature") not in FEATURES:
        raise SystemExit(f"unknown feature {sc.get('feature')!r}; use a key of FEATURES in features.py")
scene_total = sum(sc.get("dur", 3.0) for sc in SCENES)
room = TOTAL_LEN - INTRO - END_DUR
if SCENES and abs(scene_total - room) > 1e-6:
    k = room / scene_total
    print(f"fitted to {TOTAL_LEN:g} s: scene durations scaled by {k:.3f}", file=sys.stderr)
    SCENES = [dict(sc, dur=sc.get("dur", 3.0) * k) for sc in SCENES]
starts = []; t0 = INTRO
for sc in SCENES:
    starts.append(t0); t0 += sc.get("dur", 3.0)
END0 = t0
TOTAL = TOTAL_LEN if SCENES else END0 + END_DUR

def lines_block(d, lines, cy, a, size=96, rise=0.0):
    n = len(lines); lh = size * 1.25
    for i, (txt, st) in enumerate(lines):
        fn, c = STYLE.get(st, STYLE["regular"])
        para(d, W / 2, cy + (i - (n - 1) / 2) * lh, txt, font(fn, size), c, a, maxw=900, rise=rise)

CARD = (24, 24, 24)


def fit(d, s, name, size, maxw, spacing=0):
    while size > 14 and d.textlength(s, font=font(name, size)) + spacing * len(s) > maxw:
        size -= 1
    return font(name, size)


def fit_lines(d, lines, size):
    """Shrink a block so each line stays on one row."""
    while size > 40 and any(d.textlength(t, font=font(STYLE.get(st, STYLE["regular"])[0], size)) > 900 for t, st in lines):
        size -= 2
    return size


def feature_card(d, g, name, a, p):
    """A simplified app view for one catalog feature, in a card between y=420 and y=1290."""
    x0, x1, y0, y1 = 110, 970, 420, 1290
    d.rounded_rectangle([x0, y0, x1, y1], radius=36, fill=col(CARD, a), outline=col(DIM, a), width=2)
    L, R = x0 + 50, x1 - 50
    text(d, (L, y0 + 60), "SUBSTITUTION · ILLUSTRATED VIEW", font("Inter-Medium", 20), SLATE, a, anchor="lm", spacing=4)
    text(d, (L, y0 + 120), name, fit(d, name, "Caslon-Regular", 58, R - L), IVORY, a, anchor="lm")
    parts = FEATURES[name]
    heights = {"chips": 90, "buttons": 100, "big": 220, "line": 240, "court": 330, "play": 330,
               "code": 150, "note": 60}
    hs = [len(pt[1]) * 110 if pt[0] in ("rows", "toggles") else heights[pt[0]] for pt in parts]
    y = y0 + 190 + max(0, (y1 - 40 - (y0 + 190) - sum(hs)) / 2)
    for pt, h in zip(parts, hs):
        kind = pt[0]
        if kind in ("chips", "buttons"):
            labels, on = pt[1], pt[2]
            gap = 14; w = (R - L - gap * (len(labels) - 1)) / len(labels); bh = 64 if kind == "chips" else 80
            for i, lab in enumerate(labels):
                bx = L + i * (w + gap); sel = i == on
                d.rounded_rectangle([bx, y, bx + w, y + bh], radius=bh / 2,
                                    fill=col(CHAMP if sel else CARD, a), outline=col(CHAMP if sel else GRAY, a), width=2)
                text(d, (bx + w / 2, y + bh / 2), lab, fit(d, lab, "Inter-SemiBold", 24, w - 24, 1),
                     BG if sel else IVORY, a, spacing=1)
        elif kind == "rows":
            for i, (lab, frac, tag) in enumerate(pt[1]):
                ry = y + i * 110 + 40
                text(d, (L, ry), lab, font("Inter-SemiBold", 26), IVORY, a, anchor="lm", spacing=2)
                if tag:
                    text(d, (R, ry), tag, font("Inter-Medium", 24), CHAMP if i == 0 else SLATE, a, anchor="rm", spacing=2)
                if frac is None:
                    d.line([(L, ry + 40), (R, ry + 40)], fill=col(DIM, a), width=2)
                else:
                    d.rounded_rectangle([L, ry + 30, R, ry + 46], radius=8, fill=col(DIM, a))
                    d.rounded_rectangle([L, ry + 30, L + max(16, (R - L) * frac * p), ry + 46], radius=8,
                                        fill=col(CHAMP if i == 0 else SLATE, a))
        elif kind == "toggles":
            for i, (lab, on) in enumerate(pt[1]):
                ry = y + i * 110 + 50
                text(d, (L, ry), lab, font("Inter-SemiBold", 26), IVORY, a, anchor="lm", spacing=2)
                d.rounded_rectangle([R - 100, ry - 28, R, ry + 28], radius=28, fill=col(CHAMP if on else DIM, a))
                cx = R - 28 if on else R - 72
                d.ellipse([cx - 22, ry - 22, cx + 22, ry + 22], fill=col(IVORY, a))
        elif kind == "big":
            text(d, (W / 2, y + 90), pt[1], font("Caslon-Regular", 130), IVORY, a)
            if pt[2]:
                text(d, (W / 2, y + 190), pt[2], font("Inter-Medium", 24), SLATE, a, spacing=3)
        elif kind == "line":
            pts = [0, .2, .1, .4, .3, .6, .5, .8]
            xy = [(L + (R - L) * i / (len(pts) - 1), y + 200 - v * 200) for i, v in enumerate(pts)]
            n = max(2, int(len(xy) * p + .5))
            d.line(xy[:n], fill=col(CHAMP, a), width=6)
        elif kind in ("court", "play"):
            cx, top = W / 2, y + 10
            d.rectangle([cx - 260, top, cx + 260, top + 300], outline=col(SLATE, a), width=4)
            d.rectangle([cx - 90, top, cx + 90, top + 170], outline=col(SLATE, a), width=4)
            d.arc([cx - 220, top - 160, cx + 220, top + 260], 30, 150, fill=col(SLATE, a), width=4)
            if kind == "court":
                r = 10 + 14 * p
                d.ellipse([cx + 150 - r, top + 170 - r, cx + 150 + r, top + 170 + r], outline=col(CHAMP, a), width=5)
            else:
                for ox, oy in ((-170, 200), (170, 200), (0, 270)):
                    d.ellipse([cx + ox - 16, top + oy - 16, cx + ox + 16, top + oy + 16], outline=col(IVORY, a), width=4)
                d.line([(cx - 150, top + 190), (cx - 150 + 110 * p, top + 190 - 90 * p)], fill=col(CHAMP, a), width=5)
        elif kind == "code":
            for i in range(4):
                bx = W / 2 - 250 + i * 130
                d.rounded_rectangle([bx, y + 10, bx + 110, y + 130], radius=16, outline=col(CHAMP, a), width=3)
                d.ellipse([bx + 43, y + 58, bx + 67, y + 82], fill=col(IVORY, a))
        elif kind == "note":
            text(d, (W / 2, y + 30), pt[1], fit(d, pt[1], "Inter-Medium", 24, R - L, 3), SLATE, a, spacing=3)
        y += h


def draw(im, d, t, g):
    if t < INTRO:
        im.paste(COVER)
        a = 1.0
        c = SPEC["cover"]
        text(d, (W / 2, 150), "SUBSTITUTION", font("Inter-SemiBold", 30), IVORY, a, spacing=7)
        d.line([(W / 2 - 60, 196), (W / 2 + 60, 196)], fill=col(CHAMP, a), width=2)
        text(d, (W / 2, 236), SPEC.get("label", "SUBSTITUTION"), font("Inter-Medium", 24), IVORY, a, spacing=6)
        lines_block(d, c["lines"], 1330, a, size=112)
        if c.get("kicker"):
            text(d, (W / 2, 1540), c["kicker"], font("Inter-SemiBold", 28), IVORY, a, spacing=5)
        if c.get("credit"):
            text(d, (W / 2, 1830), c["credit"], font("Inter-Medium", 17), IVORY, 0.75 * a, spacing=2)
        return
    if t < END0:
        chrome(d, SPEC.get("label", "SUBSTITUTION"), t, TOTAL, fade=False)
    for i_sc, (sc, s0) in enumerate(zip(SCENES, starts)):
        s1 = s0 + sc.get("dur", 3.0)
        if t < s0:
            continue
        lead = LEAD if i_sc == 0 else 0.0
        a = env(t + lead, s0, s1 + lead, FIN, FOUT) if t + lead < s0 + FIN else env(t, s0, s1, FIN, FOUT)
        if a <= 0:
            continue
        s0 -= lead
        rise = (1 - ease((t - s0) / 0.2)) * 30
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
                u = ease((t - s0 - i * 0.04) / 0.15) * a
                y = top + i * 96
                text(d, (W / 2 - 30, y), l, font("Inter-SemiBold", 36), IVORY, u, anchor="rm", spacing=2)
                text(d, (W / 2, y), "·", font("Inter-Medium", 36), SLATE, u)
                text(d, (W / 2 + 30, y), r, font("Inter-Medium", 36), GRAY, u, anchor="lm", spacing=2)
        elif ty == "bars":
            if sc.get("title"):
                para(d, W / 2, 500, sc["title"], font("Caslon-Italic", 70), IVORY, a, maxw=880)
            items = sc["items"]; mx = sc.get("max") or max(v for _, v, _ in items)
            p = ease((t - s0) / 0.3)
            for i, (lab, v, disp) in enumerate(items):
                y = 720 + i * 190
                c = CHAMP if i == 0 else SLATE
                text(d, (90, y - 50), lab, font("Inter-SemiBold", 26), IVORY, a, anchor="lm", spacing=4)
                w = max(2, 740 * (v / mx) * p)
                d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, a))
                g.d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, 0.35 * a)); g.used = True
                text(d, (90 + w + 30, y + 5), disp, font("Caslon-Regular", 54), IVORY, a, anchor="lm")
        elif ty == "point":
            ctx = sc.get("context")
            if ctx:
                text(d, (W / 2, 450), ctx.get("title", ""), font("Caslon-Italic", 60), IVORY, a)
                citems = ctx.get("items", [])
                for k, (lab, val) in enumerate(citems):
                    x = W * (k + 1) / (len(citems) + 1)
                    text(d, (x, 530), lab, font("Inter-Medium", 24), SLATE, a, spacing=3)
                    text(d, (x, 585), val, font("Caslon-Regular", 50), IVORY, a)
                d.line([(90, 650), (990, 650)], fill=col(DIM, a), width=2)
                hy, gy = 790, 960
            else:
                hy, gy = 640, 860
            lines_block(d, sc["lines"], hy, a, size=fit_lines(d, sc["lines"], 76), rise=rise)
            gr = sc["graph"]
            if gr.get("title"):
                text(d, (90, gy), gr["title"], font("Inter-Medium", 26), SLATE, a, anchor="lm", spacing=4)
            items = gr["items"]; mx = gr.get("max") or max(v for _, v, _ in items) or 1
            p = ease((t - s0) / 0.3)
            step = 170 if len(items) == 2 else 140
            for i, (lab, v, disp) in enumerate(items):
                y = gy + 130 + i * step
                c = CHAMP if i == 0 else SLATE
                text(d, (90, y - 50), lab, font("Inter-SemiBold", 28), IVORY, a, anchor="lm", spacing=4)
                w = max(2, 700 * (max(v, 0) / mx) * p)
                d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, a))
                g.d.rectangle([90, y - 20, 90 + w, y + 30], fill=col(c, 0.35 * a)); g.used = True
                text(d, (90 + w + 28, y + 5), disp, font("Caslon-Regular", 54), IVORY, a, anchor="lm")
        elif ty == "feature":
            feature_card(d, g, sc["feature"], a, ease((t - s0) / 0.35))
            lines_block(d, sc["lines"], 1440, a, size=fit_lines(d, sc["lines"], 68), rise=rise)
        elif ty == "endcard":
            # Handled as the trailing card; kept here so an inline mid-spec endcard still draws.
            endcard(d, t, s0, s1, sc)
    if END_DUR > 0:
        endcard(d, t, END0, TOTAL, END_CFG)



# ---------------- white theme (Nike-app direction) ----------------
WHITE = (255, 255, 255); INK = (11, 11, 11)
LX = 90; MAXW = W - 2 * LX
LABELS = {"THE NUMBER": "The number", "WHITEBOARD": "Whiteboard", "WOMEN'S SPOTLIGHT": "Women's spotlight",
          "FROM THE TRIBUNE": "From the Tribune", "TONIGHT": "Tonight", "FINAL": "Final", "THE TRIBUNE": "The Tribune"}
def wlabel():
    l = SPEC.get("label", "The Tribune")
    return LABELS.get(l, l[:1] + l[1:].lower() if l.isupper() else l)

def ltext(d, x, y, s, f, c, a, anchor="ls"):
    if a > 0:
        d.text((x, y), s, font=f, fill=col(c, a), anchor=anchor)

def wblock(d, lines, cy, a, size=104, rise=0.0, color=INK):
    """Left-aligned stack; 'gray' lines are medium-weight kickers at 0.42 size."""
    rows = []
    for txt, st in lines:
        if st == "gray":
            f = font("InterTight-SemiBold", max(34, int(size * 0.42))); gap = 1.6
        else:
            f = font("InterTight-Bold", size); gap = 1.06
        for ln in wrap(d, txt, f, MAXW):
            rows.append((ln, f, f.size * gap))
    h = sum(r[2] for r in rows)
    y = cy - h / 2 + rise
    for ln, f, step in rows:
        y += step
        ltext(d, LX, y - step * 0.22, ln, f, color, a)

def wchrome(d, t, total, color=INK, a=None):
    a = ease(t / 0.6) if a is None else a
    ltext(d, LX, 170, "The Substitution Tribune", font("Caslon-Regular", 40), color, a)
    ltext(d, W - LX, 170, wlabel(), font("InterTight-SemiBold", 30), color, a, anchor="rs")
    d.line([(LX, 205), (W - LX, 205)], fill=col(color, a), width=2)

def wpill(d, cx, cy, s, f, a, fill=INK, fg=WHITE):
    tw = d.textlength(s, font=f); h = f.size * 2.2; w = tw + f.size * 2.4
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, fill=col(fill, a))
    text(d, (cx, cy), s, f, fg, a)

def draw_white(im, d, t, g):
    if t < INTRO:
        im.paste(COVER)
        a = 1.0
        c = SPEC["cover"]
        wchrome(d, 1, 1, WHITE, a)
        wblock(d, c["lines"], 1290, a, size=124, color=WHITE)
        if c.get("kicker"):
            ltext(d, LX, 1500, c["kicker"], font("InterTight-SemiBold", 36), WHITE, a)
        if c.get("credit"):
            ltext(d, LX, 1840, c["credit"], font("Inter-Medium", 19), WHITE, 0.8 * a)
        return
    wchrome(d, t, TOTAL)
    d.line([(LX, 1700), (LX + MAXW * clamp(t / TOTAL), 1700)], fill=col(INK, 1), width=4)
    for sc, s0 in zip(SCENES, starts):
        s1 = s0 + sc.get("dur", 3.0)
        a = env(t, s0, s1)
        if a <= 0:
            continue
        rise = (1 - ease((t - s0) / 0.6)) * 30
        ty = sc["type"]
        if ty == "statement":
            wblock(d, sc["lines"], 900, a, size=sc.get("size", 104), rise=rise)
        elif ty == "number":
            ltext(d, LX - 12, 1000 + rise, sc["value"], font("InterTight-Bold", sc.get("vsize", 400)), INK, a)
            if sc.get("unit"):
                ltext(d, LX, 1110, sc["unit"], font("InterTight-Bold", 72), INK, a)
            if sc.get("caption"):
                f = font("InterTight-Medium", 42); y = 1210
                for ln in wrap(d, sc["caption"], f, MAXW):
                    ltext(d, LX, y, ln, f, INK, a); y += 54
        elif ty == "list":
            if sc.get("title"):
                wblock(d, [[sc["title"], "regular"]], 470, a, size=84)
            rows = sc["rows"]; top = 620
            for i, (l, r) in enumerate(rows):
                u = ease((t - s0 - 0.2 - i * 0.15) / 0.5) * a
                y = top + i * 130
                d.line([(LX, y), (W - LX, y)], fill=col(INK, u), width=2)
                ltext(d, LX, y + 82, l, font("InterTight-Bold", 44), INK, u)
                ltext(d, W - LX, y + 82, r, font("InterTight-Medium", 40), INK, u, anchor="rs")
            d.line([(LX, top + len(rows) * 130), (W - LX, top + len(rows) * 130)], fill=col(INK, a), width=2)
        elif ty == "bars":
            if sc.get("title"):
                wblock(d, [[sc["title"], "regular"]], 520, a, size=84)
            items = sc["items"]; mx = sc.get("max") or max(v for _, v, _ in items)
            p = ease((t - s0 - 0.3) / 1.2)
            for i, (lab, v, disp) in enumerate(items):
                y = 760 + i * 230
                ltext(d, LX, y - 40, lab, font("InterTight-SemiBold", 38), INK, a)
                w = max(4, 640 * (v / mx) * p)
                if i == 0:
                    d.rectangle([LX, y, LX + w, y + 70], fill=col(INK, a))
                else:
                    d.rectangle([LX, y, LX + w, y + 70], outline=col(INK, a), width=4)
                ltext(d, LX + w + 30, y + 64, disp, font("InterTight-Bold", 80), INK, a)
    # end card
    a = env(t, END0, TOTAL + 1, fin=0.5, fout=0)
    if a > 0:
        text(d, (W / 2, 860), "The Substitution", font("Caslon-Regular", 96), INK, a)
        text(d, (W / 2, 970), "Tribune", font("Caslon-Italic", 96), INK, a)
        wpill(d, W / 2, 1130, "tribune.substitution.app", font("InterTight-SemiBold", 34), a)

if THEME == "white" and any(sc.get("type") in ("point", "feature") for sc in SCENES):
    raise SystemExit("point and feature scenes need the dark theme")
DRAW = draw_white if THEME == "white" else draw
if THEME == "white":
    CFG["bg"] = WHITE; CFG["post"] = False

if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[2] == "--preview":
        # contact sheet of key moments for checking before a full render
        ts = [0.0] + [s0 + 1.2 for s0 in starts]
        if END_DUR > 0:
            ts.append(END0 + min(1.2, END_DUR * 0.8))
        elif starts:
            ts.append(max(starts[-1] + 0.4, TOTAL - 0.3))
        ims = [frame(x, TOTAL, DRAW).resize((270, 480)) for x in ts]
        sheet = Image.new("RGB", (270 * len(ims), 480))
        for i, x in enumerate(ims):
            sheet.paste(x, (270 * i, 0))
        sheet.save(SPEC["out"][:-4] + "_preview.png"); print("preview", SPEC["out"][:-4] + "_preview.png"); sys.exit(0)
    out = SPEC["out"]
    silent = out[:-4] + ".silent.mp4"
    render(silent, TOTAL, DRAW)
    m = SPEC.get("music")
    if m:
        fade_out = min(1.5, max(0.4, TOTAL * 0.15))
        fade_start = max(0.0, TOTAL - fade_out)
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-ss", str(m.get("start", 0)), "-i", m["file"],
               "-map", "0:v", "-map", "1:a", "-c:v", "copy",
               "-af", f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_start:.2f}:d={fade_out:.2f}",
               "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", silent, "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
               "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    os.remove(silent)
    print("wrote", out, round(TOTAL, 1), "s")
