"""Hand-inked cartoon kit: ink strokes, textures, SVG parts, raster compositing."""
import hashlib, os, subprocess
import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
os.makedirs(CACHE, exist_ok=True)

# ---------------- locked palette (Chausa / Agra, 1539) ----------------
INK = "#170b08"
FINE = "#4d140a"
C = dict(
    cobalt="#3352b8", cobalt_d="#1f2f79", cobalt_l="#7393e6",
    skin="#f0846a", skin_d="#c45b4d", skin_l="#ffb7a0",
    cream="#f4e5c3", cream_d="#b5aed2", cream_l="#fff7e2",
    gold="#e3a838", gold_d="#a66d22", gold_l="#ffe189",
    red="#b8312a", red_d="#771b1a", red_l="#e2604c",
    lilac="#ddd3f0", mouth="#3a0c0a", night="#16214f",
)


# ---------------- geometry ----------------
def catmull(pts, closed=False, step=5.0):
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    if len(P) == 2:
        n = max(2, int(np.hypot(*(P[1] - P[0])) / step))
        return np.linspace(P[0], P[1], n)
    if closed:
        Q = np.vstack([P[-1], P, P[0], P[1]])
    else:
        Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(Q) - 2):
        p0, p1, p2, p3 = Q[i - 1], Q[i], Q[i + 1], Q[i + 2]
        n = max(1, int(np.hypot(*(p2 - p1)) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                          + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out = np.vstack(out)
    if not closed:
        out = np.vstack([out, Q[-2]])
    return out


def pd(P, close=True):
    s = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in P)
    return s + (" Z" if close else "")


def ellipse_pts(cx, cy, rx, ry, n=14, rot=0.0, lump=0.0, rng=None):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.ones(n)
    if lump and rng is not None:
        r = 1 + rng.uniform(-lump, lump, n)
    x, y = np.cos(a) * rx * r, np.sin(a) * ry * r
    c, s = np.cos(rot), np.sin(rot)
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], 1)


def inside(poly, pts):
    poly = np.asarray(poly)
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), bool)
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]; xj, yj = poly[j]
        cond = ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi)
        res ^= cond
        j = i
    return res


def arc(cx, cy, r, a0, a1, n=8, ry=None):
    a = np.radians(np.linspace(a0, a1, n))
    return np.stack([cx + np.cos(a) * r, cy + np.sin(a) * (ry or r)], 1)


