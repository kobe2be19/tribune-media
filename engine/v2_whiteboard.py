import sys, math
sys.path.insert(0, "/home/claude/tribune/video")
from engine import *

TOTAL = 18.0
S = 19.5            # px per foot
LEFT = (W - 50 * S) / 2
TOP = 440           # baseline y

CAM = [None]
def P(x, y, z=0.0):  # court feet -> screen through current camera
    return CAM[0](x, -y, z)

def lerp(a, b, u):
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)

def court(d, a, g):
    court3d(d, CAM[0], a, extent=36)
    # backboard and rim at real height
    bb = [P(22, 4, 9.5), P(28, 4, 9.5), P(28, 4, 13), P(22, 4, 13)]
    d.polygon(bb, fill=col((30, 30, 30), 0.9 * a))
    d.line(bb + [bb[0]], fill=col(IVORY, 0.7 * a), width=3)
    d.line([P(25, 4, 0), P(25, 4, 9.5)], fill=col(GRAY, 0.4 * a), width=2)
    ring3d(d, CAM[0], 25, 5.25, 10, 0.75, CHAMP, a, width=4)
    ring3d(g.d, CAM[0], 25, 5.25, 10, 0.75, CHAMP, 0.7 * a, width=6); g.used = True

def player(d, ft, label, a, c=IVORY):
    sx, sy = P(ft[0], ft[1], 0)
    d.ellipse([sx - 26, sy - 9, sx + 26, sy + 9], fill=col((0, 0, 0), 0.55 * a))
    hx, hy = P(ft[0], ft[1], 4.5)
    text(d, (hx, hy), label, font("Caslon-Bold", 56), c, a)

def defender(d, ft, a):
    x, y = P(ft[0], ft[1], 3); k = 13
    c = col(SLATE, a)
    d.line([(x - k, y - k), (x + k, y + k)], fill=c, width=4)
    d.line([(x - k, y + k), (x + k, y - k)], fill=c, width=4)

