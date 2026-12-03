import sys, math
sys.path.insert(0, "/home/claude/tribune/video")
from engine import *

TOTAL = 18.0
GAMES = [("NEVADA", "57", "WASHINGTON ST.", "56", "W"),
         ("IOWA", "67", "PURDUE", "66", "M"),
         ("ARKANSAS", "83", "NORTH CAROLINA", "82", "M"),
         ("MERCER", "87", "GEORGIA STATE", "86", "M"),
         ("SAN DIEGO", "69", "HAWAI'I", "68", "M")]
LOSS = [26, 26, 24, 21, 16]                # losing teams' final shot distances (ft)
WIN = [(0.0, "LAYUP"), (0.0, "AND-ONE"), (13.75, "FT"), (13.75, "FT"), (12.0, "PULL-UP")]  # distance from rim

def draw(im, d, t, g):
    chrome(d, "ANALYTICS", t, TOTAL)
    # 1. the slate
    a = env(t, 0.2, 3.6)
    rise = (1 - ease((t - 0.2) / 0.6)) * 30
    text(d, (W / 2, 470 + rise), "Five games.", font("Caslon-Regular", 104), IVORY, a)
    text(d, (W / 2, 600 + rise), "One point each.", font("Caslon-Italic", 104), CHAMP, a)
    for i, (w, ws, l, ls, gen) in enumerate(GAMES):
        u = ease((t - 0.8 - i * 0.18) / 0.5) * a
        y = 800 + i * 92
        text(d, (W / 2 - 30, y), f"{w} {ws}", font("Inter-SemiBold", 34), IVORY, u, anchor="rm", spacing=2)
        text(d, (W / 2 + 30, y), f"{ls} {l}", font("Inter-Medium", 34), GRAY, u, anchor="lm", spacing=2)
        text(d, (W / 2, y), "·", font("Inter-Medium", 34), SLATE, u)
    text(d, (W / 2, 1290), "TUESDAY · DEC. 1 · MEN'S AND WOMEN'S", font("Inter-Medium", 24), SLATE, a, spacing=4)

    # 2. comebacks
    a = env(t, 3.6, 7.0)
    para(d, W / 2, 520, "Three winners were trailing with under two minutes left.", font("Caslon-Italic", 66), IVORY, a, maxw=860)
    for i, (n, lab, tm) in enumerate([("−6", "MERCER", "1:52"), ("−5", "SAN DIEGO", "1:53"), ("−4", "NEVADA", "1:22")]):
        u = ease((t - 4.1 - i * 0.25) / 0.5) * a
        x = W / 2 + (i - 1) * 300
        text(d, (x, 860), n, font("Caslon-Regular", 150), CHAMP, u)
        text(d, (x, 990), lab, font("Inter-SemiBold", 26), IVORY, u, spacing=4)
        text(d, (x, 1035), f"WITH {tm} LEFT", font("Inter-Medium", 22), GRAY, u, spacing=3)
    text(d, (W / 2, 1200), "All three won.", font("Caslon-Italic", 64), IVORY, env(t, 5.0, 7.0))

    # 3. 3D court: where it was decided
    a = env(t, 7.0, 12.8)
    if a > 0:
        yaw = -10 + 20 * clamp((t - 7.0) / 5.8)
        cam = Cam((25, -16, 0), 68, 42, yaw, 1380, (W / 2, 960))
        court3d(d, cam, a, extent=32)
        ring3d(d, cam, 25, 5.25, 0, 0.75, CHAMP, a)
        text(d, (W / 2, 360), "Where the finishes came from", font("Caslon-Italic", 60), IVORY, a)
        # losing teams' last shots: distance arcs (distance is exact; spot on the arc is not)
        for i, r in enumerate(sorted(set(LOSS), reverse=True)):
            u = ease((t - 7.5 - i * 0.25) / 0.6)
            if u <= 0:
                continue
            k = LOSS.count(r)
            pts = []
            for j in range(0, 61):
                ang = math.radians(20 + 140 * j / 60 * u)
                x, y = 25 + r * math.cos(ang), 5.25 + r * math.sin(ang)
                if 0 <= x <= 50 and y <= 32:
                    pts.append(cam(x, -y))
            if len(pts) > 1:
                d.line(pts, fill=col(SLATE, 0.8 * a), width=3 if k == 1 else 5)
            lx, ly = cam(25 + r * math.cos(math.radians([14, 26, 38, 50][i])), -(5.25 + r * math.sin(math.radians([14, 26, 38, 50][i]))))
            text(d, (lx + 12, ly), f"{r} FT", font("Inter-Medium", 22), SLATE, a * u, anchor="lm")
        # winning points: glowing columns
        for i, (r, lab) in enumerate(WIN):
            u = ease((t - 9.4 - i * 0.22) / 0.6)
            if u <= 0:
                continue
            ang = math.radians(70 + 10 * i) if r > 0 else math.radians(90)
            x, y = (25 + r * math.cos(ang), 5.25 + r * math.sin(ang)) if r > 0 else (25 + (i - 0.5) * 1.6, 6.6)
            h = 9 * u
            b = cam(x, -y, 0); tp = cam(x, -y, h)
            wpx = max(5, 1.1 * 1380 / cam.depth(x, -y, h / 2))
            d.line([b, tp], fill=col(CHAMP, a), width=int(wpx))
            g.d.line([b, tp], fill=col(CHAMP, 0.6 * a), width=int(wpx * 1.6))
            ring3d(d, cam, x, y, h, 0.6, (235, 214, 160), a, fill=True)
        g.used = True
        la = env(t, 10.2, 12.8)
        text(d, (W / 2 - 200, 1380), "WINNING POINTS", font("Inter-SemiBold", 24), CHAMP, la, spacing=4)
        text(d, (W / 2 - 200, 1425), "RIM, LINE, 12 FT", font("Inter-Medium", 22), IVORY, la, spacing=3)
        text(d, (W / 2 + 200, 1380), "LOSERS' LAST SHOTS", font("Inter-SemiBold", 24), SLATE, la, spacing=4)
        text(d, (W / 2 + 200, 1425), "16–26 FT · 0 FOR 5", font("Inter-Medium", 22), IVORY, la, spacing=3)

    # 4. kicker
    a = env(t, 12.8, 16.2)
    text(d, (W / 2, 640), "22.6 feet.", font("Caslon-Regular", 120), IVORY, a)
    text(d, (W / 2, 790), "0 for 5.", font("Caslon-Regular", 120), GRAY, a)
    text(d, (W / 2, 950), "The winners went", font("Caslon-Italic", 74), CHAMP, env(t, 13.6, 16.2))
    text(d, (W / 2, 1045), "to the basket.", font("Caslon-Italic", 74), CHAMP, env(t, 13.6, 16.2))
    if t > 13.6:
        text(g.d, (W / 2, 950), "The winners went", font("Caslon-Italic", 74), CHAMP, 0.55 * env(t, 13.6, 16.2))
        text(g.d, (W / 2, 1045), "to the basket.", font("Caslon-Italic", 74), CHAMP, 0.55 * env(t, 13.6, 16.2)); g.used = True
    endcard(d, t, 16.2, TOTAL)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        for ts in sys.argv[1:]:
            frame(float(ts), TOTAL, draw).save(f"/home/claude/tribune/video/check_v4_{ts}.png")
    else:
        render("/home/claude/tribune/video/v4_onepoint.mp4", TOTAL, draw)