# ---------------- the pen ----------------
class Pen:
    def __init__(self, name):
        self.name = name
        self.reseed(name)
        self.els, self.defs = [], []
        self._cid = 0

    def reseed(self, key):
        """Fixed seed per body part so it redraws identically every frame."""
        self.rng = np.random.default_rng(int(hashlib.md5((self.name + "|" + key).encode()).hexdigest()[:8], 16))

    def raw(self, s):
        self.els.append(s)

    def poly(self, P, fill, op=1.0, extra=""):
        o = f' fill-opacity="{op:.2f}"' if op < 1 else ""
        self.els.append(f'<path d="{pd(P)}" fill="{fill}"{o} {extra}/>')

    # variable width dip-pen stroke -> filled polygon (never SVG stroke)
    def ink(self, pts, w=4.0, taper=(0.3, 0.3), wob=0.5, color=INK, op=1.0, press=0.35):
        P = catmull(pts, step=3.0)
        if len(P) < 2:
            return
        seg = np.hypot(*np.diff(P, axis=0).T)
        L = np.concatenate([[0], np.cumsum(seg)])
        tot = L[-1]
        if tot < 0.8:
            return
        t = L / tot
        tang = np.gradient(P, axis=0)
        tang /= np.maximum(np.hypot(*tang.T), 1e-6)[:, None]
        nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
        ph = self.rng.uniform(0, 6.283, 3)
        swell = 1 + press * (0.6 * np.sin(t * np.pi + ph[0]) + 0.4 * np.sin(L / 21 + ph[1]))
        ta, tb = taper
        ea = np.clip(t / ta, 0, 1) if ta > 0 else np.ones_like(t)
        eb = np.clip((1 - t) / tb, 0, 1) if tb > 0 else np.ones_like(t)
        env = np.minimum(ea, eb) ** 0.55
        width = np.maximum(w * swell * env, 0.3)
        wobble = wob * (np.sin(L / 17 + ph[2]) + 0.5 * np.sin(L / 6.7 + ph[1]))
        left = P + nrm * (width / 2 + wobble)[:, None]
        right = P - nrm * (width / 2 - wobble)[:, None]
        self.poly(np.vstack([left, right[::-1]]), color, op)

    def fine(self, pts, w=2.0, **k):
        k.setdefault("taper", (0.4, 0.4))
        self.ink(pts, w=w, color=FINE, op=0.75, **k)

    def clip_open(self, P):
        self._cid += 1
        cid = f"k{abs(hash(self.name)) % 99999}_{self._cid}"
        self.defs.append(f'<clipPath id="{cid}"><path d="{pd(P)}"/></clipPath>')
        self.els.append(f'<g clip-path="url(#{cid})">')

    def clip_close(self):
        self.els.append("</g>")

    def outline(self, P, w=3.8, color=INK, breaks=2, op=1.0):
        n = len(P)
        if n < 4:
            return
        start = int(self.rng.integers(0, n))
        Q = np.roll(P, -start, axis=0)
        Q = np.vstack([Q, Q[:3]])
        cuts = np.linspace(0, len(Q) - 1, breaks + 1).astype(int)
        for a, b in zip(cuts[:-1], cuts[1:]):
            seg = Q[max(0, a - 2):min(len(Q), b + 2)]
            self.ink(seg, w=w, taper=(0.12, 0.12), color=color, op=op)

    def blob(self, pts, fill, w=3.8, jit=0.45, shades=(), lines=None, outline=True, smooth=True, op=1.0):
        """Flat filled shape, hand-cut edge, hard-edged shade polys clipped inside, inked outline."""
        P = catmull(pts, closed=True, step=4.0) if smooth else np.asarray(pts, float)
        P = P + self.rng.normal(0, jit, P.shape)
        self.poly(P, fill, op)
        if shades or lines:
            self.clip_open(P)
            for sp, col in shades:
                self.poly(np.asarray(sp, float), col)
            if lines:
                lines(self)
            self.clip_close()
        if outline and w > 0:
            self.outline(P, w=w)
        return P

    # ---- texture kit ----
    def ticks(self, centers, length=6, angle=0.0, spread=0.5, w=2.0, color=FINE, op=0.8):
        for (x, y) in centers:
            a = angle + self.rng.normal(0, spread)
            l = length * self.rng.uniform(0.6, 1.2)
            dx, dy = np.cos(a) * l / 2, np.sin(a) * l / 2
            self.ink([(x - dx, y - dy), (x + dx, y + dy)], w=w, taper=(0.5, 0.5), wob=0.1, color=color, op=op)

    def dots(self, centers, r=1.2, color=FINE, op=0.7):
        for (x, y) in centers:
            rr = r * self.rng.uniform(0.7, 1.3)
            self.els.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rr:.2f}" fill="{color}" fill-opacity="{op}"/>')

    def scatter(self, poly, n, margin=0):
        poly = np.asarray(poly, float)
        x0, y0 = poly.min(0) + margin; x1, y1 = poly.max(0) - margin
        pts = np.stack([self.rng.uniform(x0, x1, n * 4), self.rng.uniform(y0, y1, n * 4)], 1)
        pts = pts[inside(poly, pts)]
        return pts[:n]

    def dash_rows(self, poly, gap=9, dash=6, angle=0.0, w=1.8, color=FINE, op=0.75, jitter=2.0):
        poly = np.asarray(poly, float)
        x0, y0 = poly.min(0); x1, y1 = poly.max(0)
        pts = []
        row = 0
        for y in np.arange(y0 + gap / 2, y1, gap):
            off = (row % 2) * dash
            for x in np.arange(x0 + off, x1, dash * 2.2):
                pts.append((x + self.rng.normal(0, jitter), y + self.rng.normal(0, jitter * 0.5)))
            row += 1
        pts = np.array(pts) if pts else np.zeros((0, 2))
        if len(pts):
            pts = pts[inside(poly, pts)]
        self.ticks(pts, length=dash, angle=angle, spread=0.25, w=w, color=color, op=op)

    def fur(self, poly, n=40, length=9, angle=1.57, w=1.8, color=INK, op=0.9):
        self.ticks(self.scatter(poly, n), length=length, angle=angle, spread=0.6, w=w, color=color, op=op)

    def cracks(self, x, y, length=60, angle=1.2, depth=2, w=1.8):
        pts = [(x, y)]
        a = angle
        for _ in range(5):
            a += self.rng.normal(0, 0.5)
            x += np.cos(a) * length / 5; y += np.sin(a) * length / 5
            pts.append((x, y))
        self.ink(pts, w=w, taper=(0.1, 0.6), color=FINE, op=0.85)
        if depth > 0:
            k = int(self.rng.integers(1, len(pts) - 1))
            self.cracks(*pts[k], length=length * 0.5, angle=a + self.rng.choice([-0.9, 0.9]), depth=depth - 1, w=w * 0.8)

    def scroll(self, x, y, r=7, color=None, w=1.8, flip=1):
        """Brocade scroll: little spiral with a leaf tick."""
        a = np.linspace(0, 4.2, 12) * flip
        rr = r * np.linspace(1, 0.25, 12)
        pts = np.stack([x + np.cos(a) * rr, y + np.sin(a) * rr], 1)
        self.ink(pts, w=w, taper=(0.1, 0.6), color=color or FINE, op=0.9)
        self.ink([(x + r * flip, y), (x + r * 1.9 * flip, y - r * 0.8)], w=w, taper=(0.2, 0.7), color=color or FINE)

    def medallion(self, x, y, r=18, fill=None, ring=None):
        fill = fill or C["gold"]
        self.blob(ellipse_pts(x, y, r, r * 0.8, n=10, lump=0.05, rng=self.rng), fill, w=2.2)
        self.blob(ellipse_pts(x, y, r * 0.45, r * 0.35, n=8), ring or C["red"], w=1.6)
        for k in range(8):
            a = k * np.pi / 4
            self.dots([(x + np.cos(a) * r * 0.75, y + np.sin(a) * r * 0.6)], r=1.6, color=INK, op=0.8)

    def sparkle(self, x, y, s=14):
        for a in (0, np.pi / 2):
            self.ink([(x - np.cos(a) * s, y - np.sin(a) * s), (x + np.cos(a) * s, y + np.sin(a) * s)],
                     w=3.2, taper=(0.5, 0.5), color=C["cream_l"], wob=0)
        self.ink([(x - s * .45, y - s * .45), (x + s * .45, y + s * .45)], w=2, taper=(.5, .5), color=C["cream_l"], wob=0)
        self.ink([(x - s * .45, y + s * .45), (x + s * .45, y - s * .45)], w=2, taper=(.5, .5), color=C["cream_l"], wob=0)

    def svg(self, box):
        x0, y0, x1, y1 = box
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{x1 - x0}" height="{y1 - y0}" '
                f'viewBox="{x0} {y0} {x1 - x0} {y1 - y0}"><defs>{"".join(self.defs)}</defs>{"".join(self.els)}</svg>')