def path(d, pts, u, c, a, width=4, dash=False):
    """Draw polyline pts (in px) up to fraction u, with an arrowhead."""
    if u <= 0 or a <= 0:
        return
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    L = sum(seg) * clamp(u)
    out = [pts[0]]; acc = 0
    for i, s in enumerate(seg):
        if acc + s >= L:
            out.append(lerp(pts[i], pts[i + 1], (L - acc) / s if s else 0)); break
        out.append(pts[i + 1]); acc += s
    if dash:
        for i in range(len(out) - 1):
            p0, p1 = out[i], out[i + 1]; dd = math.dist(p0, p1); n = int(dd // 22)
            for j in range(n + 1):
                q0 = lerp(p0, p1, min(1, j * 22 / dd if dd else 1)); q1 = lerp(p0, p1, min(1, (j * 22 + 12) / dd if dd else 1))
                d.line([q0, q1], fill=col(c, a), width=width)
    else:
        d.line(out, fill=col(c, a), width=width, joint="curve")
    if len(out) >= 2 and u > 0.05:
        (x0, y0), (x1, y1) = out[-2], out[-1]
        ang = math.atan2(y1 - y0, x1 - x0); h = 18
        d.polygon([(x1, y1), (x1 - h * math.cos(ang - 0.45), y1 - h * math.sin(ang - 0.45)),
                   (x1 - h * math.cos(ang + 0.45), y1 - h * math.sin(ang + 0.45))], fill=col(c, a))

def curve(p0, p1, p2, n=24):
    return [((1 - s) ** 2 * p0[0] + 2 * (1 - s) * s * p1[0] + s * s * p2[0],
             (1 - s) ** 2 * p0[1] + 2 * (1 - s) * s * p1[1] + s * s * p2[1]) for s in [i / n for i in range(n + 1)]]

# positions (feet)
O1a, O1b = (25, 32), (34, 22)
O5a, O5b, O5c = (32, 21), (27.5, 30.5), (25, 8)
O2a, O2b, O2c = (21, 20), (28, 24), (20, 29)
O3, O4 = (6, 5), (44, 5)
X5a, X5b = (30, 22), (29, 25.5)

def draw(im, d, t, g):
    chrome(d, "THE WHITEBOARD", t, TOTAL)
    # title
    a = env(t, 0.2, 2.6)
    text(d, (W / 2, 820), "Spain", font("Caslon-Regular", 130), IVORY, a)
    text(d, (W / 2, 960), "Pick-and-Roll", font("Caslon-Italic", 110), IVORY, a)
    text(d, (W / 2, 1090), "A SCREEN FOR THE SCREENER", font("Inter-Medium", 28), SLATE, a, spacing=5)

    a = env(t, 2.6, 16.0, fin=0.6)
    if a <= 0:
        endcard(d, t, 16.0, TOTAL); return
    yaw = -10 + 20 * clamp((t - 2.6) / 13.4)
    CAM[0] = Cam((25, -21, 0), 56, 48, yaw, 1480, (W / 2, 900))
    court(d, a, g)
    u_scr = ease((t - 3.6) / 1.2)          # 5 to screen
    u_att = ease((t - 5.2) / 1.6)          # 1 attacks, 5 rolls
    u_bs = ease((t - 5.6) / 1.2)           # 2 back screen
    u_pop = ease((t - 7.6) / 1.2)          # 2 pops
    u_pass = ease((t - 9.2) / 0.7)         # pass
    u_shot = ease((t - 10.4) / 1.0)        # shot

    p5 = lerp(O5a, O5b, u_scr) if u_att == 0 else lerp(O5b, O5c, u_att)
    p1 = lerp(O1a, O1b, u_att)
    p2 = lerp(O2a, O2b, u_bs) if u_pop == 0 else lerp(O2b, O2c, u_pop)
    x5 = lerp(X5a, X5b, u_att)
    def FC(p0, p1_, p2_):
        return [P(*q) for q in curve(p0, p1_, p2_)]

    # route lines
    path(d, [P(*O5a), P(*O5b)], u_scr, IVORY, 0.5 * a, 3)
    path(d, FC(O1a, (31, 30), O1b), u_att, CHAMP, a, 5)
    path(d, FC(O5b, (28, 18), O5c), u_att, IVORY, 0.9 * a, 4)
    path(d, [P(*O2a), P(*O2b)], u_bs, SLATE, a, 4)
    path(d, FC(O2b, (24, 30), O2c), u_pop, SLATE, a, 4)
    path(d, [P(*O1b), P(*O2c)], u_pass, CHAMP, a, 3, dash=True)
    if u_bs >= 1:
        bx, by = P(*O2b)
        d.line([(bx - 22, by + 16), (bx + 22, by - 16)], fill=col(SLATE, a), width=6)

    # players
    defender(d, x5, a * (1 - 0.5 * u_pop))
    player(d, O3, "3", a * 0.8); player(d, O4, "4", a * 0.8)
    player(d, p5, "5", a); player(d, p2, "2", a, SLATE if u_bs > 0 else IVORY)
    player(d, p1, "1", a, CHAMP)
    # ball (3D)
    if u_pass == 0:
        bf = (p1[0] + 1.2, p1[1], 3.5)
    elif u_shot == 0:
        q = lerp(O1b, O2c, u_pass); bf = (q[0], q[1], 4 + math.sin(math.pi * u_pass) * 1.5)
    else:
        q = lerp(O2c, (25, 5.25), u_shot); bf = (q[0], q[1], 8 + (10 - 8) * u_shot + math.sin(math.pi * u_shot) * 9)
    if u_shot < 1:
        if u_shot > 0:
            trail = [P(*lerp(O2c, (25, 5.25), k), 8 + 2 * k + math.sin(math.pi * k) * 9) for k in [u_shot * i / 16 for i in range(17)]]
            d.line(trail, fill=col(CHAMP, 0.5 * a), width=3)
            g.d.line(trail, fill=col(CHAMP, 0.5 * a), width=6)
        sx, sy = P(bf[0], bf[1], 0)
        d.ellipse([sx - 10, sy - 4, sx + 10, sy + 4], fill=col((0, 0, 0), 0.5 * a))
        bx, by = P(*bf)
        d.ellipse([bx - 12, by - 12, bx + 12, by + 12], fill=col(CHAMP, a))
        g.d.ellipse([bx - 16, by - 16, bx + 16, by + 16], fill=col(CHAMP, 0.8 * a)); g.used = True

    # step captions
    caps = [(3.6, 5.2, "5 sets the ball screen."), (5.2, 7.6, "1 attacks. 5 rolls. 2 back-screens the roller's defender."),
            (7.6, 10.4, "2 pops above the break."), (10.4, 13.0, "The defense has to choose. Someone is open."),
            (13.0, 16.0, "Make two defenders choose.")]
    for s0, s1, c in caps:
        ca = env(t, s0, s1) * a
        f = font("Caslon-Italic", 54) if s0 < 13 else font("Caslon-Regular", 70)
        para(d, W / 2, 1420, c, f, IVORY, ca, maxw=900)
    endcard(d, t, 16.0, TOTAL)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        for ts in sys.argv[1:]:
            frame(float(ts), TOTAL, draw).save(f"/home/claude/tribune/video/check_v2_{ts}.png")
    else:
        render("/home/claude/tribune/video/v2_whiteboard.mp4", TOTAL, draw)
