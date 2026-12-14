"""Original cast for 'The water-carrier who sat on the Mughal throne'.
Humayun (tall, thin, hooked nose, huge cream turban), Nizam the bhishti (short, round,
bald, bulb nose, huge black barbed beard), the Fat Amir (huge, gold teeth, pale moustache)."""
import numpy as np
from kit import (C, INK, FINE, Part, catmull, ellipse_pts, eye, brow, mouth, hand, jaw_warp, arc)

EXPRS = ["neutral", "blink", "shock", "joy", "angry", "gasp", "smug", "blow", "sad"]


def eyes_mouth_for(expr):
    return {
        "neutral": ("normal", "normal", "closed", 0),
        "blink": ("blink", "normal", "closed", 0),
        "shock": ("shock", "shock", "open", 26),
        "gasp": ("shock", "sad", "open", 12),
        "joy": ("joy", "joy", "grin", 8),
        "angry": ("angry", "angry", "grin", 0),
        "smug": ("blink", "joy", "smug", 0),
        "blow": ("normal", "shock", "blow", 0),
        "sad": ("normal", "sad", "closed", 0),
    }[expr]


# ============================ HUMAYUN ============================
def humayun_head(expr):
    es, bs, ms, drop = eyes_mouth_for(expr)

    def draw(p):
        p.reseed("neck")
        p.blob([(-30, 10), (30, 10), (28, -70), (-28, -70)], C["skin"],
               shades=[([(-40, -80), (40, -80), (40, -40), (-40, -20)], C["skin_d"])])
        p.fine([(-12, -10), (-6, -30)], w=1.5); p.fine([(14, -8), (10, -26)], w=1.5)
        # ear (back of head)
        p.reseed("ear")
        p.blob([(-58, -170), (-82, -178), (-92, -150), (-80, -122), (-60, -128)], C["skin"],
               shades=[([(-100, -150), (-50, -130), (-50, -110), (-100, -110)], C["skin_d"])])
        p.ink([(-66, -162), (-80, -158), (-80, -140), (-70, -136)], w=2.2)
        # face mass (lumpy, long)
        p.reseed("face")
        face = [(-62, -232), (-20, -252), (40, -246), (70, -218), (82, -178), (86, -142), (80, -112), (66, -86),
                (46, -66), (16, -54), (-18, -60), (-46, -78), (-64, -112), (-74, -152), (-72, -198)]
        face = jaw_warp(face, -100, drop)
        F = p.blob(face, C["skin"], shades=[
            ([(-80, -260), (-40, -260), (-55, -40), (-80, -40)], C["skin_d"]),            # far-side shade
            ([(-80, -250), (100, -250), (100, -222), (-80, -208)], C["skin_d"]),          # turban shadow
        ], lines=lambda q: q.blob(ellipse_pts(52, -150, 16, 10, rot=-0.4), C["skin_l"], w=0))
        # skin texture: pores and stubble
        p.reseed("pores")
        p.dots(p.scatter([(20, -150), (70, -150), (70, -120), (20, -125)], 10), r=1.1)
        p.ticks(p.scatter(jaw_warp([(-40, -90), (60, -95), (50, -62), (-20, -62)], -100, drop), 26), length=3.5, angle=1.4, w=1.3, color=INK, op=0.6)
        # eyes (crowded to the middle-right), brows
        eye(p, 44, -166, 10.5, es, look=(0.25, 0), side=1, key="eR")
        eye(p, 6, -163, 9.0, es, look=(0.25, 0), side=-1, key="eL")
        brow(p, 44, -188, 30, bs, side=1, key="bR")
        brow(p, 5, -185, 26, bs, side=-1, key="bL")
        # crow's feet + cheek fold
        p.ticks([(64, -170), (66, -160), (63, -151)], length=7, angle=0.2, w=1.4)
        # long hooked nose, protruding past the face line
        p.reseed("nose")
        nose = [(22, -172), (40, -150), (66, -130), (90, -114), (88, -102), (70, -100), (54, -106), (38, -118)]
        p.blob(nose, C["skin"], w=3.5, shades=[([(30, -110), (100, -112), (100, -95), (30, -95)], C["skin_d"])],
               lines=lambda q: q.blob([(34, -150), (60, -132), (64, -138), (40, -156)], C["skin_l"], w=0))
        nost = (60, -104) if expr != "angry" else (60, -103)
        p.blob(ellipse_pts(*nost, 6 if expr == "angry" else 4.5, 3.2, n=8), C["mouth"], w=1.5)
        # cheek fold from nose wing to jowl
        p.fine(jaw_warp([(50, -104), (42, -88), (40, -70)], -100, drop * 0.5), w=2.0)
        # mouth
        mouth(p, 44, -86, 40, ms, drop=drop, key="m")
        # thin drooping moustache (solid black, barbed)
        p.reseed("moustache")
        lift = -6 if ms == "grin" else 0
        for side, tip in ((1, (78, -66 + lift)), (-1, (14, -64 + lift))):
            pts = [(46, -97), (46 + side * 16, -94), (46 + side * 26, -86 + lift), tip]
            p.ink(pts, w=7, taper=(0.1, 0.9), press=0.15)
            p.ticks([(46 + side * 20, -92)], length=5, angle=1.6, w=1.4, color=INK)
        # pointed goatee
        p.reseed("goatee")
        g = jaw_warp([(28, -66), (44, -64), (58, -70), (52, -50), (40, -24), (32, -48)], -100, drop)
        p.blob(g, INK, w=2)
        p.ticks(g[:4] + np.array([0, -3]), length=4, angle=-1.5, w=1.3, color=INK)
        # huge cream turban with wrap folds, gold jigha, red plume, pearl string
        p.reseed("turban")
        tb = [(-92, -226), (-104, -276), (-84, -334), (-30, -368), (40, -372), (98, -340), (114, -282), (98, -226), (40, -212), (-24, -212)]
        T = p.blob(tb, C["cream"], w=4.2, shades=[([(80, -420), (160, -420), (160, -200), (10, -200)], C["cream_d"])],
                   lines=lambda q: [q.ink(catmull([(-96, -250 - k * 26), (0, -262 - k * 32), (104, -238 - k * 30)]), w=2.6, taper=(.3, .3))
                                    for k in range(4)])
        p.ink([(-50, -216), (-60, -300), (-20, -360)], w=2.2, color=FINE, op=0.8)
        for k, (x, y) in enumerate(catmull([(-70, -240), (0, -228), (90, -252)], step=9)):
            p.blob(ellipse_pts(x, y, 4, 4, n=6), C["cream_l"], w=1.2, jit=0.1)
        p.reseed("plume")
        plume = [(54, -312), (62, -360), (84, -410), (110, -446), (100, -404), (80, -356), (66, -314)]
        p.blob(plume, C["red"], w=2.8, shades=[([(60, -460), (130, -460), (70, -300)], C["red_d"])])
        for k in range(9):
            y = -330 - k * 12
            p.ticks([(64 + k * 4.6, y)], length=11, angle=-2.4, w=1.4, color=INK)
        p.blob(ellipse_pts(58, -300, 16, 20, n=10), C["gold"], w=2.8, shades=[([(58, -330), (90, -330), (90, -270), (40, -280)], C["gold_d"])])
        p.blob(ellipse_pts(58, -300, 7, 9, n=8), C["red"], w=1.8)
        p.blob(ellipse_pts(58, -272, 5, 7, n=8), C["cream_l"], w=1.6)
        p.sparkle(48, -312, 9)
    return draw


