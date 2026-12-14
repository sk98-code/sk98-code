"""Shots, camera, finish pass, captions, encode, sound.  python3 film.py [shot_ids...]"""
import os, sys, subprocess, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
from kit import C, INK, Part, place, M_T, M_S, M_R
import cast, sets

W, H, FPS = 1080, 1920, 30
CHUNK = 1.1
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FONT = "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Black.ttf"

# ---------------- build cast + sets once (forked workers share them) ----------------
print("building parts ...", flush=True)
HUM = cast.Rig("hum", cast.humayun_head, cast.humayun_body, cast.humayun_arm, shoulders=((-72, 44), (74, 44)),
               exprs=["neutral", "blink", "shock", "joy", "angry", "gasp", "smug", "sad"])
NIZ = cast.Rig("niz", cast.nizam_head, cast.nizam_body, cast.nizam_arm, shoulders=((-120, 46), (122, 46)),
               head_box=(-170, -320, 170, 100), body_box=(-200, -40, 200, 560), arm_box=(-80, -40, 80, 320),
               exprs=["neutral", "blink", "shock", "joy", "blow", "gasp"])
AMIR = cast.Rig("amir", cast.amir_head, cast.amir_body, None, head_box=(-180, -380, 180, 60),
                body_box=(-300, -40, 300, 620), exprs=["neutral", "blink", "shock", "angry"])
MASHK = {s: Part(f"mashk{s}", (-260, -170, 260, 170), cast.mashk(s)) for s in (0.55, 0.78, 1.0)}
S = sets.make_sets()
print("parts ready", flush=True)


# ---------------- animation helpers ----------------
def snap(keys, t, amp=0.28, tau=0.12, w=28.0):
    """Pose changes snap in one frame and overshoot on a spring."""
    i = max([k for k in range(len(keys)) if keys[k][0] <= t] or [0])
    cur = keys[i][1]
    prev = keys[i - 1][1] if i > 0 else cur
    dt = max(0.0, t - keys[i][0])
    return cur + (cur - prev) * amp * np.exp(-dt / tau) * np.sin(dt * w)


def ease(keys, t):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            u = u * u * (3 - 2 * u)
            return v0 + (v1 - v0) * u
    return keys[-1][1]


def expr_at(keys, t, blink_every=2.1, phase=0.0):
    i = max([k for k in range(len(keys)) if keys[k][0] <= t] or [0])
    e = keys[i][1]
    dt = t - keys[i][0]
    if e in ("neutral", "sad") and ((t + phase) % blink_every) < 0.1:
        e = "blink"
    pulse = 0.05 * np.exp(-dt / 0.08) * np.cos(dt * 30) if i > 0 else 0.0
    return e, pulse


# ---------------- camera ----------------
def cam_M(cam, d, anchor=(0.0, 0.0)):
    cx, cy, z, rot = cam
    ex = anchor[0] + (cx - anchor[0]) * d
    ey = anchor[1] + (cy - anchor[1]) * d
    return M_T(W / 2, H / 2) @ M_R(rot) @ M_S(z ** d if d < 1 else z * (1 + (d - 1) * 0.15)) @ M_T(-ex, -ey)


# ---------------- scene builders ----------------
def river_bg(cv, cam, t, blur=0, fires=True):
    g = lambda part: part.blurred(blur) if blur else part
    place(cv, g(S["sky"]), cam_M(cam, 0.12))
    place(cv, S["halo"], cam_M(cam, 0.12))
    Ms = cam_M(cam, 0.35)
    place(cv, g(S["shore"]), Ms @ M_T(0, -260))
    if fires:
        for i, x in enumerate(range(-1100, 1200, 260)):
            fl = 1 + 0.12 * np.sin(t * 17 + i * 2.1) + 0.08 * np.sin(t * 29 + i)
            place(cv, g(S["fire"]), Ms @ M_T(x + 46, -262 - 30 * np.sin(i)) @ M_S(0.9 * (1 + 0.05 * np.sin(t * 13 + i)), 0.9 * fl))
            if i % 3 == 1:
                rise = (t * 40 + i * 50) % 120
                place(cv, g(S["smoke"]), Ms @ M_T(x + 30 + rise * 0.3, -330 - rise * 0.5) @ M_S(1.0 + rise / 400), alpha=0.8)
        embers(cv, Ms, t)
    place(cv, g(S["river"]), cam_M(cam, 0.7) @ M_T(0, -140))


