"""Tribune article cover (Substack cover image / social preview), in the same dark look as the social videos.

Usage:  python3 engine/cover.py spec.json out.png
Size: 1456x970 (3:2, Substack's thumbnail crop). Substack's front-page hero crops to about 1.8:1, cutting
~90 px off the top and bottom, so all text sits between y=150 and y=880.

Spec:
{
  "series": "ANALYTICS" | "THE WHITEBOARD" | "BENCH NOTES",
  "kind": "score" | "number" | "statement" | "court" | "card",
  ... kind fields below ...
}
score:     "teams": "UNC WILMINGTON · VALPARAISO",
           "rows": [["HALF", "50–26", "regular"], ["END OF REGULATION", "75–75", "champ"]],
           "foot": "WIN PROBABILITY 99.6% → 47.4%"            (optional)
number:    "value": "4-for-30", "unit": "from three", "caption": "UCONN AT ILLINOIS"
statement: "lines": [["Write the first sub", "regular"], ["before the lead feels safe.", "champ"]]
court:     "title": "Floppy", "players": {"1": [0.5, 0.78], ...} (x, y in 0..1 of the half court, basket at top),
           "ball": "1", "arrows": [{"from": [x, y], "to": [x, y], "bend": 0.15, "style": "champ|ivory", "dash": false}]
card:      "title": "The first substitution", "rows": 5, "check": 2, "clock": "16:00"
photo:     THE DEFAULT for articles (John, Dec 10, 2026: the main image is a player, coach, crowd, or an image of
           the team or venue). "image": path to the photo, "focus": [x, y] (0..1, the point to keep in frame),
           "lines": [["One short claim.", "champ"]] (optional, at most 2 short lines),
           "credit": "PHOTO: <AUTHOR> / <LICENSE>, WIKIMEDIA COMMONS (CROPPED)" (required),
           "align": "center" | "left" | "right" (optional; move the text off a face).
           Photo rules are the social rules in tribune-ops/social-daily-rules.md (Commons CC0 / CC BY / CC BY-SA /
           public domain or a cleared shooter, adults only, people first, no logos as the subject, players only
           from the teams in the piece).
Colors, fonts and labels match engine.py and render_spec.py (dark theme). Never logos, team marks or photos.
"""
import sys, json, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import BG, IVORY, CHAMP, SLATE, GRAY, font, text, wrap
from PIL import Image, ImageDraw

S = 2                      # draw at 2x, downsample once for clean edges
W, H = 1456 * S, 970 * S
STY = {"regular": ("Caslon-Regular", IVORY), "italic": ("Caslon-Italic", IVORY),
       "champ": ("Caslon-Italic", CHAMP), "gray": ("Caslon-Regular", GRAY)}

def F(name, size):
    return font(name, int(size * S))

CX = [W / 2]

def frame(d, series, footer=True):
    W2 = CX[0]
    text(d, (W2, 170 * S), "THE SUBSTITUTION TRIBUNE", F("Inter-SemiBold", 22), IVORY, spacing=6 * S)
    d.line([(W2 - 46 * S, 204 * S), (W2 + 46 * S, 204 * S)], fill=CHAMP + (255,), width=2 * S)
    text(d, (W2, 234 * S), series.upper(), F("Inter-Medium", 18), SLATE, spacing=5 * S)
    if footer:
        text(d, (W / 2, H - 84 * S), "TRIBUNE.SUBSTITUTION.APP", F("Inter-Medium", 15), GRAY, spacing=4 * S)

def hline_arrow(d, x0, x1, y, c, w):
    d.line([(x0, y), (x1 - 12 * S, y)], fill=c + (255,), width=w * S)
    d.polygon([(x1, y), (x1 - 16 * S, y - 9 * S), (x1 - 16 * S, y + 9 * S)], fill=c + (255,))

def label_with_arrows(d, cx, y, s, f, c, sp):
    """Tracked label; '→' is drawn (the label fonts have no arrow glyph)."""
    parts = s.split("→"); aw = 44 * S
    def tw(t): return sum(d.textlength(ch, font=f) for ch in t) + sp * max(len(t) - 1, 0)
    total = sum(tw(p.strip()) for p in parts) + (aw + 2 * sp * 4) * (len(parts) - 1)
    x = cx - total / 2
    for i, p in enumerate(parts):
        p = p.strip(); text(d, (x, y), p, f, c, anchor="lm", spacing=sp); x += tw(p)
        if i < len(parts) - 1:
            x += sp * 4; hline_arrow(d, x, x + aw, y, c, 2); x += aw + sp * 4