def humayun_body(wet=False):
    def draw(p):
        p.reseed("legs")
        for x in (-48, 40):
            p.blob([(x - 26, 700), (x + 26, 700), (x + 24, 900), (x - 22, 900)], C["red"], w=3.2,
                   shades=[([(x - 40, 700), (x - 4, 700), (x - 10, 910), (x - 40, 910)], C["red_d"])])
            p.ticks([(x, 800 + k * 18) for k in range(5)], length=26, angle=0.1, w=1.6)
            p.blob([(x - 30, 892), (x + 34, 890), (x + 62, 880), (x + 70, 866), (x + 52, 912), (x - 30, 918)], C["gold"], w=3,
                   shades=[([(x - 40, 905), (x + 80, 900), (x + 80, 930), (x - 40, 930)], C["gold_d"])])
        p.reseed("jama")
        jama = [(-34, 0), (34, 0), (96, 30), (104, 70), (80, 300), (150, 720), (90, 748), (0, 756), (-96, 748), (-152, 716), (-78, 300), (-102, 70), (-94, 30)]
        J = p.blob(jama, C["cobalt"], w=4.2, shades=[([(-200, -20), (10, -20), (-60, 800), (-200, 800)], C["cobalt_d"])],
                   lines=lambda q: [q.scroll(x, y, r=7, color=C["gold"], flip=1 if (x + y) % 2 else -1)
                                    for x, y in [(xx, yy) for yy in range(380, 720, 46) for xx in range(-120, 130, 44)]
                                    if abs(x) < 50 + (y - 300) * 0.22])
        p.ink([(-24, 6), (10, 90), (50, 210), (62, 296)], w=3.2)  # angarkha crossover
        for k in range(5):
            p.blob(ellipse_pts(14 + k * 10, 100 + k * 40, 4.5, 4.5, n=6), C["gold"], w=1.5)
        p.ticks([(-40 + k * 20, 330) for k in range(5)], length=60, angle=1.6, spread=0.12, w=1.8, color=FINE)  # skirt pleats
        # gold patka sash
        p.reseed("patka")
        p.blob([(-82, 280), (84, 280), (88, 318), (-86, 318)], C["gold"], w=3, shades=[([(-100, 300), (100, 300), (100, 330), (-100, 330)], C["gold_d"])])
        sash = [(4, 314), (42, 314), (50, 610), (30, 640), (8, 612)]
        p.blob(sash, C["gold"], w=3, shades=[([(26, 300), (60, 300), (60, 660), (26, 660)], C["gold_d"])],
               lines=lambda q: [q.ink([(0, y), (60, y + 4)], w=3, color=C["red"], taper=(0, 0)) for y in range(360, 640, 34)])
        p.dash_rows([(14, 600), (46, 600), (36, 650), (20, 650)], gap=6, dash=4, angle=1.57, w=1.6, color=INK)
        # neckline band
        p.blob([(-36, -4), (36, -4), (30, 22), (-30, 22)], C["gold"], w=2.6)
        p.dots([(x, 9) for x in range(-24, 30, 8)], r=2.2, color=C["red"], op=1)
        if wet:
            p.ticks(p.scatter(jama, 40), length=8, angle=1.57, w=1.6, color=C["cobalt_l"], op=0.8)
    return draw


