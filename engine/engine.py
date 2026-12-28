"""Small frame engine for Tribune vertical videos (1080x1920, 30 fps)."""
import math, subprocess, os
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG = (11, 11, 11)
IVORY = (244, 242, 238)
CHAMP = (201, 178, 124)
SLATE = (132, 150, 170)
GRAY = (141, 141, 141)
DIM = (60, 60, 60)
# Frame settings a renderer may change (white theme: white bg, no vignette/grain).
CFG = {"bg": BG, "post": True}

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"
_cache = {}
def font(name, size):
    k = (name, size)
    if k not in _cache:
        _cache[k] = ImageFont.truetype(FD + name + ".ttf", size)
    return _cache[k]

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def env(t, start, end, fin=0.45, fout=0.35):
    """Opacity envelope: fades in from start, out before end."""
    if t < start or t > end:
        return 0.0
    return min(ease((t - start) / fin) if fin else 1, ease((end - t) / fout) if fout else 1)

def col(c, a):
    return (c[0], c[1], c[2], int(255 * clamp(a)))

def text(d, xy, s, f, c, a=1.0, anchor="mm", spacing=0):
    if a <= 0:
        return
    if spacing:
        # letter-spaced small caps line
        total = sum(d.textlength(ch, font=f) for ch in s) + spacing * (len(s) - 1)
        x, y = xy
        if anchor[0] == "m":
            x -= total / 2
        elif anchor[0] == "r":
            x -= total
        for ch in s:
            d.text((x, y), ch, font=f, fill=col(c, a), anchor="l" + anchor[1])
            x += d.textlength(ch, font=f) + spacing
        return
    d.text(xy, s, font=f, fill=col(c, a), anchor=anchor)

def wrap(d, s, f, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines

def para(d, cx, cy, s, f, c, a=1.0, maxw=880, lh=1.22, rise=0.0):
    lines = wrap(d, s, f, maxw)
    step = f.size * lh
    y0 = cy - step * (len(lines) - 1) / 2 + rise
    for i, ln in enumerate(lines):
        text(d, (cx, y0 + i * step), ln, f, c, a)

def chrome(d, label, t, total, fade=True):
    a = ease(t / 0.6) if fade else 1.0
    text(d, (W / 2, 150), "SUBSTITUTION", font("Inter-SemiBold", 30), IVORY, a, spacing=7)
    d.line([(W / 2 - 60, 196), (W / 2 + 60, 196)], fill=col(SLATE, a), width=2)
    text(d, (W / 2, 236), label, font("Inter-Medium", 24), SLATE, a, spacing=6)
    # progress hairline
    d.line([(90, 1610), (90 + 900 * clamp(t / total), 1610)], fill=col(DIM, 1), width=2)

def endcard(d, t, start, total, cfg=None):
    """Dark-theme end card (last ~1.5 s).

    cfg kinds:
      none    — no trailing card (daily social from Dec 17, 2026; no app hook)
      app     — ivory "Substitution", champagne italic hook, small-caps SUBSTITUTION.APP
      tribune — masthead, ivory headline, small-caps TRIBUNE.SUBSTITUTION.APP
    Legacy (no cfg / unknown kind): "The Substitution Tribune" wordmark (kept for v1/v2/v4).
    """
    cfg = cfg or {}
    kind = cfg.get("kind", "legacy")
    if kind == "none":
        return
    a = env(t, start, total + 1, fin=0.5, fout=0)
    if a <= 0:
        return
    if kind == "app":
        text(d, (W / 2, 820), "Substitution", font("Caslon-Regular", 96), IVORY, a)
        d.line([(W / 2 - 70, 900), (W / 2 + 70, 900)], fill=col(CHAMP, a), width=2)
        hook = cfg.get("hook") or cfg.get("line") or "The coaching app for the bench."
        para(d, W / 2, 1040, hook, font("Caslon-Italic", 52), CHAMP, a, maxw=900)
        text(d, (W / 2, 1220), "SUBSTITUTION.APP", font("Inter-Medium", 26), SLATE, a, spacing=5)
    elif kind == "tribune":
        text(d, (W / 2, 760), "THE SUBSTITUTION TRIBUNE", font("Inter-SemiBold", 30), IVORY, a, spacing=7)
        d.line([(W / 2 - 60, 806), (W / 2 + 60, 806)], fill=col(CHAMP, a), width=2)
        headline = cfg.get("headline") or cfg.get("line") or "New in The Substitution Tribune."
        para(d, W / 2, 980, headline, font("Caslon-Regular", 64), IVORY, a, maxw=900)
        text(d, (W / 2, 1220), "TRIBUNE.SUBSTITUTION.APP", font("Inter-Medium", 26), SLATE, a, spacing=5)
    else:
        text(d, (W / 2, 880), "The Substitution", font("Caslon-Regular", 92), IVORY, a)
        text(d, (W / 2, 990), "Tribune", font("Caslon-Italic", 92), IVORY, a)
        d.line([(W / 2 - 70, 1080), (W / 2 + 70, 1080)], fill=col(CHAMP, a), width=2)
        text(d, (W / 2, 1140), "TRIBUNE.SUBSTITUTION.APP", font("Inter-Medium", 26), SLATE, a, spacing=5)

def render(path, total, draw_fn):
    tmp = path[:-4] + ".part.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    n = int(total * FPS)
    for i in range(n):
        im = frame(i / FPS, total, draw_fn)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, path)
    else:
        raise SystemExit("ffmpeg failed")