# ---------------- figure-level helpers ----------------
def hand(p, x, y, ang=0.0, s=1.0, tone="lit", pose="open", ring=False, key="hand"):
    """Hand whose wrist is at (x,y) and fingers point along angle ang (0 = down)."""
    p.reseed(key)
    fill = C["skin"] if tone == "lit" else C["skin_d"]
    crease = FINE
    ca, sa = np.cos(ang), np.sin(ang)

    def T(pts):
        pts = np.asarray(pts, float) * s
        return np.stack([x + pts[:, 0] * ca - pts[:, 1] * sa, y + pts[:, 0] * sa + pts[:, 1] * ca], 1)

    palm = [(-17, 0), (17, 0), (22, 18), (20, 36), (-20, 36), (-22, 16)]
    p.blob(T(palm), fill, w=3)
    if pose == "fist":
        for i, fx in enumerate((-15, -5, 5, 15)):
            k = T(ellipse_pts(fx, 40, 6.5, 8, n=8))
            p.blob(k, fill, w=2.4)
            p.ticks(T([(fx, 44)]), length=4, angle=ang, spread=0.2, w=1.4, color=crease)
        p.blob(T([(-22, 14), (-30, 26), (-24, 36), (-14, 30)]), fill, w=2.4)
        p.ink(T([(-26, 33), (-19, 35)]), w=2.5, color=INK, taper=(.3, .3))
        return
    spread = [-0.18, -0.06, 0.06, 0.2] if pose == "open" else [0, 0, 0, 0]
    lens = [26, 32, 31, 24]
    for i, fx in enumerate((-14, -4.5, 5, 14)):
        L = lens[i]
        a = spread[i]
        base = np.array([fx, 34])
        tip = base + np.array([np.sin(a) * L, np.cos(a) * L])
        mid = (base + tip) / 2 + np.array([1.2, 0])
        # padded finger capsule
        d = (tip - base) / np.hypot(*(tip - base)); n = np.array([-d[1], d[0]])
        wdt = 4.6
        pts = [base + n * wdt, mid + n * (wdt + 0.6), tip + n * (wdt - 1) - d * 1, tip + d * 3.5,
               tip - n * (wdt - 1) - d * 1, mid - n * (wdt + 0.6), base - n * wdt]
        p.blob(T(pts), fill, w=2.4)
        # knuckle creases + short dark nail that stops at the fingertip
        for f in (0.38, 0.68):
            c = base + (tip - base) * f
            p.ink(T([c - n * 2.6, c + n * 2.2]), w=1.3, color=crease, op=0.8, taper=(.4, .4))
        nb = tip - d * 4.5
        p.blob(T([nb + n * 2.6, tip + n * 2.2 + d * 0.5, tip - n * 2.2 + d * 0.5, nb - n * 2.6]), C["skin_d"], w=1.2, jit=0.1)
        p.ink(T([nb + n * 2.8, nb - n * 2.8]), w=1.6, color=INK, taper=(.3, .3))
        if ring and i == 2:
            rc = base + (tip - base) * 0.3
            p.blob(T([rc + n * 6 - d * 2.5, rc + n * 6 + d * 2.5, rc - n * 6 + d * 2.5, rc - n * 6 - d * 2.5]), C["gold"], w=1.4, jit=0.1)
    # thumb
    p.blob(T([(-19, 8), (-31, 18), (-36, 30), (-32, 34), (-24, 28), (-16, 20)]), fill, w=2.6)
    p.ink(T([(-33, 31), (-30, 34)]), w=2.0, color=INK)
    # knuckle bumps
    p.ink(T([(-17, 30), (-11, 28), (-5, 31), (1, 28), (7, 31), (13, 28), (19, 30)]), w=1.4, color=crease, op=0.7, taper=(.2, .2))