def humayun_arm(tone, pose="open"):
    sleeve = C["cobalt"] if tone == "lit" else C["cobalt_d"]

    def draw(p):
        p.reseed("sleeve" + tone)
        S = [(-30, -10), (26, -14), (30, 120), (22, 300), (-18, 302), (-26, 120)]
        p.blob(S, sleeve, w=3.8, shades=[([(-60, -30), (-4, -30), (-10, 330), (-60, 330)], C["cobalt_d"])] if tone == "lit" else ())
        p.fine([(-8, 150), (8, 170)], w=1.6); p.fine([(-12, 220), (10, 236)], w=1.6)
        p.blob([(-22, 288), (24, 288), (24, 318), (-22, 318)], C["gold"], w=2.8)
        p.ticks([(x, 303) for x in range(-16, 22, 7)], length=7, angle=1.57, w=1.3, color=INK)
        hand(p, 1, 314, 0, 1.25, tone, pose, ring=(tone == "lit"), key="hand" + tone + pose)
    return draw


# ============================ NIZAM ============================
def nizam_head(expr):
    es, bs, ms, drop = eyes_mouth_for(expr)
    drop = drop * 0.8

    def draw(p):
        p.reseed("neck")
        p.blob([(-40, 10), (40, 10), (38, -60), (-38, -60)], C["skin"], shades=[([(-50, -70), (50, -70), (50, 20), (-50, 20)], C["skin_d"])])
        # ears (big)
        p.reseed("ears")
        for sx, tone in ((-1, C["skin_d"]), (1, C["skin"])):
            ex = sx * 104
            p.blob([(ex - sx * 4, -176), (ex + sx * 30, -186), (ex + sx * 40, -150), (ex + sx * 26, -112), (ex - sx * 2, -118)], tone, w=3.2)
            p.ink([(ex + sx * 8, -170), (ex + sx * 24, -164), (ex + sx * 24, -136), (ex + sx * 12, -130)], w=2.2)
        # big round bald head
        p.reseed("skull")
        head = [(-104, -150), (-100, -214), (-60, -262), (0, -276), (62, -262), (102, -214), (110, -150), (100, -96), (60, -66), (0, -58), (-62, -66), (-100, -100)]
        p.blob(head, C["skin"], w=4, shades=[([(-130, -300), (-60, -300), (-20, -40), (-130, -40)], C["skin_d"])],
               lines=lambda q: q.blob(ellipse_pts(36, -236, 30, 14, rot=-0.3), C["skin_l"], w=0))
        # forehead wrinkles following the skull
        for k in range(3):
            y = -226 + k * 13
            p.ink(catmull([(-40, y + 4), (8, y - 4), (56, y + 3)]), w=2.0, color=FINE, op=0.8, taper=(.3, .3))
        p.dots(p.scatter([(-60, -250), (60, -250), (70, -200), (-60, -200)], 14), r=1.1)
        # red skullcap with knit dash rows
        p.reseed("cap")
        cap = [(-74, -246), (-40, -280), (20, -290), (72, -264), (60, -244), (0, -256), (-50, -240)]
        p.blob(cap, C["red"], w=3.2, shades=[([(-80, -300), (-20, -300), (-10, -230), (-80, -230)], C["red_d"])])
        p.dash_rows(cap, gap=7, dash=4, angle=0.4, w=1.4, color=INK, op=0.7)
        # huge bushy black barbed beard (jaw moves with drop)
        p.reseed("beard")
        bd = [(-104, -140), (-96, -96), (-110, -40), (-84, 0), (-60, 30), (-26, 18), (0, 48), (30, 20), (64, 34), (88, 2), (114, -40), (100, -98), (108, -142),
              (84, -110), (40, -118), (0, -112), (-46, -116), (-80, -112)]
        bd = jaw_warp(bd, -110, drop)
        B = catmull(bd, closed=True, step=4)
        # barbed edge: spikes on lower outline
        cen = B.mean(0)
        spikes = B.copy()
        for i in range(0, len(B), 2):
            if B[i, 1] > -100:
                v = B[i] - cen; v /= np.hypot(*v)
                spikes[i] += v * p.rng.uniform(5, 11)
        p.blob(spikes, INK, w=2, smooth=False, jit=0.3)
        p.ticks(p.scatter(bd, 30), length=8, angle=1.4, w=1.5, color=C["cobalt_d"], op=0.9)
        # mouth inside the beard (wide enough to clear it)
        mouth(p, 4, -92, 70 if ms == "grin" else 52, ms, drop=drop, gap=2, key="m")
        # bushy moustache that curls up at the ends
        p.reseed("moustache")
        lift = -8 if ms in ("grin", "smug") else 0
        for sx in (-1, 1):
            m = [(4, -116), (sx * 30 + 4, -118), (sx * 60 + 4, -108 + lift), (sx * 74 + 4, -126 + lift), (sx * 66 + 4, -136 + lift), (sx * 40 + 4, -128), (4, -124)]
            p.blob(m, INK, w=2)
            p.ticks([(sx * 40 + 4, -124)], length=8, angle=0.3, w=1.3, color=C["cobalt_d"])
        # bulb nose, small eyes crowded around it
        eye(p, -32, -164, 9, es, look=(0.3, 0.05), side=-1, key="eL")
        eye(p, 42, -162, 9.5, es, look=(0.3, 0.05), side=1, key="eR")
        brow(p, -32, -186, 34, bs, side=-1, thick=10, key="bL")
        brow(p, 43, -184, 34, bs, side=1, thick=10, key="bR")
        p.reseed("nose")
        n = ellipse_pts(8, -134, 30, 26, n=12, lump=0.05, rng=p.rng)
        p.blob(n, C["skin"], w=3.8, shades=[([(-40, -125), (60, -128), (60, -100), (-40, -100)], C["skin_d"])],
               lines=lambda q: q.blob(ellipse_pts(16, -146, 9, 6), C["skin_l"], w=0))
        fl = 1.4 if expr == "angry" else 1
        for sx in (-1, 1):
            p.blob(ellipse_pts(8 + sx * 12, -118, 5 * fl, 3.4 * fl, n=8), C["mouth"], w=1.4)
        p.dots(p.scatter(n, 8), r=1.0)
        if expr == "blow":
            for sx in (-1, 1):
                p.blob(ellipse_pts(sx * 64, -102, 20, 16, n=10), C["skin_l"], w=0)
    return draw


