"""Unframed chart types for the `point` scene.

graph = {"kind": "line", "anim": "draw", "title": "HOME BY QUARTER",
         "items": [["Q1", 14, "14"], ["Q2", 9, "9"], ["Q3", 15, "15"]]}

Every item is [label, value, display]. A graph without `kind` is drawn as bars.
  bars      2-3 values to compare
  line      3-5 values in time order; optional "compare": {"label": "AWAY", "values": [...]}
            with "name" for the main series
  donut     2-3 parts of one whole; the center shows the first part's share
  split     exactly 2 values head to head
  timeline  2-4 events in order; value is elapsed time, label is when, display is what happened
  dots      1-2 whole counts from 0 to 24
  delta     exactly 2 values: the main value, then the value it is compared with
"""
import math
from engine import *

KINDS = {
    "bars": (2, 3, ("grow", "stagger")),
    "line": (3, 5, ("draw", "rise")),
    "donut": (2, 3, ("sweep", "spin")),
    "split": (2, 2, ("open", "slide")),
    "timeline": (2, 4, ("travel", "drop")),
    "dots": (1, 2, ("pop", "wave")),
    "delta": (2, 2, ("lift", "slide")),
}
ENTER = 0.2  # every entrance settles quickly so the final numbers hold
L, R = 90, 990
COLORS = (CHAMP, SLATE, GRAY)


def validate(gr):
    kind = gr.get("kind", "bars")
    if kind not in KINDS:
        raise SystemExit(f"unknown chart kind {kind!r}; use one of {', '.join(KINDS)}")
    lo, hi, anims = KINDS[kind]
    items = gr.get("items", [])
    if not lo <= len(items) <= hi:
        raise SystemExit(f"{kind} chart needs {lo} to {hi} items")
    if gr.get("anim", anims[0]) not in anims:
        raise SystemExit(f"{kind} chart anim must be one of {', '.join(anims)}")
    vals = [v for _, v, _ in items]
    if any(not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) for v in vals):
        raise SystemExit(f"{kind} chart values must be numbers")
    if kind in ("donut", "split") and (min(vals) < 0 or sum(vals) <= 0):
        raise SystemExit(f"{kind} chart needs non-negative values with a positive total")
    if kind == "dots" and any(v != int(v) or not 0 <= v <= 24 for v in vals):
        raise SystemExit("dots chart needs whole counts from 0 to 24")
    if kind == "timeline" and vals != sorted(vals):
        raise SystemExit("timeline events must be in time order")
    cmp_ = gr.get("compare")
    if cmp_ and (kind != "line" or len(cmp_.get("values", [])) != len(items)):
        raise SystemExit("compare is only for a line chart and needs one value per item")


def _fit(d, s, name, size, maxw, spacing=0):
    while size > 18 and d.textlength(s, font=font(name, size)) + spacing * len(s) > maxw:
        size -= 1
    return font(name, size)


def _label(d, xy, s, a, c=IVORY, anchor="lm", maxw=420, size=30):
    text(d, xy, s, _fit(d, s, "Inter-SemiBold", size, maxw, 3), c, a, anchor=anchor, spacing=3)


def _value(d, xy, s, a, c=IVORY, anchor="lm", maxw=300, size=58):
    text(d, xy, s, _fit(d, s, "Caslon-Regular", size, maxw), c, a, anchor=anchor)


def _dot(d, x, y, r, c, a):
    if r > 0:
        d.ellipse([x - r, y - r, x + r, y + r], fill=col(c, a))


def _bar(d, g, x0, y0, x1, y1, c, a):
    if x1 - x0 < 1:
        return
    d.rectangle([x0, y0, x1, y1], fill=col(c, a))
    g.d.rectangle([x0, y0, x1, y1], fill=col(c, 0.35 * a)); g.used = True


def _num(v):
    return str(int(v)) if float(v).is_integer() else f"{v:.1f}"


