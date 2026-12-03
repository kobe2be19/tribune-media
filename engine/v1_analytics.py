import sys, json
sys.path.insert(0, "/home/claude/tribune/video")
from engine import *

SHOTS = json.loads(open("/home/claude/tribune/video/threes.json").read())  # [team(0 ATL,1 NY), x, y, made, corner]
TOTAL = 18.0

def bar3d(d, g, x0, y0, w, h, c, a):
    k = 16
    top = tuple(min(255, int(v * 1.25)) for v in c); side = tuple(int(v * 0.6) for v in c)
    d.polygon([(x0, y0), (x0 + k, y0 - k), (x0 + w + k, y0 - k), (x0 + w, y0)], fill=col(top, a))
    d.polygon([(x0 + w, y0), (x0 + w + k, y0 - k), (x0 + w + k, y0 + h - k), (x0 + w, y0 + h)], fill=col(side, a))
    d.rectangle([x0, y0, x0 + w, y0 + h], fill=col(c, a))
    g.d.rectangle([x0, y0, x0 + w, y0 + h], fill=col(c, 0.35 * a)); g.used = True

def shots3d(d, g, t, a, team, t0, dur, color):
    yaw = -14 + 28 * clamp((t - 9.2) / 5.2)
    cam = Cam((25, -17, 0), 70, 40, yaw, 1380, (W / 2, 930))
    court3d(d, cam, a, extent=30)
    rx, ry = cam(25, -5.25, 0)
    ring3d(d, cam, 25, 5.25, 0, 0.75, CHAMP, a)
    sh = [s for s in SHOTS if s[0] == team and s[4] == 0]
    sh_sorted = sorted(range(len(sh)), key=lambda i: -cam.depth(sh[i][1], -min(sh[i][2], 30)))
    made = att = 0
    for i in sh_sorted:
        s = sh[i]
        u = ease((t - t0 - dur * i / len(sh)) / 0.5)
        if u <= 0:
            continue
        x, y = s[1], min(s[2], 30)
        att += 1
        if s[3]:
            made += 1
            h = 10 * u
            b = cam(x, -y, 0); tp = cam(x, -y, h)
            wpx = max(4, 1.1 * 1380 / cam.depth(x, -y, h / 2))
            d.line([b, tp], fill=col(color, a), width=int(wpx))
            g.d.line([b, tp], fill=col(color, 0.55 * a), width=int(wpx * 1.5))
            ring3d(d, cam, x, y, h, 0.55, tuple(min(255, int(v * 1.2)) for v in color), a, fill=True)
            ring3d(d, cam, x, y, 0, 0.9, color, 0.5 * a, width=2)
        else:
            ring3d(d, cam, x, y, 0, 0.7, GRAY, 0.8 * a * u, width=2)
    g.used = True
    return made, att

def draw(im, d, t, g):
    chrome(d, "ANALYTICS", t, TOTAL)
    # 1. score
    a = env(t, 0.2, 3.0)
    text(d, (W / 2, 640), "Hawks 132", font("Caslon-Regular", 120), IVORY, a)
    text(d, (W / 2, 790), "Knicks 108", font("Caslon-Regular", 120), GRAY, a)
    text(d, (W / 2, 930), "NOV. 29 · MADISON SQUARE GARDEN", font("Inter-Medium", 26), SLATE, a, spacing=4)

    # 2. shot quality even
    a = env(t, 3.0, 6.4)
    para(d, W / 2, 520, "By shot quality, it was even.", font("Caslon-Italic", 70), IVORY, a)
    p = ease((t - 3.4) / 1.4)
    for i, (lab, v, c) in enumerate([("HAWKS", 104.4, CHAMP), ("KNICKS", 103.0, SLATE)]):
        y = 760 + i * 190
        text(d, (90, y - 50), lab, font("Inter-SemiBold", 26), IVORY, a, anchor="lm", spacing=4)
        bar3d(d, g, 90, y - 20, max(1, 740 * (v / 110) * p), 50, c, a)
        text(d, (90 + 740 * (v / 110) * p + 40, y + 5), f"{v * p:.0f}", font("Caslon-Regular", 54), IVORY, a, anchor="lm")
    text(d, (W / 2, 1180), "EXPECTED POINTS FROM EVERY ATTEMPT", font("Inter-Medium", 24), GRAY, a, spacing=4)

    # 3. inside the arc
    a = env(t, 6.4, 9.2)
    para(d, W / 2, 560, "Inside the arc, the Knicks won.", font("Caslon-Italic", 70), IVORY, a)
    text(d, (W / 2, 830), "58–56", font("Caslon-Regular", 200), IVORY, a)
    text(d, (W / 2, 1000), "TWO-POINT SCORING · NY–ATL", font("Inter-Medium", 26), SLATE, a, spacing=4)

    # 4. courts (3D)
    a = env(t, 9.2, 14.4)
    text(d, (W / 2, 330), "Above the break:", font("Caslon-Italic", 60), IVORY, a)
    ah = a * (1 - ease((t - 11.7) / 0.4))
    ak = a * ease((t - 11.9) / 0.4)
    if ah > 0:
        m, n = shots3d(d, g, t, ah, 0, 9.6, 1.9, CHAMP)
        text(d, (W / 2, 1360), "HAWKS", font("Inter-SemiBold", 30), IVORY, ah, spacing=6)
        text(d, (W / 2, 1460), f"{m}/{n}", font("Caslon-Regular", 120), CHAMP, ah)
    if ak > 0:
        m, n = shots3d(d, g, t, ak, 1, 12.0, 1.9, SLATE)
        text(d, (W / 2, 1360), "KNICKS", font("Inter-SemiBold", 30), IVORY, ak, spacing=6)
        text(d, (W / 2, 1460), f"{m}/{n}", font("Caslon-Regular", 120), SLATE, ak)

    # 5. kicker
    a = env(t, 14.4, 16.6)
    text(d, (W / 2, 640), "8 more threes.", font("Caslon-Regular", 96), IVORY, a)
    text(d, (W / 2, 780), "24 points.", font("Caslon-Regular", 96), IVORY, a)
    text(d, (W / 2, 920), "The whole margin.", font("Caslon-Italic", 96), CHAMP, a)
    if a > 0:
        text(g.d, (W / 2, 920), "The whole margin.", font("Caslon-Italic", 96), CHAMP, 0.6 * a); g.used = True

    endcard(d, t, 16.6, TOTAL)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        for ts in sys.argv[1:]:
            frame(float(ts), TOTAL, draw).save(f"/home/claude/tribune/video/check_v1_{ts}.png")
    else:
        render("/home/claude/tribune/video/v1_analytics.mp4", TOTAL, draw)