def nizam_body():
    def draw(p):
        p.reseed("dhoti")
        d = [(-120, 260), (124, 260), (130, 420), (60, 470), (20, 440), (-40, 470), (-120, 430)]
        p.blob(d, C["cobalt"], w=4, shades=[([(-160, 240), (-10, 240), (-60, 500), (-160, 500)], C["cobalt_d"])])
        for k in range(4):
            p.ink([(-60 + k * 40, 290), (-70 + k * 44, 440)], w=2.0, color=FINE, op=0.8)
        for x in (-50, 50):
            p.blob([(x - 24, 450), (x + 24, 450), (x + 22, 520), (x - 22, 520)], C["skin"], w=3.2)
            p.blob([(x - 30, 512), (x + 36, 512), (x + 40, 532), (x - 32, 534)], C["skin_d"], w=3)
        p.reseed("torso")
        tor = [(-60, 0), (60, 0), (124, 40), (150, 150), (140, 270), (0, 290), (-140, 270), (-150, 150), (-124, 40)]
        p.blob(tor, C["skin"], w=4.2, shades=[([(-200, -20), (-40, -20), (-90, 320), (-200, 320)], C["skin_d"])],
               lines=lambda q: q.blob(ellipse_pts(50, 170, 40, 26), C["skin_l"], w=0))
        p.ticks(p.scatter([(-50, 30), (50, 30), (40, 140), (-40, 140)], 34), length=7, angle=1.2, w=1.5, color=INK, op=0.8)
        p.ink(arc(10, 200, 14, 200, 340, 7), w=2.2)  # navel fold
        # open cream vest (bandi) with florals
        p.reseed("vest")
        for sx in (-1, 1):
            v = [(sx * 40, -4), (sx * 126, 36), (sx * 152, 150), (sx * 142, 272), (sx * 70, 284), (sx * 52, 120)]
            p.blob(v, C["cream"] if sx > 0 else C["cream_d"], w=3.8,
                   lines=lambda q, sx=sx: [q.blob(ellipse_pts(sx * (90 + (k % 2) * 22), 70 + k * 40, 6, 6, n=6), C["red"], w=1.4) for k in range(5)])
        p.ink([(-120, 268), (0, 282), (124, 268)], w=3)
    return draw