def draw_chart(d, g, gr, gy, a, u):
    """Draw a chart below its title at gy. u runs 0..1 over the entrance."""
    kind = gr.get("kind", "bars")
    anim = gr.get("anim", KINDS[kind][2][0])
    items = gr["items"]
    vals = [v for _, v, _ in items]
    p = ease(u)
    n = len(items)

    def step(i, count=n, spread=0.4):
        lag = spread * i / max(1, count - 1)
        return ease((u - lag) / (1 - spread))

    if kind == "bars":
        mx = gr.get("max") or max(vals) or 1
        for i, (lab, v, disp) in enumerate(items):
            q = step(i) if anim == "stagger" else p
            y = gy + 140 + i * 170
            text(d, (L, y - 52), lab, font("Inter-SemiBold", 30), IVORY, a, anchor="lm", spacing=4)
            w = max(2, 700 * (max(v, 0) / mx) * q)
            _bar(d, g, L, y - 20, L + w, y + 30, COLORS[i], a)
            text(d, (L + w + 28, y + 5), disp, font("Caslon-Regular", 58), IVORY, a, anchor="lm")

    elif kind == "line":
        cmp_ = gr.get("compare")
        other = cmp_["values"] if cmp_ else []
        allv = vals + other
        lo, hi = min(allv), max(allv)
        span = (hi - lo) or 1
        top, bot = gy + 190, gy + 470
        xs = [L + 60 + (R - L - 120) * i / (n - 1) for i in range(n)]
        ys = lambda vs: [bot - (bot - top) * (v - lo) / span for v in vs]
        main = list(zip(xs, ys(vals)))
        second = list(zip(xs, ys(other))) if other else []
        if cmp_:
            _label(d, (L, gy + 70), gr.get("name", ""), a, CHAMP, maxw=400, size=28)
            _label(d, (R, gy + 70), cmp_.get("label", ""), a, SLATE, anchor="rm", maxw=400, size=28)

        def stroke(pts, c, width):
            if anim == "rise":
                pts = [(x, bot + 40 + (y - bot - 40) * p) for x, y in pts]
                d.line(pts, fill=col(c, a), width=width, joint="curve")
                return pts, n
            reach = p * (n - 1)
            k = min(n - 1, int(reach))
            shown = pts[:k + 1]
            if k < n - 1:
                f = reach - k
                (x0, y0), (x1, y1) = pts[k], pts[k + 1]
                shown = shown + [(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f)]
            if len(shown) > 1:
                d.line(shown, fill=col(c, a), width=width, joint="curve")
            return pts, k + 1

        if second:
            sp, cnt = stroke(second, SLATE, 5)
            for x, y in sp[:cnt]:
                _dot(d, x, y, 8, SLATE, a)
        mp, cnt = stroke(main, CHAMP, 7)
        for i, (lab, v, disp) in enumerate(items):
            x, y = mp[i]
            _label(d, (x, gy + 580), lab, a, SLATE, anchor="mm", maxw=(R - L) / n - 20, size=28)
            if i < cnt:
                _dot(d, x, y, 12, CHAMP, a)
                below = second and other[i] > v
                _value(d, (x, y + (52 if below else -50)), disp, a, anchor="mm", maxw=(R - L) / n - 20, size=50)

    elif kind == "donut":
        total = sum(vals)
        cx, cy, r = 300, gy + 330, 200
        box = [cx - r, cy - r, cx + r, cy + r]
        start = -90 + (0 if anim == "sweep" else -120 * (1 - p))
        reveal = 360 * p if anim == "sweep" else 360
        alpha = a if anim == "sweep" else a * p
        acc = 0.0
        for i, v in enumerate(vals):
            sweep = 360 * v / total
            end = min(acc + sweep, reveal)
            if end - acc > 2:
                d.arc(box, start + acc + 1, start + end - 1, fill=col(COLORS[i], alpha), width=54)
            acc += sweep
        share = f"{round(100 * vals[0] / total)}%"
        _value(d, (cx, cy), share, a, anchor="mm", maxw=240, size=80)
        y0 = cy - (n - 1) * 75
        for i, (lab, v, disp) in enumerate(items):
            y = y0 + i * 150
            _label(d, (570, y - 30), lab, a, COLORS[i], maxw=R - 570)
            _value(d, (570, y + 28), disp, a, maxw=R - 570)

    elif kind == "split":
        total = sum(vals)
        mid = L + (R - L) * vals[0] / total
        y = gy + 330
        if anim == "open":
            _bar(d, g, mid - (mid - L) * p, y - 30, mid - 4, y + 30, CHAMP, a)
            _bar(d, g, mid + 4, y - 30, mid + (R - mid) * p, y + 30, SLATE, a)
        else:
            _bar(d, g, L, y - 30, L + (mid - 4 - L) * p, y + 30, CHAMP, a)
            _bar(d, g, R - (R - mid - 4) * p, y - 30, R, y + 30, SLATE, a)
        (l1, _, d1), (l2, _, d2) = items
        _value(d, (L, y - 140), d1, a, CHAMP, maxw=420, size=130)
        _value(d, (R, y - 140), d2, a, SLATE, anchor="rm", maxw=420, size=130)
        _label(d, (L, y + 90), l1, a, maxw=420, size=32)
        _label(d, (R, y + 90), l2, a, anchor="rm", maxw=420, size=32)

    elif kind == "timeline":
        x = 330
        top = gy + 130
        gap = 150 if n < 4 else 125
        ys = [top + i * gap for i in range(n)]
        reach = top + (ys[-1] - top) * (p if anim == "travel" else 1)
        d.line([(x, top), (x, reach)], fill=col(SLATE, a if anim == "travel" else a * p), width=5)
        for i, (lab, v, disp) in enumerate(items):
            q = step(i)
            off = -40 * (1 - q) if anim == "drop" else 0
            al = a * q
            y = ys[i] + off
            _dot(d, x, y, 16, CHAMP if i == n - 1 else SLATE, al)
            _label(d, (x - 50, y), lab, al, SLATE, anchor="rm", maxw=x - 50 - L)
            _value(d, (x + 50, y), disp, al, maxw=R - x - 50, size=56)

    elif kind == "dots":
        per = 12
        for i, (lab, v, disp) in enumerate(items):
            y = gy + 130 + i * 250 if n == 2 else gy + 250
            _label(d, (L, y), lab, a, maxw=600)
            _value(d, (R, y), disp, a, COLORS[i], anchor="rm", maxw=200, size=64)
            cnt = int(v)
            for k in range(cnt):
                q = step(k, cnt, 0.6) if anim == "wave" else p
                cx = L + 28 + (k % per) * 74
                cy = y + 90 + (k // per) * 70
                _dot(d, cx, cy, 24 * q, COLORS[i], a)

    elif kind == "delta":
        (l1, v1, d1), (l2, v2, d2) = items
        diff = v1 - v2
        sign = "+" if diff > 0 else ("-" if diff < 0 else "")
        dx = -80 * (1 - p) if anim == "slide" else 0
        dy = 60 * (1 - p) if anim == "lift" else 0
        al = a * p
        _value(d, (W / 2 + dx, gy + 230 + dy), d1, al, anchor="mm", maxw=R - L, size=220)
        _label(d, (W / 2, gy + 390), l1, a, anchor="mm", maxw=R - L, size=32)
        change = f"{sign}{_num(abs(diff))}"
        rest = f"vs {d2} {l2}"
        f1, f2 = font("Caslon-Italic", 64), _fit(d, rest, "Inter-Medium", 34, 560)
        w1, w2 = d.textlength(change, font=f1), d.textlength(rest, font=f2)
        x0 = W / 2 - (w1 + 30 + w2) / 2
        y = gy + 500
        text(d, (x0, y), change, f1, CHAMP, al, anchor="lm")
        text(d, (x0 + w1 + 30, y + 6), rest, f2, SLATE, a, anchor="lm")