def embers(cv, Ms, t):
    ov = Image.new("RGBA", cv.size)
    d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(7)
    for k in range(45):
        x0 = rng.uniform(-1200, 1200); sp = rng.uniform(40, 90); ph = rng.uniform(0, 500)
        y = -280 - ((t * sp + ph) % 520)
        x = x0 + 18 * np.sin(t * 2 + k)
        sx, sy, _ = Ms @ np.array([x, y, 1])
        r = 2.5 + (k % 3)
        col = C["gold_l"] if k % 2 else C["red_l"]
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col + "dd")
    cv.alpha_composite(ov)


def bubbles(cv, M, t, x, y, n=8, spread=120):
    ov = Image.new("RGBA", cv.size); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(int(x) & 255)
    for k in range(n):
        ph = rng.uniform(0, 1); sp = rng.uniform(0.6, 1.4)
        u = (t * sp + ph) % 1.0
        bx = x + rng.uniform(-spread, spread) + 10 * np.sin(t * 5 + k)
        by = y - u * 90
        sx, sy, _ = M @ np.array([bx, by, 1])
        r = (5 + 5 * rng.random()) * np.sqrt(abs(np.linalg.det(M[:2, :2])))
        d.ellipse([sx - r, sy - r, sx + r, sy + r], outline=INK + "cc", width=2, fill=C["cobalt_l"] + "aa")
        d.ellipse([sx - r * .4, sy - r * .5, sx - r * .05, sy - r * .15], fill=C["cream_l"] + "ff")
    cv.alpha_composite(ov)


def wave(cv, cam, t, y, d=1.2, s=1.0, x0=0.0):
    place(cv, S["wave"], cam_M(cam, d) @ M_T(x0 + 50 * np.sin(t * 1.7), y + 8 * np.sin(t * 3.1)) @ M_S(s))


def hall_bg(cv, cam, t, blur=0, people=True):
    g = lambda part: part.blurred(blur) if blur else part
    place(cv, g(S["wall"]), cam_M(cam, 0.55) @ M_T(0, -420))
    place(cv, g(S["floor"]), cam_M(cam, 0.85) @ M_T(0, 260))
    if people:
        place(cv, g(S["scribe"]), cam_M(cam, 0.8) @ M_T(-760, -40) @ M_S(1.0, 1 + 0.01 * np.sin(t * 2.4)))
        place(cv, g(S["scribe"]), cam_M(cam, 0.8) @ M_T(800, -30) @ M_S(-0.95, 0.95 + 0.01 * np.sin(t * 2.1 + 1)))
    place(cv, S["shaft"], cam_M(cam, 0.7) @ M_T(0, -200), alpha=0.9)
    place(cv, g(S["throne_b"]), cam_M(cam, 1.0) @ M_T(0, 0))


def hall_fg(cv, cam, t, blur=0):
    g = lambda part: part.blurred(blur) if blur else part
    place(cv, g(S["throne_f"]), cam_M(cam, 1.0) @ M_T(0, 0))
    dust(cv, cam_M(cam, 0.7) @ M_T(0, -200), t)
    place(cv, S["curtain"], cam_M(cam, 1.25) @ M_T(-980, -1200) @ M_R(2.5 * np.sin(t * 1.3)) @ M_S(1.6))
    place(cv, S["pillar"], cam_M(cam, 1.45) @ M_T(1120, -400))


def dust(cv, M, t):
    ov = Image.new("RGBA", cv.size); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(3)
    for k in range(60):
        u = rng.uniform(0, 1); v = rng.uniform(0, 1)
        x = -1330 + u * 1300 + v * 600 + 30 * np.sin(t * 0.7 + k)
        y = -1600 + v * 2400 + ((t * 20 + k * 37) % 120)
        sx, sy, _ = M @ np.array([x, y, 1])
        r = 2 + (k % 3)
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=C["cream_l"] + "bb")
    cv.alpha_composite(ov)


def rig(cv, R, cam, base, pose, d=1.0, blur=0):
    R.draw(cv, cam_M(cam, d) @ M_T(*base), pose, blur=blur)


# ---------------- the shots ----------------
SHOTS = []


def shot(chunks, sfx=(), cap_y=1500, whip_in=True, whip_out=True):
    def deco(fn):
        SHOTS.append(dict(fn=fn, chunks=chunks, dur=len(chunks) * CHUNK, sfx=list(sfx), cap_y=cap_y,
                          whip_in=whip_in, whip_out=whip_out, name=fn.__name__))
        return fn
    return deco