def nizam_arm(tone, pose="open"):
    fill = C["skin"] if tone == "lit" else C["skin_d"]

    def draw(p):
        p.reseed("arm" + tone)
        A = [(-36, -14), (34, -16), (36, 110), (24, 214), (-20, 216), (-34, 110)]
        p.blob(A, fill, w=3.8, shades=[([(-60, -30), (-8, -30), (-14, 240), (-60, 240)], C["skin_d"])] if tone == "lit" else ())
        p.ticks(p.scatter(A, 16), length=6, angle=1.3, w=1.4, color=INK, op=0.7)
        p.blob([(-34, 60), (35, 60), (35, 70), (-34, 70)], C["red"], w=1.6, jit=0.1)  # red thread armband
        hand(p, 2, 210, 0, 1.45, tone, pose, key="hand" + tone + pose)
    return draw


def mashk(inflate=1.0):
    def draw(p):
        p.reseed("mashk")
        s = inflate
        body = [(-150 * s, -10), (-110 * s, -84 * s), (0, -104 * s), (120 * s, -80 * s), (166 * s, -10), (130 * s, 70 * s), (0, 92 * s), (-126 * s, 66 * s)]
        B = p.blob(body, C["red_d"], w=4.2, shades=[([(-300, 20), (300, -10), (300, 200), (-300, 200)], "#4f1212")],
                   lines=lambda q: q.blob(ellipse_pts(-20, -54 * s, 70 * s, 16 * s, rot=-0.08), C["red"], w=0))
        # goat-leg stubs tied off
        for (x, y, a) in [(-120, -70, -2.3), (120, -66, -0.8), (-110, 60, 2.3), (110, 60, 0.8)]:
            x *= s; y *= s
            p.blob([(x, y), (x + np.cos(a) * 46 - 10, y + np.sin(a) * 46), (x + np.cos(a) * 50 + 8, y + np.sin(a) * 50 + 6), (x + 12, y + 6)], C["red_d"], w=3)
            p.ink([(x + np.cos(a) * 38 - 8, y + np.sin(a) * 38 - 6), (x + np.cos(a) * 38 + 12, y + np.sin(a) * 38 + 8)], w=4, color=C["cream"])
        # neck spout with rope
        p.blob([(150 * s, -30), (200 * s, -50), (212 * s, -22), (164 * s, 12)], C["red_d"], w=3)
        p.ink([(176 * s, -46), (186 * s, -10)], w=5, color=C["cream"])
        # stitched seam: dash row
        seam = catmull([(-130 * s, 0), (-40 * s, 20 * s), (60 * s, 14 * s), (150 * s, -8)], step=10)
        p.ticks(seam, length=8, angle=1.57, spread=0.15, w=2.0, color=C["gold"], op=1)
        p.ticks(p.scatter(B, 30), length=5, angle=0.3, w=1.4, color=INK, op=0.6)
        p.sparkle(-56 * s, -70 * s, 10)
    return draw