def score(d, sp):
    rows = sp["rows"]; n = len(rows)
    text(d, (W / 2, 262 * S), sp["teams"].upper(), F("Inter-SemiBold", 20), IVORY, spacing=4 * S)
    size = 150 if n <= 2 else 110
    while True:
        ws = [d.textlength(v, font=F(STY.get(st, STY["regular"])[0], size)) for _, v, st in rows]
        gap = 150 * S; total = sum(ws) + gap * (n - 1)
        if total <= W * 0.84 or size <= 70: break
        size -= 8
    x = W / 2 - total / 2
    for i, (lab, val, st) in enumerate(rows):
        fn, c = STY.get(st, STY["regular"]); cx = x + ws[i] / 2
        text(d, (cx, 500 * S), val, F(fn, size), c)
        text(d, (cx, 640 * S), lab.upper(), F("Inter-Medium", 17), SLATE, spacing=4 * S)
        if i < n - 1:
            ax = x + ws[i] + gap / 2
            hline_arrow(d, ax - 36 * S, ax + 36 * S, 500 * S, CHAMP, 3)
        x += ws[i] + gap
    if sp.get("foot"):
        d.line([(W / 2 - 160 * S, 712 * S), (W / 2 + 160 * S, 712 * S)], fill=(60, 60, 60, 255), width=1 * S)
        label_with_arrows(d, W / 2, 752 * S, sp["foot"].upper(), F("Inter-Medium", 18), GRAY, 4 * S)

def number(d, sp):
    text(d, (W / 2, 470 * S), sp["value"], F("Caslon-Regular", 190), IVORY)
    if sp.get("unit"):
        text(d, (W / 2, 620 * S), sp["unit"], F("Caslon-Italic", 64), CHAMP)
    if sp.get("caption"):
        text(d, (W / 2, 720 * S), sp["caption"].upper(), F("Inter-Medium", 18), SLATE, spacing=4 * S)

def statement(d, sp):
    lines = sp["lines"]; size = 84; lh = size * 1.22 * S; cy = 485 * S
    for i, (t, st) in enumerate(lines):
        fn, c = STY.get(st, STY["regular"])
        text(d, (W / 2, cy + (i - (len(lines) - 1) / 2) * lh), t, F(fn, size), c)

def arrow(d, p0, p1, bend, color, dash=False, w=4):
    (x0, y0), (x1, y1) = p0, p1
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), (x1 - x0)
    cx, cy = mx + nx * bend, my + ny * bend
    pts = [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1,
            (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1) for t in [i / 60 for i in range(61)]]
    for i in range(len(pts) - 2):
        if dash and (i // 4) % 2:
            continue
        d.line([pts[i], pts[i + 1]], fill=color + (255,), width=w * S)
    (ax, ay), (bx, by) = pts[-3], pts[-1]
    ang = math.atan2(by - ay, bx - ax); L = 22 * S
    d.polygon([(bx, by), (bx - L * math.cos(ang - 0.42), by - L * math.sin(ang - 0.42)),
               (bx - L * math.cos(ang + 0.42), by - L * math.sin(ang + 0.42))], fill=color + (255,))

def court(d, sp):
    # half court, basket at the top; box in the middle of the frame
    cw, ch = 620 * S, 560 * S; left = W / 2 - cw / 2; top = 205 * S
    line = (200, 198, 194, 255); lw = 2 * S
    P = lambda x, y: (left + x * cw, top + y * ch)
    d.rectangle([P(0, 0), P(1, 1)], outline=line, width=lw)
    d.rectangle([P(0.34, 0), P(0.66, 0.42)], outline=line, width=lw)                 # lane
    r = 0.16 * cw; fx, fy = P(0.5, 0.42)
    d.arc([fx - r, fy - r, fx + r, fy + r], 0, 180, fill=line, width=lw)             # free-throw circle
    R = 0.47 * cw; bx, by = P(0.5, 0.09)
    d.arc([bx - R, by - R, bx + R, by + R], 15, 165, fill=line, width=lw)            # three-point arc
    d.line([P(0.03, 0), (bx - R * math.cos(math.radians(15)) + 0, by + R * math.sin(math.radians(15)))], fill=line, width=lw)
    d.line([P(0.97, 0), (bx + R * math.cos(math.radians(15)), by + R * math.sin(math.radians(15)))], fill=line, width=lw)
    d.ellipse([bx - 12 * S, by - 12 * S, bx + 12 * S, by + 12 * S], outline=line, width=lw)  # rim
    for a in sp.get("arrows", []):
        c = CHAMP if a.get("style", "champ") == "champ" else IVORY
        arrow(d, P(*a["from"]), P(*a["to"]), a.get("bend", 0), c, a.get("dash", False))
    for k, (x, y) in sp["players"].items():
        px, py = P(x, y); rr = 30 * S
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=BG + (255,), outline=IVORY + (255,), width=3 * S)
        text(d, (px, py + 2 * S), k, F("Caslon-Regular", 34), IVORY)
        if sp.get("ball") == k:
            d.ellipse([px + 22 * S, py - 40 * S, px + 40 * S, py - 22 * S], fill=CHAMP + (255,))
    if sp.get("title"):
        text(d, (left - 130 * S, 490 * S), sp["title"], F("Caslon-Italic", 64), CHAMP)