@shot(["एक बादशाह", "डूब रहा है", "गंगा में"], sfx=[(0.0, "hit"), (0.05, "splash"), (1.15, "sting")], whip_in=False)
def s01_drowning(cv, t):
    cam = (ease([(0, 10), (3.3, -10)], t), ease([(0, 150), (3.3, 95)], t), ease([(0, 1.45), (3.3, 1.9)], t), 2 * np.sin(t * 1.4))
    river_bg(cv, cam, t)
    e, pu = expr_at([(0, "gasp"), (0.45, "shock"), (1.1, "gasp"), (1.7, "shock"), (2.35, "gasp"), (2.9, "shock")], t)
    bob = 22 * np.sin(t * 4.2)
    rig(cv, HUM, cam, (-10, 250 + bob), dict(expr=e, pulse=pu, head_rot=9 * np.sin(t * 3.3), rot=4 * np.sin(t * 2.2),
                                              arm_b=150 + 22 * np.sin(t * 9), arm_f=-150 + 25 * np.sin(t * 8 + 1),
                                              breath=0.01 * np.sin(t * 6)))
    bubbles(cv, cam_M(cam, 1), t, -10, 370, n=10)
    wave(cv, cam, t, 385)


@shot(["1539, चौसा", "शेरशाह से हार", "भागा हुमायूँ"], sfx=[(0.3, "rumble"), (2.2, "hit")])
def s02_wide_camp(cv, t):
    cam = (ease([(0, -160), (3.3, 140)], t), ease([(0, -300), (3.3, -230)], t), ease([(0, 0.66), (3.3, 0.74)], t), ease([(0, -2), (3.3, 2)], t))
    river_bg(cv, cam, t)
    e, pu = expr_at([(0, "shock"), (0.8, "gasp"), (1.6, "shock"), (2.4, "sad")], t)
    rig(cv, HUM, cam, (120, 140 + 10 * np.sin(t * 4)), dict(expr=e, s=0.42, arm_b=140 + 25 * np.sin(t * 8), arm_f=-145 + 25 * np.sin(t * 7 + 1), rot=5 * np.sin(t * 2.5)))
    bubbles(cv, cam_M(cam, 1), t, 120, 200, n=6, spread=60)
    place(cv, S["wave"], cam_M(cam, 1.0) @ M_T(120 + 40 * np.sin(t * 1.7), 196) @ M_S(0.9, 0.45))


@shot(["घोड़ा बह गया", "साँसें टूट रहीं"], sfx=[(0.0, "splash"), (1.1, "sting")], cap_y=1560)
def s03_face(cv, t):
    z = snap([(0, 2.4), (1.1, 2.85)], t, amp=0.2)
    cam = (30, ease([(0, 120), (2.2, 170)], t), z, ease([(0, 3), (2.2, -3)], t))
    river_bg(cv, cam, t, blur=7)
    e, pu = expr_at([(0, "sad"), (0.4, "gasp"), (0.85, "blink"), (1.1, "shock"), (1.6, "gasp"), (1.95, "sad")], t)
    sink = ease([(0, 0), (2.2, 55)], t)
    rig(cv, HUM, cam, (0, 300 + sink + 10 * np.sin(t * 4)), dict(expr=e, pulse=pu, head_rot=-10 + 8 * np.sin(t * 2.6), arm_b=150, arm_f=-150 + 20 * np.sin(t * 6)))
    bubbles(cv, cam_M(cam, 1), t, 20, 420, n=10, spread=90)
    wave(cv, cam, t, 425)