# ============================ FAT AMIR (reaction extra) ============================
def amir_head(expr):
    es, bs, ms, drop = eyes_mouth_for(expr)

    def draw(p):
        p.reseed("head")
        h = [(-120, -150), (-106, -232), (-50, -262), (40, -264), (112, -226), (126, -150), (134, -84), (112, -30), (50, 6), (-40, 8), (-112, -26), (-134, -86)]
        h = jaw_warp(h, -80, drop)
        p.blob(h, C["skin"], w=4.2, shades=[([(-160, -300), (-50, -300), (-80, 40), (-160, 40)], C["skin_d"])],
               lines=lambda q: [q.blob(ellipse_pts(70, -130, 26, 16), C["skin_l"], w=0)])
        # jowls + double chin as structure
        p.reseed("jowl")
        p.ink(jaw_warp([(-104, -100), (-110, -60), (-80, -24)], -80, drop), w=3)
        p.ink(jaw_warp([(104, -100), (112, -60), (84, -26)], -80, drop), w=3)
        p.ink(jaw_warp([(-60, -8), (0, 4), (60, -8)], -80, drop), w=2.6)
        p.fine(jaw_warp([(-50, 2), (0, 14), (50, 2)], -80, drop), w=1.8)
        p.fine([(-30, -110), (-54, -70)], w=2.2); p.fine([(56, -110), (78, -70)], w=2.2)
        p.ticks(p.scatter([(-90, -110), (90, -110), (90, -60), (-90, -60)], 20), length=3.5, angle=1.4, w=1.3, color=INK, op=0.55)
        p.dots(p.scatter([(-80, -140), (100, -140), (100, -100), (-80, -100)], 14), r=1.1)
        # tiny eyes crowded in the middle
        eye(p, -24, -158, 8, es, look=(0.1, 0), side=-1, lid=0.5, key="eL")
        eye(p, 34, -157, 8, es, look=(0.1, 0), side=1, lid=0.5, key="eR")
        brow(p, -25, -180, 30, bs, side=-1, thick=8, color=C["cream_d"], key="bL")
        brow(p, 35, -179, 30, bs, side=1, thick=8, color=C["cream_d"], key="bR")
        p.reseed("nose")
        p.blob([(0, -160), (-10, -128), (-22, -114), (6, -104), (34, -112), (22, -130)], C["skin"], w=3.4,
               shades=[([(-30, -116), (40, -116), (40, -100), (-30, -100)], C["skin_d"])])
        p.blob(ellipse_pts(-6, -110, 4.5, 3, n=8), C["mouth"], w=1.2); p.blob(ellipse_pts(20, -110, 4.5, 3, n=8), C["mouth"], w=1.2)
        mouth(p, 6, -78, 64, ms, drop=drop, teeth_col=C["gold"], key="m")
        # pale barbed moustache curled up
        p.reseed("mous")
        lift = -6 if ms == "grin" else 0
        for sx in (-1, 1):
            m = [(6, -98), (sx * 34 + 6, -96), (sx * 70 + 6, -100 + lift), (sx * 84 + 6, -122 + lift), (sx * 74 + 6, -128 + lift), (sx * 60 + 6, -108), (6, -106)]
            p.blob(m, C["cream"], w=2.6)
            p.ticks([(sx * 50 + 6, -98)], length=7, angle=1.6, w=1.4, color=INK)
        # huge red turban with gold band + medallion
        p.reseed("turban")
        t = [(-126, -200), (-136, -270), (-90, -330), (0, -348), (96, -330), (140, -270), (130, -200), (60, -214), (-50, -214)]
        p.blob(t, C["red"], w=4.2, shades=[([(-160, -360), (-40, -360), (-90, -190), (-160, -190)], C["red_d"])],
               lines=lambda q: [q.ink(catmull([(-140, -232 - k * 28), (0, -250 - k * 30), (140, -232 - k * 26)]), w=2.4) for k in range(3)])
        p.blob([(-120, -208), (126, -208), (124, -226), (-118, -228)], C["gold"], w=2.6)
        p.medallion(0, -282, r=22)
        p.sparkle(-8, -292, 9)
    return draw