def eye(p, cx, cy, r, state="normal", look=(0.15, 0.0), side=1, lid=0.42, key="eye"):
    p.reseed(key + state)
    if state == "shock":
        P = p.blob(ellipse_pts(cx, cy - r * 0.15, r * 1.55, r * 1.65, n=12), C["lilac"], w=3.2)
        p.blob(ellipse_pts(cx + look[0] * r, cy - r * 0.1, r * 0.17, r * 0.17, n=6), INK, w=0, jit=0.05)
        p.fine([(cx - r * 1.4, cy + r * 1.9), (cx, cy + r * 2.25), (cx + r * 1.4, cy + r * 1.9)], w=1.8)
        return
    if state in ("blink", "joy"):
        bend = -1 if state == "joy" else 1
        p.ink([(cx - r * 1.3, cy), (cx, cy + bend * r * 0.55), (cx + r * 1.3, cy - r * 0.1)], w=4.5, taper=(.25, .4))
        p.fine([(cx - r * 1.1, cy + r * 1.0), (cx, cy + r * 1.35), (cx + r * 1.1, cy + r * 1.05)], w=1.7)
        p.fine([(cx - r * 0.9, cy + r * 1.6), (cx + r * 0.1, cy + r * 1.85), (cx + r * 0.9, cy + r * 1.6)], w=1.4)
        if state == "joy":
            p.ticks([(cx + side * r * 1.6, cy - r * 0.1), (cx + side * r * 1.7, cy + r * 0.4)], length=6, angle=0.3 * side, w=1.5)
        return
    W = p.blob(ellipse_pts(cx, cy, r * 1.15, r * 0.78, n=12), C["lilac"], w=2.2)
    pr = r * (0.28 if state == "angry" else 0.46)
    p.blob(ellipse_pts(cx + look[0] * r, cy + look[1] * r + r * 0.05, pr, pr * 1.05, n=8), INK, w=0, jit=0.05)
    p.dots([(cx + look[0] * r - pr * 0.3, cy - pr * 0.35)], r=max(1.0, pr * 0.25), color=C["cream_l"], op=1)
    # hooded lid (skin) + thick lash line
    tilt = (0.35 if state == "angry" else 0.0) * side
    top = cy - r * 0.95
    lidline = cy - r * 0.78 + r * 2 * lid * 0.5
    lp = [(cx - r * 1.35, lidline + tilt * r * -0.6), (cx, lidline - r * 0.05), (cx + r * 1.35, lidline + tilt * r * 0.6),
          (cx + r * 1.3, top), (cx, top - r * 0.35), (cx - r * 1.3, top)]
    p.blob(lp, C["skin"], w=0, jit=0.1)
    p.ink(lp[:3], w=4.8, taper=(0.15, 0.35))
    p.fine([(cx - r * 1.2, top - r * 0.3), (cx, top - r * 0.75), (cx + r * 1.25, top - r * 0.25)], w=1.6)
    # stacked bags
    p.fine([(cx - r * 1.1, cy + r * 1.0), (cx, cy + r * 1.3), (cx + r * 1.1, cy + r * 1.0)], w=1.6)
    p.fine([(cx - r * 0.8, cy + r * 1.55), (cx + r * 0.1, cy + r * 1.8), (cx + r * 0.9, cy + r * 1.55)], w=1.3)