@shot(["तभी आया", "एक भिश्ती", "निज़ाम"], sfx=[(0.0, "whoosh"), (1.1, "chime"), (2.2, "hit")])
def s04_nizam_arrives(cv, t):
    cam = (ease([(0, 160), (3.3, 40)], t), 110, snap([(0, 1.2), (2.2, 1.38)], t), 1.5 * np.sin(t))
    river_bg(cv, cam, t)
    he, hp = expr_at([(0, "gasp"), (1.0, "shock"), (2.3, "joy"), (2.9, "neutral")], t)
    rig(cv, HUM, cam, (-280, 270 + 14 * np.sin(t * 4)), dict(expr=he, pulse=hp, s=0.9, arm_b=snap([(0, 150), (1.0, 120)], t),
                                                            arm_f=snap([(0, -150), (1.0, -95)], t), head_rot=snap([(0, -6), (1.0, 6)], t)))
    nx = ease([(0, 760), (0.9, 260)], t)
    ne, npu = expr_at([(0, "joy"), (0.95, "blink"), (1.1, "joy"), (1.9, "neutral"), (2.3, "joy")], t)
    place(cv, MASHK[0.55], cam_M(cam, 1) @ M_T(nx + 120, 430 + 8 * np.sin(t * 3)) @ M_R(10))
    rig(cv, NIZ, cam, (nx, 300 + 16 * np.sin(t * 4.5 + 1)), dict(expr=ne, pulse=npu, flip=-1, s=0.95, arm_f=-150 + 25 * np.sin(t * 11), arm_b=40,
                                                                  head_rot=6 * np.sin(t * 5)))
    wave(cv, cam, t, 420)


@shot(["उसने मशक में", "हवा भरी"], sfx=[(0.25, "puff"), (0.85, "puff"), (1.45, "puff"), (1.6, "chime")], cap_y=1580)
def s05_mashk(cv, t):
    cam = (40, ease([(0, 170), (2.2, 140)], t), ease([(0, 1.6), (2.2, 1.85)], t), -2 + 3 * np.sin(t * 2))
    river_bg(cv, cam, t, blur=8)
    stage = 0.55 if t < 0.25 else (0.78 if t < 1.45 else 1.0)
    puff = snap([(0, 0.0), (0.25, 0.0001), (0.85, 0.0002), (1.45, 0.0003)], t)
    k = sum(np.exp(-max(0, t - tt) / 0.1) * np.sin(max(0, t - tt) * 30) * (t >= tt) for tt in (0.25, 0.85, 1.45)) * 0.06
    ne, npu = expr_at([(0, "blow"), (0.5, "blink"), (0.65, "blow"), (1.2, "gasp"), (1.4, "blow"), (1.75, "joy")], t)
    rig(cv, NIZ, cam, (250, 190 + 8 * np.sin(t * 3)), dict(expr=ne, pulse=npu, flip=-1, s=1.15, arm_b=60, arm_f=-40, head_rot=-6))
    place(cv, MASHK[stage], cam_M(cam, 1) @ M_T(-120, 330) @ M_R(-8) @ M_S(1.15 * (1 + k)))
    bubbles(cv, cam_M(cam, 1), t, -100, 470, n=12, spread=200)
    wave(cv, cam, t, 470)


@shot(["और बादशाह को", "पार लगा दिया"], sfx=[(0.0, "whoosh"), (1.2, "splash")])
def s06_crossing(cv, t):
    cam = (ease([(0, 140), (2.2, -120)], t), -180, ease([(0, 0.78), (2.2, 0.86)], t), ease([(0, 3), (2.2, -2)], t))
    river_bg(cv, cam, t)
    gx = ease([(0, 260), (2.2, -170)], t)
    he, hp = expr_at([(0, "gasp"), (0.7, "sad"), (1.4, "blink"), (1.55, "joy")], t)
    ne, npu = expr_at([(0, "joy"), (0.9, "blink"), (1.05, "joy")], t)
    rig(cv, HUM, cam, (gx - 110, 180 + 8 * np.sin(t * 4)), dict(expr=he, pulse=hp, s=0.5, arm_b=-50, arm_f=-70, rot=-12))
    place(cv, MASHK[1.0], cam_M(cam, 1) @ M_T(gx, 260 + 6 * np.sin(t * 3)) @ M_S(0.6) @ M_R(4 * np.sin(t * 3)))
    rig(cv, NIZ, cam, (gx + 130, 200 + 10 * np.sin(t * 5)), dict(expr=ne, pulse=npu, s=0.5, flip=1, arm_f=-120 + 40 * np.sin(t * 9), arm_b=120 + 40 * np.sin(t * 9 + 3), rot=8))
    bubbles(cv, cam_M(cam, 1), t, gx + 200, 290, n=8, spread=60)
    place(cv, S["wave"], cam_M(cam, 1.0) @ M_T(gx + 40 * np.sin(t * 1.7), 296) @ M_S(1.0, 0.6))