def amir_body():
    def draw(p):
        p.reseed("body")
        b = [(-80, 0), (80, 0), (200, 60), (236, 260), (230, 520), (0, 560), (-230, 520), (-236, 260), (-200, 60)]
        p.blob(b, C["red"], w=4.4, shades=[([(-300, -20), (-60, -20), (-140, 600), (-300, 600)], C["red_d"])],
               lines=lambda q: [q.medallion(x, y, r=16, fill=C["gold"], ring=C["cobalt"]) for y in range(90, 520, 80) for x in range(-180, 200, 90)])
        p.blob([(-200, 300), (200, 300), (204, 340), (-204, 340)], C["gold"], w=3)
        # baked arms clasping the belly
        for sx, tone in ((-1, "shade"), (1, "lit")):
            p.blob([(sx * 196, 60), (sx * 236, 160), (sx * 170, 290), (sx * 120, 300), (sx * 150, 200)], C["red"] if tone == "lit" else C["red_d"], w=3.8)
            hand(p, sx * 120, 286, (-1.2 if sx > 0 else 1.2), 1.5, tone, "open", ring=True, key="h" + tone)
    return draw


# ============================ rig ============================
class Rig:
    """Jointed cut-out: body (origin = neck base), one head per expression, back/front arm."""

    def __init__(self, name, head_fn, body_fn, arm_fn, neck=(0, 0), shoulders=((-70, 40), (70, 40)),
                 head_box=(-170, -480, 170, 80), body_box=(-260, -40, 260, 960), arm_box=(-80, -40, 80, 420),
                 exprs=EXPRS, arm_poses=("open",), blur=0.0):
        self.name = name
        self.heads = {e: Part(f"{name}_head_{e}", head_box, head_fn(e)) for e in exprs}
        self.body = Part(f"{name}_body", body_box, body_fn())
        self.arms = {}
        if arm_fn:
            for tone in ("lit", "shade"):
                for ps in arm_poses:
                    self.arms[(tone, ps)] = Part(f"{name}_arm_{tone}_{ps}", arm_box, arm_fn(tone, ps))
        self.neck, self.shoulders = neck, shoulders

    def draw(self, canvas, M, pose, blur=0):
        from kit import place, M_T, M_R, M_S
        g = lambda part: part.blurred(blur) if blur else part
        bob = pose.get("breath", 0.0)
        MB = M @ M_T(pose.get("x", 0), pose.get("y", 0)) @ M_R(pose.get("rot", 0)) @ M_S(pose.get("s", 1) * pose.get("flip", 1), pose.get("s", 1)) @ M_S(1, 1 + bob)
        def arm(idx, tone):
            if not self.arms:
                return
            sx, sy = self.shoulders[idx]
            ang = pose.get("arm_b" if idx == 0 else "arm_f", 0)
            ps = pose.get("pose_b" if idx == 0 else "pose_f", "open")
            part = self.arms.get((tone, ps)) or self.arms[(tone, "open")]
            place(canvas, g(part), MB @ M_T(sx, sy) @ M_R(ang))
        arm(0, "shade")
        place(canvas, g(self.body), MB)
        hx, hy = self.neck
        pulse = pose.get("pulse", 0.0)
        MH = MB @ M_T(hx, hy) @ M_R(pose.get("head_rot", 0)) @ M_S(1 + pulse) @ M_T(0, -bob * 300)
        place(canvas, g(self.heads[pose.get("expr", "neutral")]), MH)
        arm(1, "lit")