def brow(p, cx, cy, ln, state="normal", side=1, color=INK, thick=7, key="brow"):
    """side=+1: inner end is on the left of the brow."""
    p.reseed(key + state)
    dy_in = {"normal": 0, "angry": 10, "shock": -14, "joy": -6, "blink": 0, "sad": -10}.get(state, 0)
    dy_out = {"shock": -14, "joy": -5, "sad": 6}.get(state, 0)
    inner = (cx - side * ln / 2, cy + dy_in)
    outer = (cx + side * ln / 2, cy + dy_out)
    mid = ((inner[0] + outer[0]) / 2, (inner[1] + outer[1]) / 2 - ln * (0.22 if state == "shock" else 0.12))
    p.ink([inner, mid, outer], w=thick, taper=(0.15, 0.6), color=color, press=0.2)
    for f in (0.2, 0.45, 0.7):
        bx = inner[0] + (outer[0] - inner[0]) * f; by = inner[1] + (outer[1] - inner[1]) * f - ln * 0.1
        p.ticks([(bx, by - 3)], length=5, angle=-1.2 * side, spread=0.2, w=1.6, color=color, op=0.9)


def mouth(p, cx, cy, w, state="closed", drop=0.0, teeth_col=None, gap=None, lip=None, key="mouth"):
    """Fully drawn mouths. drop = jaw drop in px for open shapes."""
    p.reseed(key + state)
    teeth_col = teeth_col or C["cream"]
    lip = lip or C["skin_d"]
    if state == "closed":
        p.ink([(cx - w / 2, cy + 2), (cx - w / 6, cy - 1), (cx + w / 4, cy), (cx + w / 2, cy - 2)], w=3.6, taper=(.3, .3))
        p.fine([(cx - w / 5, cy + 9), (cx + w / 5, cy + 9)], w=1.6)
        p.ticks([(cx - w / 2 - 3, cy + 1), (cx + w / 2 + 3, cy - 2)], length=6, angle=1.3, w=1.5)
        return
    if state == "smug":
        p.ink([(cx - w / 2, cy + 3), (cx, cy + 4), (cx + w / 2, cy - 7), (cx + w / 2 + 5, cy - 12)], w=3.8, taper=(.3, .2))
        p.ticks([(cx + w / 2 + 8, cy - 10)], length=8, angle=1.0, w=1.6)
        p.fine([(cx - w / 6, cy + 11), (cx + w / 5, cy + 10)], w=1.6)
        return
    if state == "blow":
        o = ellipse_pts(cx, cy, w * 0.22, w * 0.26, n=10)
        p.blob(ellipse_pts(cx, cy, w * 0.34, w * 0.36, n=10), lip, w=3)
        p.blob(o, C["mouth"], w=2.5)
        return
    if state == "grin":
        hw = w * 0.62
        up = [(cx - hw, cy - 4), (cx - hw * 0.5, cy - 2), (cx, cy - 1), (cx + hw * 0.5, cy - 2), (cx + hw, cy - 6)]
        lo = [(cx + hw, cy - 6), (cx + hw * 0.6, cy + 12 + drop * 0.5), (cx, cy + 20 + drop), (cx - hw * 0.6, cy + 13 + drop * 0.5)]
        shape = up + lo
        p.blob(np.array(shape) + 0, lip, w=0, jit=0.2)
        inner = [(x, y + (2 if i < 5 else -3)) for i, (x, y) in enumerate(shape)]
        P = p.blob(inner, C["mouth"], w=0, jit=0.1)
        p.clip_open(P)
        p.poly(catmull([(cx - hw, cy + 2), (cx, cy + 4), (cx + hw, cy)], step=4).tolist()
               + [(cx + hw, cy - 12), (cx - hw, cy - 12)], C["red_l"])  # gums
        p.blob(ellipse_pts(cx + 2, cy + 18 + drop, hw * 0.45, 7 + drop * 0.3, n=10), C["red"], w=1.6)  # tongue
        n = max(5, int(hw * 2 / 9))
        xs = np.linspace(cx - hw + 3, cx + hw - 3, n + 1)
        for i in range(n):
            if gap is not None and i == gap:
                continue
            tw = xs[i + 1] - xs[i]
            th = 11 + 2 * np.cos((i - n / 2) / n * 3)
            p.blob([(xs[i] + 0.6, cy + 1), (xs[i + 1] - 0.6, cy + 1), (xs[i + 1] - 1.2, cy + th),
                    (xs[i] + tw / 2, cy + th + 1.5), (xs[i] + 1.2, cy + th)], teeth_col, w=1.3, jit=0.1, smooth=False)
        for i in range(1, n - 1):
            bx = xs[i]
            p.blob([(bx + 0.6, cy + 22 + drop), (bx + 8, cy + 22 + drop), (bx + 7.5, cy + 15 + drop * 0.9),
                    (bx + 1, cy + 15 + drop * 0.9)], teeth_col, w=1.2, jit=0.1, smooth=False)
        p.clip_close()
        p.outline(catmull(shape, closed=True), w=3.6)
        p.ticks([(cx - hw - 5, cy - 6), (cx + hw + 5, cy - 9)], length=9, angle=1.1, w=1.8, color=INK)
        return
    # open (shock / shout)
    hw = w * 0.42
    h = 22 + drop
    shape = ellipse_pts(cx, cy + h / 2, hw, h / 2 + 4, n=12, lump=0.06, rng=p.rng)
    p.blob(shape * 1 + np.array([0, 0]), lip, w=0, jit=0.2)
    P = p.blob(ellipse_pts(cx, cy + h / 2, hw - 4, h / 2, n=12), C["mouth"], w=0, jit=0.1)
    p.clip_open(P)
    p.blob(ellipse_pts(cx + 3, cy + h - 2, hw * 0.6, 8 + drop * 0.12, n=10), C["red"], w=1.6)
    n = max(4, int(hw * 2 / 9))
    xs = np.linspace(cx - hw + 4, cx + hw - 4, n + 1)
    for i in range(n):
        p.blob([(xs[i] + .6, cy - 6), (xs[i + 1] - .6, cy - 6), (xs[i + 1] - 1, cy + 5), (xs[i] + 1, cy + 5)],
               teeth_col, w=1.2, jit=0.1, smooth=False)
    for i in range(1, n - 1):
        p.blob([(xs[i] + .6, cy + h + 6), (xs[i + 1] - .6, cy + h + 6), (xs[i + 1] - 1, cy + h - 3), (xs[i] + 1, cy + h - 3)],
               teeth_col, w=1.2, jit=0.1, smooth=False)
    p.clip_close()
    p.outline(catmull(shape, closed=True), w=3.6)