@shot(["हुमायूँ ने", "वादा किया"], sfx=[(0.5, "chime")])
def s07_promise(cv, t):
    cam = (ease([(0, -20), (2.2, 30)], t), 120, ease([(0, 1.35), (2.2, 1.55)], t), -1.5 + 2 * np.sin(t))
    river_bg(cv, cam, t)
    he, hp = expr_at([(0, "neutral"), (0.5, "joy"), (1.2, "smug"), (1.7, "joy")], t)
    rig(cv, HUM, cam, (-200, 250 + 10 * np.sin(t * 4)), dict(expr=he, pulse=hp, s=1.0, arm_f=snap([(0, -40), (0.5, -118)], t), arm_b=20,
                                                            head_rot=snap([(0, 0), (0.5, -8)], t)))
    ne, npu = expr_at([(0, "neutral"), (0.7, "shock"), (1.5, "joy")], t)
    rig(cv, NIZ, cam, (240, 290 + 12 * np.sin(t * 4.5)), dict(expr=ne, pulse=npu, flip=-1, s=0.9, arm_f=snap([(0, -30), (0.7, -120), (1.5, -60)], t), arm_b=30,
                                                             rot=snap([(0, 0), (0.7, 8), (1.5, 0)], t)))
    wave(cv, cam, t, 410)


@shot(["आगरा लौटकर", "भिश्ती को", "तख़्त पर बिठाया"], sfx=[(0.0, "whoosh"), (0.2, "chime"), (2.2, "hit")])
def s08_throne(cv, t):
    cam = (ease([(0, -80), (3.3, 30)], t), ease([(0, -260), (3.3, -200)], t), ease([(0, 0.62), (3.3, 0.8)], t), ease([(0, -2), (3.3, 1)], t))
    hall_bg(cv, cam, t)
    ae, ap = expr_at([(0, "neutral"), (2.2, "shock"), (2.9, "angry")], t, phase=0.7)
    AMIR.draw(cv, cam_M(cam, 1) @ M_T(620, -60), dict(expr=ae, pulse=ap, s=0.95, rot=snap([(0, 0), (2.2, -6)], t), breath=0.01 * np.sin(t * 2.5)))
    he, hp = expr_at([(0, "smug"), (1.1, "joy"), (2.0, "neutral")], t)
    rig(cv, HUM, cam, (-560, -170), dict(expr=he, pulse=hp, s=0.95, arm_f=snap([(0, 10), (1.1, -100)], t), arm_b=8, breath=0.008 * np.sin(t * 2)))
    ne, npu = expr_at([(0, "shock"), (0.9, "joy"), (1.7, "blink"), (1.85, "joy")], t)
    rig(cv, NIZ, cam, (0, -40), dict(expr=ne, pulse=npu, s=1.0, arm_f=snap([(0, -20), (1.1, -150)], t) + 8 * np.sin(t * 9) * (t > 1.1),
                                     arm_b=snap([(0, 20), (1.1, 140)], t), breath=0.012 * np.sin(t * 2.6)))
    hall_fg(cv, cam, t)


@shot(["पूरा दरबार", "सन्न रह गया"], sfx=[(0.2, "sting"), (1.2, "hit")], cap_y=1580)
def s09_amir(cv, t):
    z = snap([(0, 1.9), (0.2, 2.25)], t, amp=0.25)
    cam = (580, -150, z, 2 * np.sin(t * 1.5))
    hall_bg(cv, cam, t, blur=8, people=True)
    ae, ap = expr_at([(0, "neutral"), (0.2, "shock"), (1.15, "angry"), (1.7, "shock")], t)
    AMIR.draw(cv, cam_M(cam, 1) @ M_T(620, -60), dict(expr=ae, pulse=ap, s=0.95, rot=snap([(0, 0), (0.2, -7), (1.15, 4), (1.7, -6)], t),
                                                       breath=0.02 * np.sin(t * 9) * (t > 1.15)))


@shot(["आधे दिन का", "बादशाह!"], sfx=[(0.1, "chime"), (1.1, "chuckle")], cap_y=1560)
def s10_smug(cv, t):
    cam = (ease([(0, -30), (2.2, 20)], t), -170, ease([(0, 1.75), (2.2, 2.05)], t), ease([(0, 3), (2.2, -2)], t))
    hall_bg(cv, cam, t, blur=7)
    ne, npu = expr_at([(0, "joy"), (0.5, "blink"), (0.62, "joy"), (1.1, "neutral"), (1.5, "joy")], t)
    chuckle = 6 * np.sin(t * 22) * (t > 1.1)
    rig(cv, NIZ, cam, (0, -40 + chuckle), dict(expr=ne, pulse=npu, s=1.0, head_rot=-9 + 3 * np.sin(t * 4), arm_f=-60, arm_b=60, breath=0.01 * np.sin(t * 3)))
    hall_fg(cv, cam, t, blur=5)