def card(d, sp):
    cw, chh = 500 * S, 480 * S; left = W / 2 - cw / 2; top = 215 * S
    d.rounded_rectangle([left, top, left + cw, top + chh], radius=10 * S, outline=(90, 90, 90, 255), width=2 * S)
    d.rectangle([W / 2 - 50 * S, top - 14 * S, W / 2 + 50 * S, top + 14 * S], fill=(70, 70, 70, 255))  # clip
    n = sp.get("rows", 5); y0 = top + 120 * S; step = 70 * S
    text(d, (left + 40 * S, top + 64 * S), "FIRST SUB", F("Inter-SemiBold", 17), SLATE, anchor="lm", spacing=4 * S)
    text(d, (left + cw - 40 * S, top + 64 * S), sp.get("clock", "16:00"), F("Caslon-Regular", 40), IVORY, anchor="rm")
    for i in range(n):
        y = y0 + i * step
        d.line([(left + 90 * S, y), (left + cw - 110 * S, y)], fill=IVORY + (255,), width=3 * S)
        text(d, (left + 50 * S, y - 4 * S), str(i + 1), F("Caslon-Regular", 30), GRAY)
        if i + 1 == sp.get("check"):
            cx = left + cw - 46 * S
            d.line([(cx - 40 * S, y - 22 * S), (cx - 28 * S, y - 8 * S)], fill=CHAMP + (255,), width=5 * S)
            d.line([(cx - 28 * S, y - 8 * S), (cx - 4 * S, y - 40 * S)], fill=CHAMP + (255,), width=5 * S)
    if sp.get("title"):
        text(d, (W / 2, top + chh + 58 * S), sp["title"], F("Caslon-Italic", 44), CHAMP)

def photo_bg(path, focus):
    import numpy as np
    from PIL import ImageEnhance
    src = Image.open(path).convert("RGB")
    sc = max(W / src.width, H / src.height)
    im = src.resize((int(src.width * sc) + 1, int(src.height * sc) + 1), Image.LANCZOS)
    fx, fy = focus
    x0 = int(min(max(fx * im.width - W / 2, 0), im.width - W)); y0 = int(min(max(fy * im.height - H / 2, 0), im.height - H))
    im = ImageEnhance.Color(im.crop((x0, y0, x0 + W, y0 + H))).enhance(0.85)
    yy = np.linspace(0, 1, H)[:, None, None]
    top = np.clip(0.62 - yy * 1.9, 0, 0.62)          # darker band behind the masthead
    bot = np.clip((yy - 0.55) * 1.5, 0, 0.6)         # darker floor behind the claim and credit
    a = np.asarray(im).astype(np.float32) * (1 - 0.30) * (1 - top) * (1 - bot)
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")

def photo(d, sp):
    lines = sp.get("lines", []); size = 64; lh = size * 1.2 * S
    base = H - 190 * S - lh * (len(lines) - 1)
    for i, (t, st) in enumerate(lines):
        fn, c = STY.get(st, STY["regular"])
        text(d, (CX[0], base + i * lh), t, F(fn, size), c)
    text(d, (CX[0], H - 112 * S), sp["credit"].upper(), F("Inter-Medium", 13), IVORY, 0.8, spacing=2 * S)

KINDS = {"photo": photo, "score": score, "number": number, "statement": statement, "court": court, "card": card}

def render(sp, out):
    CX[0] = {"left": W * 0.30, "right": W * 0.70}.get(sp.get("align", "center"), W / 2)
    if sp["kind"] == "photo":
        im = photo_bg(sp["image"], sp.get("focus", [0.5, 0.5]))
    else:
        im = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(im)
    frame(d, sp["series"], footer=sp["kind"] != "photo"); KINDS[sp["kind"]](d, sp)
    im.convert("RGB").resize((W // S, H // S), Image.LANCZOS).save(out, quality=92)

if __name__ == "__main__":
    render(json.load(open(sys.argv[1])), sys.argv[2])