def jaw_warp(pts, y_mouth, drop, x_c=0.0):
    P = np.array(pts, float)
    if drop:
        f = np.clip((P[:, 1] - y_mouth) / 30.0, 0, 1)
        P[:, 1] += drop * f ** 0.8
    return P


# ---------------- raster parts ----------------
def render_svg(svg, scale=2.0):
    key = hashlib.md5((svg + str(scale)).encode()).hexdigest()
    path = os.path.join(CACHE, key + ".png")
    if not os.path.exists(path):
        tmp = path + f".{os.getpid()}.tmp"
        subprocess.run(["rsvg-convert", "-z", str(scale), "-f", "png", "-o", tmp], input=svg.encode(), check=True)
        os.replace(tmp, path)
    return Image.open(path).convert("RGBA")


class Part:
    def __init__(self, name, box, fn, scale=2.0, blur=0.0):
        pen = Pen(name)
        fn(pen)
        self.name, self.box, self.scale = name, box, scale
        img = render_svg(pen.svg(box), scale)
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(blur * scale))
        self.levels = [(scale, img)]
        s, im = scale, img
        while s > 0.6:
            s /= 2
            im = im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)
            self.levels.append((s, im))
        self._blur = {}

    def blurred(self, r):
        r = round(r, 0)
        if r <= 0:
            return self
        if r not in self._blur:
            b = object.__new__(Part)
            b.name, b.box, b.scale = self.name, self.box, self.levels[-1][0]
            s, im = self.levels[min(1, len(self.levels) - 1)]
            b.levels = [(s, im.filter(ImageFilter.GaussianBlur(r * s)))]
            b.scale = s
            b._blur = {}
            self._blur[r] = b
        return self._blur[r]


