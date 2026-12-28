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
     {"type": "graphs", "dur": 2.9,               # two compact bar graphs on one screen
        "context": {"title": "HOME vs AWAY",       # optional header: up to 3 [label, value]
                    "items": [["HALF", "23-26"], ["FINAL", "55-51"]]},
        "graphs": [
        {"title": "Bench minutes", "items": [["HOME", 48, "48"], ["AWAY", 20, "20"]]},
        {"title": "Bench points", "items": [["HOME", 18, "18"], ["AWAY", 6, "6"]]}],
        "decision": {"lines": [["Trust the bench", "regular"], ["after halftime.", "champ"]],
                     "feature": "ROTATION PLAN"}},  # optional footer: up to 2 lines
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
Hard cap: 6 s total. A longer spec has its scene durations scaled down to fit.
graphs: exactly two graphs, each with 2 or 3 items [label, value, display]. Use either context or
decision on a screen, not both; with either one, each graph has exactly 2 items. Keep titles under about 22 characters, labels under about 16,
display values under about 6, and decision lines under about 22.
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
MAX_TOTAL = 6.0
for sc in SCENES:
    if sc.get("type") == "graphs":
        gs = sc.get("graphs", [])
        if len(gs) != 2 or any(not 2 <= len(g.get("items", [])) <= 3 for g in gs):
            raise SystemExit("graphs scene needs exactly 2 graphs with 2 or 3 items each")
        if sc.get("context") and sc.get("decision"):
            raise SystemExit("graphs scene takes context or decision, not both")
        if (sc.get("context") or sc.get("decision")) and any(len(g["items"]) != 2 for g in gs):
            raise SystemExit("graphs with context or decision take exactly 2 items each")
        if len((sc.get("context") or {}).get("items", [])) > 3:
            raise SystemExit("graphs context takes at most 3 items")
        if len((sc.get("decision") or {}).get("lines", [])) > 2:
            raise SystemExit("graphs decision takes at most 2 lines")
scene_total = sum(sc.get("dur", 3.0) for sc in SCENES)
room = MAX_TOTAL - INTRO - END_DUR
if scene_total > room + 1e-6:
    k = room / scene_total
    print(f"capped at {MAX_TOTAL:g} s: scene durations scaled by {k:.3f}", file=sys.stderr)
    SCENES = [dict(sc, dur=sc.get("dur", 3.0) * k) for sc in SCENES]
starts = []; t0 = INTRO
for sc in SCENES:
    starts.append(t0); t0 += sc.get("dur", 3.0)
END0 = t0
TOTAL = min(END0 + END_DUR, MAX_TOTAL)

def lines_block(d, lines, cy, a, size=96, rise=0.0):
    n = len(lines); lh = size * 1.25
    for i, (txt, st) in enumerate(lines):
        fn, c = STYLE.get(st, STYLE["regular"])
        para(d, W / 2, cy + (i - (n - 1) / 2) * lh, txt, font(fn, size), c, a, maxw=900, rise=rise)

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
        elif ty == "graphs":
            ctx, dec = sc.get("context"), sc.get("decision")
            if ctx:
                text(d, (W / 2, 440), ctx.get("title", ""), font("Caslon-Italic", 62), IVORY, a)
                citems = ctx.get("items", [])
                for k, (lab, val) in enumerate(citems):
                    x = W * (k + 1) / (len(citems) + 1)
                    text(d, (x, 520), lab, font("Inter-Medium", 24), SLATE, a, spacing=3)
                    text(d, (x, 575), val, font("Caslon-Regular", 50), IVORY, a)
                d.line([(90, 640), (990, 640)], fill=col(DIM, a), width=2)
                first, gap, step2, step3, off = 710, 450, 125, 125, 130
            elif dec:
                first, gap, step2, step3, off = 450, 450, 125, 125, 130
            else:
                first, gap, step2, step3, off = 450, 580, 150, 118, 150
            for j, gr in enumerate(sc["graphs"]):
                top = first + j * gap
                g0 = s0 + j * 0.1
                ga = a * ease((t - g0) / 0.12)
                if gr.get("title"):
                    text(d, (90, top), gr["title"], font("Caslon-Italic", 56), IVORY, ga, anchor="lm")
                items = gr["items"]; mx = gr.get("max") or max(v for _, v, _ in items) or 1
                p = ease((t - g0) / 0.3)
                step = step2 if len(items) == 2 else step3
                for i, (lab, v, disp) in enumerate(items):
                    y = top + off + i * step
                    c = CHAMP if i == 0 else SLATE
                    text(d, (90, y - 42), lab, font("Inter-SemiBold", 28), IVORY, ga, anchor="lm", spacing=3)
                    w = max(2, 680 * (max(v, 0) / mx) * p)
                    d.rectangle([90, y - 16, 90 + w, y + 24], fill=col(c, ga))
                    g.d.rectangle([90, y - 16, 90 + w, y + 24], fill=col(c, 0.35 * ga)); g.used = True
                    text(d, (90 + w + 26, y + 4), disp, font("Caslon-Regular", 50), IVORY, ga, anchor="lm")
            sep = first + gap - 70
            d.line([(90, sep), (990, sep)], fill=col(DIM, a), width=2)
            if dec:
                da = a * ease((t - s0 - 0.2) / 0.15)
                d.line([(90, 1290), (990, 1290)], fill=col(CHAMP, da), width=2)
                lines_block(d, dec.get("lines", []), 1410, da, size=64)
                if dec.get("feature"):
                    text(d, (W / 2, 1550), dec["feature"], font("Inter-SemiBold", 26), SLATE, da, spacing=4)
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

if THEME == "white" and any(sc.get("type") == "graphs" for sc in SCENES):
    raise SystemExit("graphs scenes need the dark theme")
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