@shot(["कहते हैं उसने", "चमड़े के", "सिक्के चलवाए"], sfx=[(0.3, "coin"), (1.2, "coin"), (2.2, "chime"), (2.6, "coin")], cap_y=1560)
def s11_coins(cv, t):
    cam = (0, -180, ease([(0, 1.0), (3.3, 1.15)], t), 1.5 * np.sin(t))
    hall_bg(cv, cam, t, blur=10)
    M = cam_M(cam, 1)
    rng = np.random.default_rng(11)
    for k in range(10):
        x = rng.uniform(-480, 480); sp = rng.uniform(380, 620); ph = rng.uniform(0, 3)
        y = -1100 + ((t + ph) * sp) % 1700
        spin = np.cos(t * rng.uniform(5, 9) + k)
        place(cv, S["coin"], M @ M_T(x, y) @ M_R(rng.uniform(-30, 30)) @ M_S(0.55 * max(0.08, abs(spin)), 0.55))
    spin = ease([(0, 8.0), (1.8, 0.0)], t)
    s = snap([(0, 1.0), (2.2, 1.25)], t)
    place(cv, S["coin"], M @ M_T(0, -200 + 10 * np.sin(t * 2)) @ M_S(1.5 * s * max(0.06, abs(np.cos(spin * np.pi))), 1.5 * s))


@shot(["एहसान", "बादशाह भी", "नहीं भूलते"], sfx=[(0.0, "whoosh"), (1.1, "chime"), (3.0, "hit")], whip_out=False)
def s12_finale(cv, t):
    cam = (ease([(0, -150), (3.3, -60)], t), ease([(0, -200), (3.3, -230)], t), ease([(0, 1.05), (3.3, 0.78)], t), ease([(0, 3), (3.3, -2)], t))
    hall_bg(cv, cam, t)
    AMIR.draw(cv, cam_M(cam, 1) @ M_T(620, -60), dict(expr=expr_at([(0, "angry"), (1.6, "neutral")], t, phase=1.3)[0], s=0.95,
                                                       rot=3 * np.sin(t * 6) * (t < 1.6)))
    ne, npu = expr_at([(0, "joy"), (0.7, "blink"), (0.85, "joy"), (2.2, "neutral"), (2.5, "joy")], t)
    rig(cv, NIZ, cam, (0, -40), dict(expr=ne, pulse=npu, s=1.0, arm_f=-150 + 10 * np.sin(t * 8), arm_b=60, breath=0.012 * np.sin(t * 2.6)))
    he, hp = expr_at([(0, "joy"), (1.1, "smug"), (2.2, "joy")], t)
    rig(cv, HUM, cam, (-400, -150), dict(expr=he, pulse=hp, s=1.0, arm_f=snap([(0, -20), (1.1, -75)], t), arm_b=10, head_rot=snap([(0, 0), (1.1, 6)], t)))
    hall_fg(cv, cam, t)