def M_T(x, y):
    return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])


def M_S(sx, sy=None):
    return np.array([[sx, 0, 0], [0, sy if sy is not None else sx, 0], [0, 0, 1.0]])


def M_R(deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def place(canvas, part, M, alpha=1.0):
    """Draw part (local design coords) onto canvas with 3x3 affine M (local -> screen)."""
    det = abs(np.linalg.det(M[:2, :2]))
    need = np.sqrt(det)
    lvl = part.levels[0]
    for s, im in part.levels:
        if s >= need * 0.95:
            lvl = (s, im)
    sc, img = lvl
    x0, y0 = part.box[0], part.box[1]
    A = M @ np.array([[1 / sc, 0, x0], [0, 1 / sc, y0], [0, 0, 1.0]])
    W, H = img.size
    corners = A @ np.array([[0, W, 0, W], [0, 0, H, H], [1, 1, 1, 1.0]])
    bx0 = int(max(0, np.floor(corners[0].min()))); by0 = int(max(0, np.floor(corners[1].min())))
    bx1 = int(min(canvas.width, np.ceil(corners[0].max()))); by1 = int(min(canvas.height, np.ceil(corners[1].max())))
    if bx1 <= bx0 or by1 <= by0:
        return
    Ai = np.linalg.inv(A)
    data = (Ai[0, 0], Ai[0, 1], Ai[0, 0] * bx0 + Ai[0, 1] * by0 + Ai[0, 2],
            Ai[1, 0], Ai[1, 1], Ai[1, 0] * bx0 + Ai[1, 1] * by0 + Ai[1, 2])
    out = img.transform((bx1 - bx0, by1 - by0), Image.AFFINE, data, Image.BILINEAR)
    if alpha < 0.999:
        a = out.getchannel("A").point(lambda v: int(v * alpha))
        out.putalpha(a)
    canvas.alpha_composite(out, (bx0, by0))
