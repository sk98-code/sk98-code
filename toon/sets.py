"""Sets built in depth layers + props. World units = output px at zoom 1."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from kit import C, INK, FINE, Part, catmull, ellipse_pts, arc


# ============================ NIGHT RIVER (Chausa, the Ganges) ============================
def sky_night(p):
    p.poly([(-1400, -2000), (1400, -2000), (1400, 600), (-1400, 600)], C["night"])
    # clouds: cobalt with salmon moon-lit rims
    for (x, y, s) in [(-500, -1100, 1.0), (520, -650, 0.8), (-180, -560, 0.7), (700, -1250, 0.9)]:
        p.reseed(f"cloud{x}")
        pts = [(x - 260 * s, y), (x - 160 * s, y - 60 * s), (x - 40 * s, y - 90 * s), (x + 110 * s, y - 70 * s), (x + 260 * s, y - 10 * s), (x + 120 * s, y + 30 * s), (x - 140 * s, y + 30 * s)]
        p.blob(pts, C["cobalt_d"], w=2.4, shades=[([(x - 400, y - 200), (x + 400, y - 200), (x + 400, y - 40 * s), (x - 400, y - 10 * s)], C["skin_d"])])
        p.dash_rows(pts, gap=12, dash=7, angle=0.0, w=1.4, color=C["cobalt_l"], op=0.5)
    p.reseed("stars")
    for k in range(70):
        x, y = p.rng.uniform(-1300, 1300), p.rng.uniform(-1900, 0)
        p.dots([(x, y)], r=p.rng.uniform(1.2, 2.6), color=C["cream_l"], op=0.9)
    p.reseed("moon")
    m = ellipse_pts(260, -1020, 96, 96, n=16, lump=0.02, rng=p.rng)
    p.blob(m, C["cream"], w=3, shades=[([(150, -1200), (400, -1200), (400, -900), (300, -900)], C["cream_d"])])
    for (x, y, r) in [(230, -1050, 14), (300, -990, 10), (250, -980, 7)]:
        p.blob(ellipse_pts(x, y, r, r * 0.8, n=8), C["cream_d"], w=1.4)


def moon_halo(p):
    for r, op in [(300, 0.10), (220, 0.14), (160, 0.18)]:
        p.raw(f'<circle cx="260" cy="-1020" r="{r}" fill="{C["cream_l"]}" fill-opacity="{op}"/>')


def far_shore(p):
    p.reseed("hills")
    hill = [(-1500, -40), (-1100, -140), (-700, -110), (-300, -200), (100, -150), (500, -230), (900, -160), (1500, -120), (1500, 120), (-1500, 120)]
    p.blob(hill, C["cobalt_d"], w=3, smooth=False,
           shades=[([(-1600, -300), (1600, -300), (1600, -150), (-1600, -60)], C["night"])])
    # burning camp: tents lit salmon / cobalt shadow
    for i, x in enumerate(range(-1100, 1200, 260)):
        p.reseed(f"tent{i}")
        y = -60 - 30 * np.sin(i)
        h = 120 + 30 * np.cos(i * 1.7)
        t = [(x - 90, y + 50), (x, y - h), (x + 90, y + 50)]
        p.blob(t, C["skin"], w=3, smooth=False, shades=[([(x, y - h - 10), (x + 120, y - h), (x + 120, y + 80), (x, y + 80)], C["cobalt"])])
        p.ink([(x, y - h), (x - 10, y + 50)], w=2.2)
        p.blob([(x - 20, y + 50), (x, y - 10), (x + 20, y + 50)], C["mouth"], w=1.8, smooth=False)
        p.ink([(x, y - h), (x, y - h - 40)], w=2.4)
        p.blob([(x, y - h - 40), (x + 34, y - h - 30), (x, y - h - 22)], C["red"], w=1.6, smooth=False)
    p.reseed("bank")
    p.blob([(-1500, 40), (1500, 20), (1500, 140), (-1500, 140)], C["night"], w=2.6)


def fire(p):
    """One flame clump (animated by scale/flicker at composite time)."""
    p.reseed("flame")
    outer = [(-60, 0), (-50, -70), (-20, -110), (-10, -170), (10, -120), (30, -150), (40, -90), (60, 0)]
    p.blob(outer, C["red"], w=2.6, smooth=True)
    p.blob([(-34, 0), (-24, -60), (0, -100), (14, -60), (34, 0)], C["gold"], w=2)
    p.blob([(-14, 0), (-6, -40), (6, -56), (14, 0)], C["gold_l"], w=1.4)


def smoke(p):
    p.reseed("smoke")
    left, right = [], []
    for k in range(9):
        y = -k * 42
        x = 22 * np.sin(k * 0.9)
        w = 14 + k * 7
        left.append((x - w, y)); right.append((x + w, y))
    P = p.blob(left + right[::-1], C["cobalt_l"], w=2.0, op=0.45)
    for k in range(1, 8):
        p.ink([(22 * np.sin(k * 0.9) - 8 - k * 3, -k * 42), (22 * np.sin(k * 0.9) + 8 + k * 3, -k * 42 - 10)], w=1.6, color=C["cream_l"], op=0.5)


def river(p):
    p.reseed("water")
    p.poly([(-1600, 0), (1600, 0), (1600, 1900), (-1600, 1900)], C["cobalt"])
    p.poly([(-1600, 0), (-200, 0), (-1600, 1500)], C["cobalt_d"])          # hard diagonal shade split
    p.poly([(700, 0), (1600, 0), (1600, 900)], C["cobalt_d"])
    # broken wave lines, short ticks (never long hatching)
    for y in range(30, 1900, 38):
        for x in range(-1600, 1600, 90):
            xx = x + p.rng.uniform(-30, 30) + (y % 76) * 0.6
            p.ink([(xx, y), (xx + 22, y - 5), (xx + 44, y)], w=2.0, color=INK, op=0.55, taper=(.4, .4))
    # moon reflection column: salmon/cream dashes under the moon
    for k in range(60):
        y = 20 + k * 26 + p.rng.uniform(-6, 6)
        wdt = 30 + k * 3.0
        x = 260 + p.rng.uniform(-wdt, wdt)
        col = C["cream_l"] if k % 3 else C["skin_l"]
        p.ink([(x - 20, y), (x + 20, y - 3)], w=4.0, color=col, taper=(.4, .4), op=0.9)


def wave_front(p):
    p.reseed("wave_front")
    top = [(-1700, 40)]
    for i, x in enumerate(range(-1700, 1760, 110)):
        top.append((x + 55, -20 if i % 2 else 10))
        top.append((x + 110, 40))
    pts = top + [(1760, 600), (-1700, 600)]
    P = p.blob(pts, C["cobalt"], w=3.6, smooth=True, shades=[([(-1800, 120), (1800, 40), (1800, 700), (-1800, 700)], C["cobalt_d"])])
    # salmon moon-lit crests
    for i, x in enumerate(range(-1700, 1760, 110)):
        if i % 2:
            p.ink([(x + 25, 18), (x + 55, -14), (x + 85, 16)], w=5, color=C["skin_l"], taper=(.4, .4))
    for y in range(80, 600, 40):
        for x in range(-1700, 1700, 80):
            xx = x + p.rng.uniform(-20, 20)
            p.ink([(xx, y), (xx + 18, y - 4), (xx + 36, y)], w=1.8, color=INK, op=0.5, taper=(.4, .4))


# ============================ THRONE ROOM (Agra, day) ============================
def cusped_arch(cx, top, w, h):
    """Mughal multi-foil arch outline points (opening)."""
    pts = [(cx - w / 2, top + h), (cx - w / 2, top + h * 0.38)]
    for k, a in enumerate(np.linspace(np.pi, 2 * np.pi, 7)):
        r = w / 2
        x, y = cx + np.cos(a) * r, top + h * 0.38 + np.sin(a) * r * 0.75
        pts.append((x, y))
        if k < 6:
            a2 = a + np.pi / 12
            pts.append((cx + np.cos(a2) * r * 0.86, top + h * 0.38 + np.sin(a2) * r * 0.66))
    pts[-1] = (cx, top - 30)
    pts += [(cx + w / 2, top + h * 0.38), (cx + w / 2, top + h)]
    return pts


def hall_wall(p):
    p.reseed("wall")
    wall = [(-1500, -1800), (1500, -1800), (1500, 700), (-1500, 700)]
    p.poly(wall, C["cream_d"])
    # masonry: broken course lines
    for y in range(-1760, 700, 64):
        x = -1500 + (y % 128)
        while x < 1500:
            l = p.rng.uniform(80, 170)
            p.ink([(x, y), (x + l, y + p.rng.uniform(-2, 2))], w=1.8, color=FINE, op=0.6, taper=(.2, .2))
            if p.rng.random() < 0.5:
                p.ink([(x + l, y), (x + l, y + 64)], w=1.6, color=FINE, op=0.5, taper=(.2, .2))
            x += l + p.rng.uniform(10, 40)
    for (x, y) in [(-900, -300), (820, 100), (-300, 420), (1100, -900)]:
        p.cracks(x, y, length=110, angle=1.2)
    # arcade of cusped arches with red/gold frames; deep niches in cobalt shadow
    for cx in (-900, -300, 300, 900):
        a = cusped_arch(cx, -1100, 420, 1200)
        frame = np.array(a, float)
        p.reseed(f"arch{cx}")
        p.blob([(cx - 250, -1260), (cx + 250, -1260), (cx + 250, 700), (cx - 250, 700)], C["cream"], w=3,
               shades=[([(cx + 20, -1300), (cx + 300, -1300), (cx + 300, 700), (cx + 200, 700)], C["cream_d"])])
        p.blob(a, C["cobalt"], w=4, smooth=False, shades=[([(cx - 300, -1300), (cx + 40, -1300), (cx - 120, 800), (cx - 300, 800)], C["cobalt_d"])])
        for k in range(0, len(a) - 1, 2):
            p.dots([a[k]], r=4, color=C["gold"], op=1)
        # spandrel scrolls
        for sx in (-1, 1):
            p.scroll(cx + sx * 200, -1160, r=16, color=C["red"], w=2.4, flip=sx)
            p.scroll(cx + sx * 160, -1100, r=10, color=C["gold_d"], w=2.0, flip=-sx)
    # frieze band
    p.blob([(-1500, -1320), (1500, -1320), (1500, -1270), (-1500, -1270)], C["red"], w=3,
           lines=lambda q: [q.medallion(x, -1295, r=14) for x in range(-1450, 1500, 110)])
    # high jali window (the light source), upper left
    p.reseed("window")
    win = cusped_arch(-1200, -1700, 260, 360)
    p.blob(win, C["cream_l"], w=4, smooth=False,
           lines=lambda q: [q.dots([(x, y)], r=4, color=C["gold"], op=0.9) for x in range(-1320, -1080, 22) for y in range(-1700, -1340, 22)])


def light_shaft(p):
    p.poly([(-1330, -1640), (-1070, -1640), (300, 900), (-520, 980)], C["gold_l"], op=0.22)


def floor(p):
    p.reseed("floor")
    p.poly([(-1700, 0), (1700, 0), (1700, 1600), (-1700, 1600)], C["cream_d"])
    for y in range(0, 1600, 90):
        p.ink([(-1700, y), (1700, y)], w=1.8, color=FINE, op=0.5, taper=(0, 0))
    # warm patch where the shaft lands
    p.poly(catmull([(-560, 980), (-200, 860), (320, 900), (200, 1120), (-500, 1160)], closed=True), C["gold_l"], op=0.45)
    # red carpet with medallions + gold border
    carpet = [(-620, 120), (620, 120), (900, 1600), (-900, 1600)]
    p.blob(carpet, C["red"], w=3.6, smooth=False, shades=[([(-1000, 100), (-300, 100), (-700, 1700), (-1000, 1700)], C["red_d"])],
           lines=lambda q: [q.medallion(x * (1 + (y - 120) / 1500 * 0.45), y, r=18 + (y - 120) * 0.02, fill=C["gold"], ring=C["cobalt"])
                            for y in range(200, 1600, 140) for x in range(-480, 520, 160)])
    p.ink([(-590, 150), (-860, 1600)], w=8, color=C["gold"], taper=(0, 0))
    p.ink([(590, 150), (860, 1600)], w=8, color=C["gold"], taper=(0, 0))


def throne_back(p):
    p.reseed("canopy")
    # chhatri canopy on four slim pillars
    for x in (-360, 360):
        p.blob([(x - 18, -620), (x + 18, -620), (x + 22, 160), (x - 22, 160)], C["gold"], w=3.2,
               shades=[([(x, -700), (x + 40, -700), (x + 40, 200), (x, 200)], C["gold_d"])],
               lines=lambda q, x=x: [q.ink([(x - 20, y), (x + 20, y + 14)], w=2, color=FINE) for y in range(-560, 140, 60)])
    dome = [(-420, -620), (-380, -760), (-200, -880), (0, -930), (200, -880), (380, -760), (420, -620)]
    p.blob(dome, C["gold"], w=4, shades=[([(60, -1000), (500, -1000), (500, -600), (180, -600)], C["gold_d"])],
           lines=lambda q: [q.ink([(x, -620), (x * 0.4, -920)], w=2.2, color=FINE) for x in range(-360, 400, 90)])
    p.blob([(-24, -930), (0, -1010), (24, -930)], C["gold"], w=2.4, smooth=False)
    p.blob([(-440, -640), (440, -640), (440, -600), (-440, -600)], C["red"], w=3,
           lines=lambda q: [q.dots([(x, -620)], r=4, color=C["gold"], op=1) for x in range(-420, 440, 30)])
    p.sparkle(150, -820, 16)
    # big red bolster cushion against a gold back panel
    p.blob([(-320, -260), (320, -260), (330, 150), (-330, 150)], C["gold"], w=3.6,
           shades=[([(80, -300), (400, -300), (400, 200), (200, 200)], C["gold_d"])],
           lines=lambda q: [q.scroll(x, y, r=12, color=C["red_d"], flip=1 if (x // 80) % 2 else -1) for x in range(-280, 300, 80) for y in range(-220, 120, 70)])
    p.blob([(-280, -40), (280, -40), (300, 60), (-300, 60)], C["red"], w=3.4,
           shades=[([(-400, 30), (400, 10), (400, 100), (-400, 100)], C["red_d"])],
           lines=lambda q: q.dash_rows([(-280, -40), (280, -40), (300, 60), (-300, 60)], gap=10, dash=5, w=1.4, color=C["gold"], op=0.9))


def throne_front(p):
    p.reseed("takht")
    top = [(-440, 120), (440, 120), (470, 170), (-470, 170)]
    p.blob(top, C["gold_l"], w=3.6, smooth=False)
    panel = [(-470, 170), (470, 170), (450, 420), (-450, 420)]
    p.blob(panel, C["gold"], w=4, smooth=False, shades=[([(150, 150), (500, 150), (500, 440), (60, 440)], C["gold_d"])],
           lines=lambda q: [q.medallion(x, 290, r=34, fill=C["red"], ring=C["gold_l"]) for x in (-300, 0, 300)])
    for x in (-430, 430):
        p.blob([(x - 30, 420), (x + 30, 420), (x + 20, 500), (x - 20, 500)], C["gold_d"], w=3, smooth=False)
    p.sparkle(-310, 270, 14)


def pillar_fg(p):
    p.reseed("pillar")
    p.blob([(-110, -2000), (110, -2000), (120, 1700), (-120, 1700)], C["cream"], w=5,
           shades=[([(10, -2100), (200, -2100), (200, 1800), (-60, 1800)], C["cream_d"])],
           lines=lambda q: [q.ink([(-110, y), (110, y + 8)], w=2.4, color=FINE) for y in range(-1900, 1700, 220)])


def curtain(p):
    p.reseed("curtain")
    pts = [(-160, 0), (160, 0), (200, 900), (60, 1000), (-40, 940), (-180, 1000)]
    p.blob(pts, C["red"], w=4, shades=[([(-300, -10), (-20, -10), (-120, 1100), (-300, 1100)], C["red_d"])],
           lines=lambda q: [q.ink([(x, 20), (x + 10, 940)], w=2.4, color=C["red_d"]) for x in range(-120, 180, 60)])
    p.blob([(-170, -10), (170, -10), (170, 40), (-170, 40)], C["gold"], w=3)


def scribe(p):
    """Thin background courtier: same line, fewer marks."""
    p.reseed("scribe")
    p.blob([(-60, 0), (60, 0), (90, 520), (-90, 520)], C["cobalt"], w=3.4, shades=[([(-120, -10), (0, -10), (-40, 560), (-120, 560)], C["cobalt_d"])])
    p.blob([(-46, -170), (40, -176), (52, -90), (30, -20), (-30, -16), (-52, -90)], C["skin"], w=3.4,
           shades=[([(-80, -200), (-20, -200), (-20, 0), (-80, 0)], C["skin_d"])])
    p.blob([(-60, -160), (-40, -230), (30, -240), (64, -170), (0, -150)], C["cream"], w=3.4)
    p.blob([(-30, -60), (34, -60), (40, 60), (0, 140), (-36, 60)], C["cream"], w=2.6)  # long pale beard
    p.ticks(p.scatter([(-26, -50), (30, -50), (0, 120)], 14), length=10, angle=1.57, w=1.4, color=FINE)
    p.ink([(10, -120), (24, -104), (10, -96)], w=2.6)
    p.ink([(-24, -126), (-8, -126)], w=3.4); p.ink([(18, -128), (32, -128)], w=3.4)


# ============================ props ============================
def coin(p):
    p.reseed("coin")
    p.blob(ellipse_pts(0, 0, 120, 120, n=18, lump=0.03, rng=p.rng), C["red_d"], w=4.4,
           shades=[([(-200, 40), (200, -60), (200, 200), (-200, 200)], "#4f1212")])
    p.blob(ellipse_pts(0, 0, 96, 96, n=16, lump=0.03, rng=p.rng), C["red"], w=2.6,
           shades=[([(-200, 50), (200, -50), (200, 200), (-200, 200)], C["red_d"])])
    # stitched rim
    a = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    p.ticks(np.stack([np.cos(a) * 108, np.sin(a) * 108], 1), length=10, angle=0, spread=0.05, w=2.4, color=C["cream"], op=1)
    # stamped mark: a crescent, a star and squiggle lines (not real script)
    p.ink(arc(-10, -24, 34, 110, 330, 10), w=6, color=C["gold"], taper=(.2, .2))
    p.ink([(20, -40), (28, -22), (46, -20), (32, -8), (38, 10), (20, 0), (4, 10), (10, -8), (-4, -20), (14, -22), (20, -40)], w=3, color=C["gold"])
    for y in (30, 56):
        p.ink([(-56, y), (-30, y - 10), (-6, y + 4), (20, y - 8), (50, y)], w=4, color=C["gold"])
    p.ticks(p.scatter(ellipse_pts(0, 0, 90, 90, n=12), 24), length=5, angle=0.4, w=1.4, color=INK, op=0.6)
    p.sparkle(-56, -64, 16)


def make_sets():
    S = {}
    S["sky"] = Part("sky", (-1400, -2000, 1400, 600), sky_night, scale=1.0)
    S["halo"] = Part("halo", (-200, -1500, 700, -540), moon_halo, scale=1.0, blur=40)
    S["shore"] = Part("shore", (-1600, -420, 1600, 160), far_shore, scale=1.2)
    S["fire"] = Part("fire", (-80, -190, 80, 20), fire)
    S["smoke"] = Part("smoke", (-120, -380, 120, 60), smoke, scale=1.0)
    S["river"] = Part("river", (-1600, 0, 1600, 1900), river, scale=1.0)
    S["wave"] = Part("wave", (-1700, -60, 1760, 600), wave_front, scale=1.5)
    S["wall"] = Part("wall", (-1500, -1800, 1500, 700), hall_wall, scale=1.0)
    S["shaft"] = Part("shaft", (-1400, -1700, 400, 1000), light_shaft, scale=0.5)
    S["floor"] = Part("floor", (-1700, 0, 1700, 1600), floor, scale=1.0)
    S["throne_b"] = Part("throne_b", (-480, -1020, 480, 200), throne_back, scale=1.5)
    S["throne_f"] = Part("throne_f", (-500, 100, 500, 520), throne_front, scale=1.5)
    S["pillar"] = Part("pillar", (-220, -2100, 220, 1800), pillar_fg, scale=0.5, blur=6)
    S["curtain"] = Part("curtain", (-220, -30, 220, 1020), curtain, scale=1.0)
    S["scribe"] = Part("scribe", (-130, -260, 130, 570), scribe, scale=1.5)
    S["coin"] = Part("coin", (-140, -140, 140, 140), coin)
    return S