# ---------------- old-cartoon finish ----------------
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGN = (1 - 0.32 * (((_xx - W / 2) / (W / 2)) ** 2 + ((_yy - H / 2) / (H / 2)) ** 2) ** 1.4).clip(0.55, 1)[..., None]
_rng = np.random.default_rng(5)
MOTTLE = [np.asarray(Image.fromarray((_rng.random((24, 14)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255 - 0.5 for _ in range(4)]
BROWN = np.array([44, 22, 14], np.float32) / 255


def finish(img, t, seed):
    im = img.filter(ImageFilter.GaussianBlur(0.7))
    im = im.filter(ImageFilter.UnsharpMask(radius=5, percent=60, threshold=0))
    y, cb, cr = im.convert("YCbCr").split()
    cb = ImageChops.offset(cb.filter(ImageFilter.GaussianBlur(2.2)), 2, 0)
    cr = ImageChops.offset(cr.filter(ImageFilter.GaussianBlur(2.2)), -2, 1)
    im = Image.merge("YCbCr", (y, cb, cr)).convert("RGB")
    a = np.asarray(im, np.float32) / 255
    ph = t * 0.6
    i0 = int(ph) % 4; f = ph - int(ph)
    mot = MOTTLE[i0] * (1 - f) + MOTTLE[(i0 + 1) % 4] * f
    a = a * (1 + 0.045 * mot[..., None])
    small = Image.fromarray((np.clip(a.mean(2) - 0.72, 0, 1) * 255 * 3).clip(0, 255).astype(np.uint8)).resize((W // 6, H // 6), Image.BILINEAR)
    bloom = np.asarray(small.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255
    a = a + bloom * np.array([0.20, 0.16, 0.10], np.float32)
    a = a * np.array([1.03, 1.0, 0.93], np.float32)
    a = BROWN * 0.085 + a * (1 - 0.085)
    a = a * VIGN
    g = np.random.default_rng(seed).normal(0, 0.016, (H, W)).astype(np.float32)
    a = a + g[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def zoom_blur(img, k):
    if k <= 0.01:
        return img
    acc = np.asarray(img, np.float32).copy()
    n = 5
    for i in range(1, n + 1):
        s = 1 + 0.05 * k * i
        im = img.resize((int(W * s), int(H * s)), Image.BILINEAR)
        x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
        acc += np.asarray(im.crop((x0, y0, x0 + W, y0 + H)), np.float32)
    return Image.fromarray((acc / (n + 1)).astype(np.uint8))


_font = ImageFont.truetype(FONT, 104, layout_engine=ImageFont.Layout.RAQM)


def caption(img, text, alpha, y):
    ov = Image.new("RGBA", img.size)
    d = ImageDraw.Draw(ov)
    bb = d.textbbox((0, 0), text, font=_font, stroke_width=11)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W - tw) / 2 - bb[0]; yy = y - th / 2 - bb[1]
    d.text((x + 5, yy + 7), text, font=_font, fill=(23, 11, 8, int(200 * alpha)), stroke_width=11, stroke_fill=(23, 11, 8, int(200 * alpha)))
    d.text((x, yy), text, font=_font, fill=(255, 226, 26, int(255 * alpha)), stroke_width=11, stroke_fill=(23, 11, 8, int(255 * alpha)))
    out = img.convert("RGBA"); out.alpha_composite(ov)
    return out.convert("RGB")


def render_frame(sh, fi):
    n = int(round(sh["dur"] * FPS))
    t = fi / FPS
    cv = Image.new("RGBA", (W, H), C["night"])
    # whip: zoom-whip of ~5 frames at both ends, inside the shot files
    kin = max(0.0, (5 - fi) / 5) if sh["whip_in"] else 0.0
    kout = max(0.0, (fi - (n - 6)) / 5) if sh["whip_out"] else 0.0
    sh["fn"](cv, t)
    img = cv.convert("RGB")
    k = max(kin, kout)
    if k > 0:
        s = 1 + (0.35 * kout ** 2) - 0.0 * kin + 0.25 * kin ** 2
        im = img.resize((int(W * s), int(H * s)), Image.BILINEAR)
        x0 = (im.width - W) // 2; y0 = (im.height - H) // 2
        img = zoom_blur(im.crop((x0, y0, x0 + W, y0 + H)), 2.5 * k)
    img = finish(img, t + sh["t0"], seed=fi * 977 + int(sh["t0"] * 100))
    ci = min(int(t / CHUNK), len(sh["chunks"]) - 1)
    cf = fi - int(round(ci * CHUNK * FPS))
    img = caption(img, sh["chunks"][ci], 0.45 if cf < 3 else 1.0, sh["cap_y"])
    return img


def render_shot(idx):
    sh = SHOTS[idx]
    n = int(round(sh["dur"] * FPS))
    path = os.path.join(OUT, f"shot_{idx:02d}.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    t0 = time.time()
    for fi in range(n):
        img = render_frame(sh, fi)
        if fi == n // 2:
            img.save(os.path.join(OUT, f"still_{idx:02d}.png"))
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    print(f"shot {idx:02d} {sh['name']}: {n} frames in {time.time() - t0:.0f}s", flush=True)
    return path


t_acc = 0.0
for sh in SHOTS:
    sh["t0"] = t_acc
    t_acc += sh["dur"]
TOTAL = t_acc

if __name__ == "__main__":
    from multiprocessing import Pool
    ids = [int(a) for a in sys.argv[1:]] or list(range(len(SHOTS)))
    with Pool(4) as pool:
        pool.map(render_shot, ids, chunksize=1)