import numpy as np
from PIL import ImageFilter
_yy, _xx = np.mgrid[0:H, 0:W]
_r = np.sqrt(((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H * 0.45) / (H * 0.62)) ** 2)
VIG = (1 - 0.42 * np.clip(_r - 0.35, 0, 1) ** 1.4)[..., None].astype(np.float32)
_rng = np.random.default_rng(7)
GRAIN = [(_rng.normal(0, 3.2, (H, W, 1))).astype(np.float32) for _ in range(6)]

class Glow:
    """Accent layer: things drawn here also bloom softly."""
    def __init__(self):
        self.im = Image.new("RGB", (W, H), (0, 0, 0))
        self.d = ImageDraw.Draw(self.im, "RGBA")
        self.used = False

def frame(t, total, draw_fn):
    im = Image.new("RGB", (W, H), CFG["bg"])
    d = ImageDraw.Draw(im, "RGBA")
    g = Glow()
    draw_fn(im, d, t, g) if draw_fn.__code__.co_argcount == 4 else draw_fn(im, d, t)
    if not CFG["post"]:
        return im
    a = np.asarray(im).astype(np.float32)
    if g.used:
        small = g.im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(7)).resize((W, H))
        a = a + 0.85 * np.asarray(small).astype(np.float32)
    a = a * VIG + GRAIN[0]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

class Cam:
    """Perspective camera over a court. World: x right, y away from viewer, z up (feet)."""
    def __init__(self, target, dist, pitch_deg, yaw_deg, focal, center):
        self.t = target; self.D = dist; self.F = focal; self.c = center
        p = math.radians(pitch_deg); y = math.radians(yaw_deg)
        self.cy, self.sy = math.cos(y), math.sin(y)
        self.f = (0, math.cos(p), -math.sin(p)); self.u = (0, math.sin(p), math.cos(p))
    def __call__(self, x, y, z=0.0):
        x -= self.t[0]; y -= self.t[1]; z -= self.t[2]
        x, y = x * self.cy - y * self.sy, x * self.sy + y * self.cy
        vx, vy, vz = x, y + self.f[1] * self.D, z + self.f[2] * self.D
        zc = vy * self.f[1] + vz * self.f[2]
        yc = vy * self.u[1] + vz * self.u[2]
        return (self.c[0] + self.F * vx / zc, self.c[1] - self.F * yc / zc)
    def depth(self, x, y, z=0.0):
        x -= self.t[0]; y -= self.t[1]; z -= self.t[2]
        x, y = x * self.cy - y * self.sy, x * self.sy + y * self.cy
        return (y + self.f[1] * self.D) * self.f[1] + (z + self.f[2] * self.D) * self.f[2]

def court3d(d, cam, a, extent=38, color=None):
    """Half court in world feet: court (x 0-50, y from baseline) -> world (x, -y). Rim at baseline+5.25."""
    lc = col(color or GRAY, 0.55 * a)
    W_ = lambda x, y: cam(x, -y)
    def poly(pts, w=2):
        d.line([W_(*p) for p in pts], fill=lc, width=w)
    poly([(0, 0), (50, 0), (50, extent), (0, extent), (0, 0)])
    poly([(17, 0), (17, 19), (33, 19), (33, 0)])
    poly([(25 + 6 * math.cos(math.radians(a_)), 19 + 6 * math.sin(math.radians(a_))) for a_ in range(0, 181, 6)])
    poly([(3, 0), (3, 14)]); poly([(47, 0), (47, 14)])
    a0 = math.degrees(math.asin((14 - 5.25) / 23.75))
    poly([(25 + 23.75 * math.cos(math.radians(a_)), 5.25 + 23.75 * math.sin(math.radians(a_)))
          for a_ in [a0 + (180 - 2 * a0) * i / 60 for i in range(61)]])
    return W_

def ring3d(d, cam, x, y, z, r, color, a, width=3, fill=False):
    pts = [cam(x + r * math.cos(k * math.pi / 12), -(y + r * math.sin(k * math.pi / 12)), z) for k in range(25)]
    if fill:
        d.polygon(pts, fill=col(color, a))
    else:
        d.line(pts, fill=col(color, a), width=width)
