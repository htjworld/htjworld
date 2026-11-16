#!/usr/bin/env python3
"""christmas.svg 생성: christmas_tree_v4.py(ASCII 크리스마스 트리)를 README 용 SVG 애니메이션으로 굽는다.

처음 INTRO 초는 트리가 한 번 쌓이는 인트로(1회), 그 뒤는 트리가 정확히 한 바퀴 도는 루프(무한 반복).
루프가 끊김 없이 이어지도록 모든 주기 운동(반짝임, 눈, 불꽃놀이…)의 진동수를 회전 주기의 정수배로 맞췄다.

    pip install pygame-ce numpy
    python build-christmas.py --face ~/Downloads/116538001.jpg --face-box 60,10,340,290
"""
import argparse
import math
from html import escape

import numpy as np
from PIL import Image

TAU = math.tau
W, CW, CH = 720, 8, 14
COLS, ROWS = W // CW, 64            # 90 x 64 글자 칸
ART_H = ROWS * CH                   # 896 px
FPS = 10
INTRO = 12.5                        # 인트로 길이(초). 이후 루프
OM = 0.33                           # 회전 각속도 → 루프 주기 P = 한 바퀴
P = TAU / OM
N_LOOP = round(P * FPS)

Y0, Y1, GROUND = -0.95, 1.25, -1.22
CAM_D, CAM_K, CAM_Y, PITCH = 7.0, 240.0, 0.15, 0.12
ROW_C_PX = 395
RAMP = ".,:;~-+=^vx*o%#&WM@"
RAMP_IDX = np.array([ord(c) - 32 for c in RAMP])

T = dict(snow=0.0, needles=0.15, garland=2.6, baubles=3.5, lights=4.4, star=5.3,
         gifts=6.0, text=7.0, fireworks=8.4, face=9.3)

WHITE = (235, 240, 255)
GOLD = (255, 196, 90)
RED = (225, 40, 50)
GREEN = (60, 200, 95)
K_NEEDLE, K_INNER, K_TRUNK, K_GROUND, K_GARLAND, K_BAUBLE, K_LIGHT, K_STAR, K_GIFT = range(9)


def q(w):
    """진동수를 루프 주기에 맞는 가장 가까운 값으로 (OM 의 정수배)."""
    return OM * np.round(np.asarray(w) / OM)


def unit(v):
    return v / np.clip(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9, None)


def clip01(x):
    return np.clip(x, 0.0, 1.0)


def smooth(x):
    x = clip01(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    return 1 - (1 - clip01(x)) ** 3


def ease_back(x):
    x, c = clip01(x), 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def bounce(x):
    x = clip01(np.asarray(x, dtype=float))
    n, d = 7.5625, 2.75
    return np.select(
        [x < 1 / d, x < 2 / d, x < 2.5 / d],
        [n * x * x, n * (x - 1.5 / d) ** 2 + 0.75, n * (x - 2.25 / d) ** 2 + 0.9375],
        n * (x - 2.625 / d) ** 2 + 0.984375)


def hsv(h, s, v):
    h = np.asarray(h)[..., None]
    k = (np.array([5, 3, 1]) + h * 6) % 6
    return 255 * (v - v * s * np.clip(np.minimum(k, 4 - k), 0, 1))


def branch_len(frac):
    tier = (frac * 7.0) % 1.0
    return (0.06 + 0.97 * frac ** 0.95) * (0.80 + 0.20 * tier)


# ═════════════════════════════════════════════════════════════ scene (원본 그대로, 진동수만 q())
class Scene:
    def __init__(self, seed=7):
        self.rng = np.random.default_rng(seed)
        self.parts = []
        self.build()
        for key in self.parts[0]:
            setattr(self, key, np.concatenate([np.asarray(p[key]) for p in self.parts]))

    def add(self, kind, p, nrm, col, birth, pivot=None, grow=0.6, char=None, ao=None, emit=0.0):
        n = len(p)
        self.parts.append(dict(
            kind=np.full(n, kind), p=p, n=nrm, col=np.broadcast_to(np.asarray(col, float), (n, 3)),
            birth=np.broadcast_to(birth, (n,)).astype(float),
            pivot=p.copy() if pivot is None else np.broadcast_to(pivot, (n, 3)),
            grow=np.broadcast_to(grow, (n,)).astype(float),
            char=np.full(n, -1) if char is None else np.broadcast_to(char, (n,)),
            ao=np.ones(n) if ao is None else np.broadcast_to(ao, (n,)),
            emit=np.broadcast_to(emit, (n,)).astype(float),
            phase=self.rng.random(n), jit=self.rng.uniform(-1.4, 1.4, n)))

    def build(self):
        rng = self.rng
        for i, y in enumerate(np.linspace(Y1 - 0.04, Y0, 40)):
            frac = (Y1 - y) / (Y1 - Y0)
            L = branch_len(frac)
            nb = int(5 + 20 * frac)
            for b in range(nb):
                phi = TAU * (b + 0.5 * rng.random()) / nb + i * 0.77
                n = int(14 + 60 * L)
                s = rng.random(n) ** 0.7
                d = np.array([np.cos(phi), 0, np.sin(phi)])
                side = np.array([-np.sin(phi), 0, np.cos(phi)])
                sl = s * L
                spread = (rng.random(n) - 0.5) * 0.38 * sl
                p = d * sl[:, None] + side * spread[:, None]
                p[:, 1] = y + 0.05 * sl - 0.24 * sl ** 2 + rng.normal(0, 0.012, n)
                nrm = unit(d * 0.75 + np.array([0, 0.55, 0]) + 0.3 * rng.normal(0, 1, (n, 3)))
                ao = (0.55 + 0.45 * s ** 1.3) * rng.uniform(0.85, 1.15, n)
                snow = (s > 0.5) & (rng.random(n) < 0.07 * s) & (nrm[:, 1] > 0.5)
                green = np.array([40, 150, 60]) + np.array([40, 95, 40]) * rng.random((n, 1))
                col = np.where(snow[:, None], WHITE, green)
                birth = T["needles"] + 2.4 * (1 - frac) ** 1.05 + 0.12 * s
                self.add(K_NEEDLE, p, nrm, col, birth, pivot=np.array([0, y, 0]), grow=0.45, ao=ao)

        m = 6000
        y = Y0 + (Y1 - 0.1 - Y0) * rng.random(m)
        frac = (Y1 - y) / (Y1 - Y0)
        phi = rng.random(m) * TAU
        r = 0.55 * branch_len(frac)
        out = np.stack([np.cos(phi), np.full(m, 0.3), np.sin(phi)], 1)
        p = np.stack([np.cos(phi) * r, y, np.sin(phi) * r], 1)
        self.add(K_INNER, p, out, (10, 45, 20), T["needles"] + 2.4 * (1 - frac) ** 1.05 + 0.1,
                 pivot=np.stack([np.zeros(m), y, np.zeros(m)], 1), grow=0.45)

        m = 900
        y = GROUND + (Y0 + 0.1 - GROUND) * rng.random(m)
        phi = rng.random(m) * TAU
        out = np.stack([np.cos(phi), np.zeros(m), np.sin(phi)], 1)
        self.add(K_TRUNK, out * 0.09 + np.stack([0 * y, y, 0 * y], 1), out, (110, 70, 40), T["needles"])

        m = 2200
        r = 1.22 * np.sqrt(rng.random(m))
        phi = rng.random(m) * TAU
        p = np.stack([r * np.cos(phi), GROUND + rng.normal(0, 0.008, m), r * np.sin(phi)], 1)
        chars = np.array([ord(c) - 32 for c in ".-_.'"])[rng.integers(0, 5, m)]
        self.add(K_GROUND, p, np.tile([0, 1, 0], (m, 1)), (120, 135, 175), 0.05 + 0.5 * r / 1.22,
                 pivot=np.array([0, GROUND, 0]), grow=0.5, char=chars)

        for k, (colr, turns, off, chars) in enumerate([(GOLD, 3.4, 0.0, "~=-*"),
                                                       ((240, 70, 80), 3.4, 0.5, "o.o.")]):
            m = 2600 if k == 0 else 900
            u = np.sort(rng.random(m))
            y = Y1 - 0.28 - u * (Y1 - Y0 - 0.22)
            frac = (Y1 - y) / (Y1 - Y0)
            ang = TAU * (turns * u + off)
            swag = 0.07 * np.abs(np.sin(ang * 2.5)) * (0.4 + frac)
            r = branch_len(frac) * 0.96 + 0.02
            p = np.stack([r * np.cos(ang), y - swag, r * np.sin(ang)], 1)
            nrm = unit(np.stack([np.cos(ang), np.full(m, 0.4), np.sin(ang)], 1))
            ch = np.array([ord(c) - 32 for c in chars])[rng.integers(0, 4, m)]
            self.add(K_GARLAND, p, nrm, colr, T["garland"] + 1.0 * u + 0.15 * k, grow=0.2, char=ch, emit=0.35)

        palette = np.array([(255, 40, 55), (255, 40, 55), (255, 200, 60), (255, 200, 60),
                            (60, 130, 255), (235, 240, 250), (200, 90, 255)], float)
        nb = 46
        for i in range(nb):
            frac = 0.12 + 0.85 * math.sqrt((i + 0.5) / nb)
            y = Y1 - frac * (Y1 - Y0) - 0.12 * frac
            phi = i * 2.39996 + rng.normal(0, 0.15)
            rad = 0.045 + 0.035 * frac * rng.random()
            R = branch_len(frac) * 0.93 + rad * 0.6
            c = np.array([R * math.cos(phi), y, R * math.sin(phi)])
            v = unit(rng.normal(0, 1, (120, 3)))
            self.add(K_BAUBLE, c + v * rad, v, palette[rng.integers(0, len(palette))],
                     T["baubles"] + 0.9 * frac + 0.08 * rng.random(), pivot=c, grow=0.35, emit=0.3)

        nl = 170
        frac = np.sort(0.06 + 0.92 * rng.random(nl) ** 0.8)
        y = Y1 - frac * (Y1 - Y0)
        phi = rng.random(nl) * TAU
        R = branch_len(frac) * 1.02 + 0.02
        p = np.stack([R * np.cos(phi), y, R * np.sin(phi)], 1)
        nrm = unit(np.stack([np.cos(phi), np.zeros(nl), np.sin(phi)], 1))
        lp = np.array([(255, 230, 170), (255, 70, 70), (80, 240, 120), (90, 150, 255),
                       GOLD, (255, 110, 220)], float)
        self.add(K_LIGHT, p, nrm, lp[rng.integers(0, len(lp), nl)], T["lights"] + 0.8 * frac, grow=0.3, emit=1.0)

        m = 1400
        ang = rng.random(m * 3) * TAU
        rr = rng.random(m * 3) ** 0.5 * 0.2
        k = (ang + TAU / 4) % (TAU / 5) / (TAU / 5)
        edge = 0.2 * (1 - np.abs(k - 0.5) * 2) + 0.075 * np.abs(k - 0.5) * 2
        ok = rr < edge
        ang, rr = ang[ok][:m], rr[ok][:m]
        c = np.array([0, Y1 + 0.17, 0])
        p = c + np.stack([rr * np.cos(ang), rr * np.sin(ang), rng.normal(0, 0.015, len(rr))], 1)
        nrm = unit(np.stack([np.cos(ang) * rr * 2, np.sin(ang) * rr * 2, np.ones(len(rr))], 1))
        self.add(K_STAR, p, nrm, (255, 215, 80), T["star"], pivot=c, grow=0.6, emit=1.0)

        gifts = [(0.15, 1.08, 0.30, 0.26, 0.30, (255, 50, 60), (255, 205, 70)),
                 (1.20, 1.15, 0.26, 0.20, 0.26, (60, 130, 255), (245, 245, 255)),
                 (2.30, 1.05, 0.34, 0.30, 0.30, (60, 210, 110), (255, 50, 60)),
                 (3.30, 1.12, 0.24, 0.30, 0.24, (255, 200, 60), (255, 50, 60)),
                 (4.30, 1.08, 0.30, 0.22, 0.30, (200, 90, 255), (255, 205, 70)),
                 (5.30, 1.15, 0.26, 0.26, 0.26, (245, 245, 255), (255, 50, 60))]
        for i, (a, dist, w, h, d, body, rib) in enumerate(gifts):
            m = 900
            face = rng.integers(0, 5, m)
            u, v = rng.random(m) - 0.5, rng.random(m)
            lx = np.select([face == 0, face == 1, face == 2, face == 3], [u * w, u * w, w / 2 + 0 * u, -w / 2 + 0 * u], u * w)
            lz = np.select([face == 0, face == 1, face == 2, face == 3], [d / 2 + 0 * u, -d / 2 + 0 * u, u * d, u * d], (v - 0.5) * d)
            ly = np.where(face == 4, h, v * h)
            nrm = np.zeros((m, 3))
            nrm[face == 0, 2], nrm[face == 1, 2], nrm[face == 2, 0], nrm[face == 3, 0], nrm[face == 4, 1] = 1, -1, 1, -1, 1
            ribbon = (np.abs(lx) < 0.035) | (np.abs(lz) < 0.035)
            col = np.where(ribbon[:, None], rib, body)
            ca, sa = math.cos(a + 0.3), math.sin(a + 0.3)
            gx, gz = dist * math.cos(a), dist * math.sin(a)
            p = np.stack([gx + lx * ca - lz * sa, GROUND + ly, gz + lx * sa + lz * ca], 1)
            nrm = np.stack([nrm[:, 0] * ca - nrm[:, 2] * sa, nrm[:, 1], nrm[:, 0] * sa + nrm[:, 2] * ca], 1)
            self.add(K_GIFT, p, nrm, col, T["gifts"] + 0.14 * i, grow=0.7, emit=0.15)
            t_ = rng.random(150) * TAU
            bow = np.stack([gx + 0.06 * np.cos(t_) * np.sign(np.sin(t_)), GROUND + h + 0.04 * np.abs(np.sin(t_)) + 0.01,
                            gz + 0.02 * np.sin(2 * t_)], 1)
            self.add(K_GIFT, bow, np.tile([0, 1, 0.], (150, 1)), rib, T["gifts"] + 0.14 * i, grow=0.7, emit=0.15)

    def project(self, t):
        vis = t >= self.birth
        k = self.kind[vis]
        g = clip01((t - self.birth[vis]) / self.grow[vis])
        pop = (k == K_BAUBLE) | (k == K_STAR) | (k == K_LIGHT)
        e = np.where(pop, ease_back(g), ease_out(g))
        pv = self.pivot[vis]
        p = pv + (self.p[vis] - pv) * e[:, None]
        gift = k == K_GIFT
        p[gift, 1] += 2.4 * (1 - bounce(g[gift]))

        yaw = OM * t
        ang = np.where(k == K_STAR, 0.45 * math.sin(q(1.3) * t), yaw)
        c, s = np.cos(ang), np.sin(ang)
        nrm = self.n[vis]
        x = p[:, 0] * c + p[:, 2] * s
        z = -p[:, 0] * s + p[:, 2] * c
        nx = nrm[:, 0] * c + nrm[:, 2] * s
        nz = -nrm[:, 0] * s + nrm[:, 2] * c
        yc = p[:, 1] - CAM_Y
        cp, sp = math.cos(PITCH), math.sin(PITCH)
        y2, z2 = yc * cp - z * sp, z * cp + yc * sp
        ny2, nz2 = nrm[:, 1] * cp - nz * sp, nz * cp + nrm[:, 1] * sp

        zoom = 1 + 0.03 * smooth((t - T["fireworks"]) / 4)
        depth = CAM_D - z2
        f = CAM_K * CAM_D * zoom
        px = W / 2 + f * x / depth
        py = ROW_C_PX - f * y2 / depth

        Ld = unit(np.array([-0.45, 0.55, 0.70]))
        diff = clip01(nx * Ld[0] + ny2 * Ld[1] + nz2 * Ld[2])
        Hv = unit(Ld + np.array([0, 0, 1.0]))
        spec = clip01(nx * Hv[0] + ny2 * Hv[1] + nz2 * Hv[2]) ** 24
        fog = np.clip(0.62 + 0.38 * (z2 + 1.2) / 2.4, 0.35, 1.0)
        ph = self.phase[vis]
        col = self.col[vis].copy()

        b = (0.38 + 0.62 * diff) * self.ao[vis] * fog
        b = np.where(k == K_INNER, 0.10, b)
        b = np.where(k == K_GROUND, 0.30 * fog, b)
        b = np.where(k == K_BAUBLE, (0.45 + 0.55 * diff) * fog + spec, b)
        b = np.where(k == K_GIFT, (0.45 + 0.55 * diff) * fog, b)
        sparkle = (np.sin(q(9) * t + ph * 40) > 0.93) & (k == K_GARLAND)
        b = np.where(k == K_GARLAND, (0.45 + 0.55 * diff) * fog + 0.5 * sparkle, b)
        star_pulse = 0.85 + 0.15 * math.sin(q(4) * t)
        b = np.where(k == K_STAR, (0.65 + 0.35 * diff) * star_pulse, b)

        li = k == K_LIGHT
        tw = 0.55 + 0.45 * np.sin(q(6) * t + ph * TAU)
        if t > T["fireworks"]:
            hue = (p[:, 1] * 0.6 - t * round(0.5 * P) / P + ph * 0.15) % 1.0
            mix = smooth((t - T["fireworks"]) / 1.5)
            col[li] = col[li] * (1 - mix) + hsv(hue, 0.75, 1.0)[li] * mix
        b = np.where(li, tw * fog ** 2, b)

        ramp = np.clip(b * (len(RAMP) - 1) + self.jit[vis], 0, len(RAMP) - 1).astype(int)
        ch = np.where(self.char[vis] >= 0, self.char[vis], RAMP_IDX[ramp])
        ch = np.where(sparkle, ord("*") - 32, ch)
        ch = np.where(li, np.select([tw > 0.85, tw > 0.55], [ord("@") - 32, ord("o") - 32], ord("*") - 32), ch)
        ch = np.where(k == K_STAR, np.where(b > 0.8, ord("#") - 32, ord("*") - 32), ch)
        bau = k == K_BAUBLE

        fresh = np.where(k == K_NEEDLE, clip01(1 - (t - self.birth[vis]) / 0.5), 0.0)
        col = col * (1 - fresh[:, None]) + np.array([235, 245, 255.]) * fresh[:, None]
        b = np.maximum(b, 1.15 * fresh)
        ramp = np.clip(b * (len(RAMP) - 1) + self.jit[vis], 0, len(RAMP) - 1).astype(int)
        ch = np.where(fresh > 0.05, RAMP_IDX[ramp], ch)
        shade = np.where(li | (k == K_STAR), b, 0.30 + 0.70 * np.clip(b, 0, 1.2))
        shade = np.where(bau | (k == K_GIFT), 0.55 + 0.55 * np.clip(b, 0, 1.0), shade)
        rgb = col * shade[:, None]
        rgb = np.where(bau[:, None], rgb + 255 * 0.9 * spec[:, None], rgb)
        rgb = np.where(sparkle[:, None], np.array([255, 245, 200.]), rgb)
        emit = self.emit[vis] * fog + 0.55 * fresh

        sx, sy = (px / CW).astype(int), (py / CH).astype(int)
        return sx, sy, depth, ch, np.clip(rgb, 0, 255), emit, (px[k == K_STAR], py[k == K_STAR])


# ═════════════════════════════════════════════════════════════ 2D sky
class Sky:
    def __init__(self, seed=3):
        rng = np.random.default_rng(seed)
        n = 140
        self.sx, self.sy = rng.integers(0, COLS, n), rng.integers(0, 44, n)
        self.sp, self.ss = rng.random(n) * TAU, q(rng.uniform(0.6, 2.2, n) * 2)
        n = 360
        self.fx, self.fy = rng.random(n) * COLS, rng.random(n) * ROWS
        # 루프 한 바퀴에 정확히 한 번 떨어지도록: 속도 v, 순환 길이 v*P (화면 높이 이상 → 나머지는 화면 밖)
        self.fv, self.fp = ROWS / P * rng.uniform(1.0, 1.6, n), rng.random(n) * TAU
        self.fsize = rng.random(n)
        self.front = rng.random(n) < 0.25

        self.fireworks = []
        spots = [(84, 18), (76, 9), (70, 16), (80, 6), (66, 11), (78, 15), (71, 7), (82, 12), (64, 9), (75, 13)]
        for i, (bx, by) in enumerate(spots):
            m = 80
            a = rng.random(m) * TAU
            sp = rng.uniform(5, 15, m) * (0.85 + 0.3 * rng.random())
            self.fireworks.append(dict(t0=T["fireworks"] + 0.8 * i, bx=bx, by=by, lx=bx + rng.integers(-6, 7),
                                       vx=np.cos(a) * sp, vy=np.sin(a) * sp / 1.75,
                                       col=hsv(rng.random(), rng.uniform(0.5, 0.9), 1.0)))
        self.shooting = [(7.6, 86, 2, -38, 10), (12.0, 84, 4, -30, 8), (15.6, 60, 1, -28, 9)]

    def layers(self, t):
        back, front = [], []
        tw = (0.5 + 0.5 * np.sin(self.ss * t + self.sp)) ** 3
        ch = np.where(tw > 0.85, ord("+") - 32, ord(".") - 32)
        back.append((self.sx, self.sy, ch, np.outer(0.25 + 0.75 * tw, [200, 210, 255]), 0.0))

        y = (self.fy + self.fv * t) % (self.fv * P)
        x = (self.fx + 1.6 * np.sin(q(0.7) * t + self.fp)) % COLS
        ch = np.select([self.fsize > 0.85, self.fsize > 0.55], [ord("*") - 32, ord("+") - 32], ord(".") - 32)
        rgb = np.outer(0.35 + 0.65 * self.fsize, [225, 232, 255])
        for mask, dst in ((~self.front, back), (self.front, front)):
            dst.append((x[mask].astype(int), y[mask].astype(int), ch[mask], rgb[mask], 0.0))

        for fw in self.fireworks:                                  # 루프마다 다시 쏜다
            a = (t - fw["t0"]) % P if t >= fw["t0"] else -1
            if 0 <= a < 0.9:
                u = ease_out(a / 0.9)
                ry = ROWS - 10 + (fw["by"] - ROWS + 10) * u
                rx = fw["lx"] + (fw["bx"] - fw["lx"]) * u
                ys = ry + np.arange(4) * 1.0
                back.append((np.full(4, int(rx)), ys.astype(int), np.array([ord("^") - 32] + [ord(".") - 32] * 3),
                             np.outer([1, .6, .4, .2], [255, 210, 140]), 0.6))
            a -= 0.9
            if 0 <= a < 2.2:
                fade = (1 - a / 2.2) ** 1.5
                xs = fw["bx"] + fw["vx"] * a * (1 - 0.3 * a)
                ys = fw["by"] + fw["vy"] * a * (1 - 0.3 * a) + 2.5 * a * a
                ch = np.full(len(xs), ord("*" if a < 0.6 else "+" if a < 1.3 else ".") - 32)
                white = clip01(1 - a * 3)
                rgb = (fw["col"] * (1 - white) + 255 * white) * fade
                back.append((xs.astype(int), ys.astype(int), ch, np.broadcast_to(rgb, (len(xs), 3)), 0.45))

        for t0, x0, y0, dx, dy in self.shooting:
            a = ((t - t0) % P if t >= t0 else -1) / 0.9
            if 0 <= a < 1:
                hx, hy = x0 + dx * a, y0 + dy * a
                n = 9
                xs = hx - dx / 40 * np.arange(n) * 1.2
                ys = hy - dy / 40 * np.arange(n) * 1.2
                ch = np.array([ord("*") - 32] + [ord("-") - 32] * 4 + [ord(".") - 32] * 4)
                back.append((xs.astype(int), ys.astype(int), ch,
                             np.outer(np.linspace(1, 0.15, n) * math.sin(a * math.pi), [255, 250, 230]), 0.8))
        return back, front


def greeting(t, message, rng):
    out = []
    text = "   ".join(" ".join(w) for w in message.split())
    palette = [GREEN, RED, GOLD, (90, 150, 255)]
    idx, wi, gap = [], 0, 0
    for ch in text:
        gap = gap + 1 if ch == " " else 0
        wi += gap == 3
        idx.append(wi)
    row, x0 = ROWS - 3, (COLS - len(text)) // 2
    n = 0
    for i, ch in enumerate(text):
        if ch == " ":
            continue
        a = t - (T["text"] + n * 0.05)
        n += 1
        if a < 0:
            continue
        drop = int(round(4 * (1 - bounce(min(a / 0.4, 1)))))
        base = np.array(palette[idx[i] % len(palette)], float)
        flash = clip01(1 - a / 0.35)
        shimmer = 0.9 + 0.25 * math.sin(q(4) * t - i * 0.45) if t > T["fireworks"] else 1.0
        rgb = (base * (1 - flash) + 255 * flash) * shimmer
        out.append((x0 + i, row - drop, ord(ch) - 32, np.clip(rgb * 1.15, 0, 255), 1.0))
        if t > T["fireworks"] and rng.random() < 0.02:
            out.append((x0 + i, row - 2, ord("*") - 32, np.array([255, 240, 200.]), 1.0))
    return out


def frame_grid(scene, sky, t, message):
    """트리 + 하늘 + 문구를 글자 칸(ROWS x COLS)에 합성. (글자, 색, 발광) 반환."""
    rng = np.random.default_rng(int(t * 30))
    n = ROWS * COLS
    gch, gcol, gem = np.zeros(n, int), np.zeros((n, 3)), np.zeros(n)

    def put(x, y, ch, rgb, emit):
        x, y = np.atleast_1d(x), np.atleast_1d(y)
        ok = (x >= 0) & (x < COLS) & (y >= 0) & (y < ROWS)
        cell = (y * COLS + x)[ok]
        gch[cell] = np.broadcast_to(ch, ok.shape)[ok]
        gcol[cell] = np.broadcast_to(np.asarray(rgb, float), (len(ok), 3))[ok]
        gem[cell] = np.broadcast_to(emit, ok.shape)[ok]

    back, front = sky.layers(t)
    for layer in back:
        put(*layer)
    sx, sy, depth, ch, rgb, emit, (spx, spy) = scene.project(t)
    ok = (sx >= 0) & (sx < COLS) & (sy >= 0) & (sy < ROWS)
    order = np.argsort(-depth[ok], kind="stable")
    cell = (sy * COLS + sx)[ok][order]
    gch[cell], gcol[cell], gem[cell] = ch[ok][order], rgb[ok][order], emit[ok][order]
    for layer in front:
        put(*layer)

    a = t - T["star"]
    if a > 0.3 and len(spx):
        cx, cy = int(spx.mean() / CW), int(spy.mean() / CH)
        ln = 2 + 2.5 * (0.5 + 0.5 * math.sin(q(3) * t)) * min(1, (a - 0.3) * 2)
        for (dx, dy, c) in [(1, 0, "-"), (-1, 0, "-"), (0, -1, "|"), (1, -1, "/"), (-1, -1, "\\"),
                            (1, 1, "\\"), (-1, 1, "/")]:
            for j in range(1, int(ln) + 2):
                f = max(0.0, 1 - j / (ln + 1.5))
                put(cx + dx * j * (2 if dy == 0 else 1), cy + dy * j - (1 if dy == 0 else 0),
                    ord(c) - 32, np.array([255, 215, 120.]) * f, 0.9)
        if a < 1.6:
            rb = np.random.default_rng(1)
            m = 50
            ang, sp = rb.random(m) * TAU, rb.uniform(6, 20, m)
            xs = cx + np.cos(ang) * sp * a * (1 - 0.3 * a)
            ys = cy - 1 + np.sin(ang) * sp * a * (1 - 0.3 * a) / 1.75 + 2 * a * a
            put(xs.astype(int), ys.astype(int), np.full(m, ord("*") - 32),
                np.tile([255, 230, 150.], (m, 1)) * max(0.0, 1 - a / 1.6), 1.0)

    for x, y, c, col, e in greeting(t, message, rng):
        put(x, y, c, col, e)
    return gch.reshape(ROWS, COLS), gcol.reshape(ROWS, COLS, 3), gem.reshape(ROWS, COLS)


# ═════════════════════════════════════════════════════════════ face badge (왼쪽 위 산타모자 초상화)
class FaceBadge:
    CW, CH = 5, 9
    FACE_RAMP = " .,:;~-+=*xo%#&WM@"

    def __init__(self, pg, path, box, hat_at=(0.45, 0.02), hat_angle=14, hat_w=0.95):
        cw, ch = self.CW, self.CH
        self.D = D = 260
        self.gc, self.gr = 300 // cw, 400 // ch
        self.ox, self.oy = 0, 26
        self.cx, self.cy = self.gc / 2, self.gr - D / ch / 2 - 1.5
        rng = np.random.default_rng(21)

        img = pg.image.load(path)
        if box:
            x0, y0, x1, y1 = box
            img = img.subsurface(pg.Rect(x0, y0, x1 - x0, y1 - y0)).copy()
        fc, fr = D // cw, D // ch
        a = pg.surfarray.array3d(pg.transform.smoothscale(img.convert(24), (fc, fr))).transpose(1, 0, 2).astype(float)
        bg = self._background(a)
        lum = a @ [0.299, 0.587, 0.114] / 255
        lo, hi = np.percentile(lum[~bg], 2), np.percentile(lum[~bg], 98)
        l = clip01((lum - lo) / max(hi - lo, 1e-6))
        blur = (np.roll(l, 1, 0) + np.roll(l, -1, 0) + np.roll(l, 1, 1) + np.roll(l, -1, 1) + l) / 5
        l = clip01(l + 0.6 * (l - blur))
        ramp = np.array([ord(c) - 32 for c in self.FACE_RAMP])
        fidx = ramp[(l * (len(ramp) - 1)).astype(int)]
        m = a.mean(2, keepdims=True)
        frgb = np.clip(((a - m) * 1.6 + m) * (0.6 + 1.0 * l[..., None]) + 25, 0, 255)
        frgb = np.maximum(frgb, np.array([95, 110, 160.]) * (l[..., None] > 0.04))

        yy, xx = np.mgrid[0:self.gr, 0:self.gc]
        dist = np.hypot((xx + 0.5 - self.cx) * cw, (yy + 0.5 - self.cy) * ch)
        R = D / 2
        self.face_idx = np.zeros((self.gr, self.gc), int)
        self.face_rgb = np.zeros((self.gr, self.gc, 3))
        fx0, fy0 = int(round(self.cx - fc / 2)), int(round(self.cy - fr / 2))
        fidx[bg] = 0
        self.face_idx[fy0:fy0 + fr, fx0:fx0 + fc] = fidx
        self.face_rgb[fy0:fy0 + fr, fx0:fx0 + fc] = frgb
        self.face_idx[dist >= R - 6] = 0
        self.face_cells = self.face_idx > 0
        self.reveal = 0.08 + 0.4 * yy / self.gr + 0.12 * rng.random((self.gr, self.gc))
        self.ring = np.abs(dist - R) < 4.5
        self.ring_ang = np.arctan2((yy + 0.5 - self.cy) * ch, (xx + 0.5 - self.cx) * cw) % TAU

        hat0 = make_santa_hat(pg, int(D * hat_w))
        hat = pg.transform.rotozoom(hat0, hat_angle, 1.0)
        canvas = pg.Surface((self.gc * cw, self.gr * ch), pg.SRCALPHA)
        w, h = hat0.get_size()
        vx, vy = (0.47 - 0.5) * w, (0.80 - 0.5) * h
        th = math.radians(hat_angle)
        rx, ry = vx * math.cos(th) + vy * math.sin(th), -vx * math.sin(th) + vy * math.cos(th)
        tx = (self.cx - R / cw) * cw + hat_at[0] * D
        ty = (self.cy - R / ch) * ch + hat_at[1] * D
        canvas.blit(hat, hat.get_rect(center=(tx - rx, ty - ry)))
        small = pg.transform.smoothscale(canvas, (self.gc, self.gr))
        hrgb = pg.surfarray.array3d(small).transpose(1, 0, 2).astype(float)
        alpha = pg.surfarray.array_alpha(small).T / 255.0
        self.hat_cells = alpha > 0.45
        hl = clip01((hrgb @ [0.299, 0.587, 0.114]) / 255 / np.maximum(alpha, 1e-3))
        hrgb = hrgb / np.maximum(alpha, 1e-3)[..., None]
        self.hat_rgb = np.clip(hrgb * np.where((hl > 0.75)[..., None], 0.85, 1.15), 0, 255)
        dense = np.array([ord(c) - 32 for c in "x*o%#&WM@"])
        self.hat_idx = dense[np.clip(((0.25 + 0.75 * hl) * (len(dense) - 1)).astype(int), 0, len(dense) - 1)]
        self.sparks = [(rng.random() * TAU, rng.uniform(1.05, 1.4), rng.random() * TAU) for _ in range(22)]
        self.center = (self.ox + self.cx * cw, self.oy + self.cy * ch)

    @staticmethod
    def _background(a):
        gr, gc = a.shape[:2]
        wall = np.median(np.concatenate([a[0], a[:, 0], a[:, -1]]), 0)
        near = (np.linalg.norm(a - wall, axis=2) < 38) & ((a.max(2) - a.min(2)) < 40)
        top = int(gr * 0.7)
        bg = np.zeros_like(near)
        bg[0] |= near[0]
        bg[:top, 0] |= near[:top, 0]
        bg[:top, -1] |= near[:top, -1]
        for _ in range(gc + gr):
            nb = bg.copy()
            nb[1:] |= bg[:-1]
            nb[:-1] |= bg[1:]
            nb[:, 1:] |= bg[:, :-1]
            nb[:, :-1] |= bg[:, 1:]
            nb &= near
            if (nb == bg).all():
                break
            bg = nb
        return bg

    def grid(self, t, ring=True, face=True):
        """배지 글자 칸. 루프 구간에선 얼굴/모자는 고정 레이어(face=True, ring=False), 링만 매 프레임."""
        a = t - T["face"]
        gr, gc = self.gr, self.gc
        idx, rgb = np.zeros((gr, gc), int), np.zeros((gr, gc, 3))
        if a < 0:
            return idx, rgb
        rng = np.random.default_rng(int(t * 30) + 999)
        if ring:
            on = self.ring & (self.ring_ang <= clip01(a / 0.35) * TAU)
            hl = 0.55 + 0.45 * np.cos(self.ring_ang - q(2.5) * t) ** 8
            idx[on] = np.where(hl[on] > 0.8, ord("*") - 32, ord("o") - 32)
            rgb[on] = np.array([255, 210, 110.]) * (0.3 + 0.9 * hl[on, None])
        if face:
            age = a - self.reveal
            shown = self.face_cells & (age > 0)
            settled = shown & (age > 0.28)
            scramble = shown & ~settled
            idx[settled] = self.face_idx[settled]
            rgb[settled] = self.face_rgb[settled]
            n = int(scramble.sum())
            if n:
                idx[scramble] = rng.integers(1, 95, n)
                mix = clip01(age[scramble] / 0.28)[:, None]
                rgb[scramble] = np.array([150, 255, 190.]) * (1 - mix) + self.face_rgb[scramble] * mix
            ah = a - 0.95
            if ah > 0:
                drop = int(round((1 - float(bounce(ah / 0.7))) * gr))
                src = np.roll(self.hat_cells, -drop, 0)
                if drop:
                    src[gr - drop:] = False
                ys, xs = np.nonzero(src)
                ok = ys + drop < gr
                ys, xs = ys[ok], xs[ok]
                idx[ys, xs] = self.hat_idx[ys + drop, xs]
                rgb[ys, xs] = self.hat_rgb[ys + drop, xs]
        return idx, rgb

    def disc(self, t):
        a = clip01((t - T["face"]) / 0.3)
        if a <= 0:
            return ""
        cx, cy = self.center
        return f'<circle cx="{cx:g}" cy="{cy:g}" r="{self.D / 2 + 6:g}" fill="#060812" fill-opacity="{0.92 * a:.2f}"/>'

    def sparkles(self, t):
        ah = t - T["face"] - 0.95 - 0.7
        if ah <= 0:
            return ""
        cx, cy = self.center
        out = []
        for p0, rr, tw in self.sparks:
            ang = p0 + q(0.4) * t
            b = 0.5 + 0.5 * math.sin(q(5) * t + tw)
            if b < 0.35:
                continue
            col = hexc((255, 200 + 55 * b, 120 + 100 * b))
            x, y = cx + math.cos(ang) * self.D / 2 * rr, cy + math.sin(ang) * self.D / 2 * rr
            out.append(f'<text class="s" x="{x:.0f}" y="{y + 5:.0f}" fill="#{col}" fill-opacity="{min(1, ah * 2) * b:.1f}">'
                       f'{"*" if b > 0.8 else "+"}</text>')
        return "".join(out)


def make_santa_hat(pg, width):
    S, bw, bh = 3, 300, 260
    s = pg.Surface((bw * S, bh * S), pg.SRCALPHA)

    def Pts(pts):
        return [(x * S, y * S) for x, y in pts]

    cone = [(32, 205), (55, 150), (88, 98), (132, 58), (185, 34), (232, 40), (264, 66),
            (282, 104), (290, 150), (272, 132), (254, 102), (228, 82), (214, 112), (238, 205)]
    pg.draw.polygon(s, (205, 26, 38), Pts(cone))
    shade = [(185, 34), (232, 40), (264, 66), (282, 104), (290, 150), (272, 132), (254, 102),
             (228, 82), (214, 112), (238, 205), (196, 205), (196, 120), (205, 70)]
    pg.draw.polygon(s, (150, 14, 26), Pts(shade))
    pg.draw.lines(s, (240, 80, 80), False, Pts([(62, 175), (82, 128), (110, 92), (150, 62)]), 7 * S)
    rng = np.random.default_rng(5)
    pg.draw.rect(s, (246, 246, 250), pg.Rect(18 * S, 180 * S, 244 * S, 56 * S), border_radius=28 * S)
    for _ in range(70):
        x, y = rng.uniform(22, 258), rng.choice([rng.uniform(178, 190), rng.uniform(226, 238)])
        r = rng.uniform(8, 14)
        c = 255 if y < 200 else 228
        pg.draw.circle(s, (c, c, c + 3 if c < 252 else 255), (int(x * S), int(y * S)), int(r * S))
    for _ in range(26):
        a, rr = rng.random() * TAU, rng.uniform(14, 26)
        pg.draw.circle(s, (250, 250, 252), (int((288 + math.cos(a) * rr * 0.6) * S), int((156 + math.sin(a) * rr * 0.6) * S)),
                       int(rng.uniform(10, 15) * S))
    pg.draw.circle(s, (255, 255, 255), (int(284 * S), int(150 * S)), int(18 * S))
    return pg.transform.smoothscale(s, (width, int(width * bh / bw)))


# ═════════════════════════════════════════════════════════════ SVG
def hexc(rgb):
    return "".join("%02x" % int(min(255, v)) for v in rgb)


CLS = [f"{i:x}" for i in range(128)]                                  # 팔레트 색 = CSS 클래스 .c0 ~ .c7f


def make_palette(rgbs):
    """모든 프레임의 글자 색을 len(CLS) 색 팔레트로."""
    px = np.concatenate([c.reshape(-1, 3) for c in rgbs])
    px = np.clip(px[px.max(1) >= 8], 0, 255).astype(np.uint8)
    im = Image.fromarray(px[None]).quantize(len(CLS), kmeans=3)
    return np.array(im.getpalette()[:3 * len(CLS)], float).reshape(-1, 3)


def layer(idx, rgb, pal, cw, ch, x0, y0, glow=None):
    """글자 칸 → 팔레트 색마다 <text> 하나. 글자는 x/y 목록으로 칸에 정확히 꽂는다(폰트 폭과 무관).
    프레임당 요소가 수십 개뿐이라 브라우저가 가볍게 그린다."""
    idx = np.where(rgb.max(2) >= 8, idx, 0)
    k = ((rgb[..., None, :] - pal) ** 2).sum(-1).argmin(-1)
    glow = np.zeros(idx.shape, bool) if glow is None else glow
    base = round(ch * 0.78)

    def texts(mask):
        out = []
        for c in np.unique(k[mask]):
            r, cc = np.nonzero(mask & (k == c))
            txt = escape("".join(chr(32 + v) for v in idx[r, cc]), quote=False)
            d = np.diff(r) * ch                                         # 같은 줄이면 0, 끝의 0 들은 생략 가능
            dy = " ".join(map(str, d[:np.flatnonzero(d)[-1] + 1])) if d.any() else ""
            out.append(f'<text class="c{CLS[c]}" x="{" ".join(str(x0 + v * cw) for v in cc)}" '
                       f'y="{y0 + r[0] * ch + base}"' + (f' dy="0 {dy}"' if dy else "") + f'>{txt}</text>')
        return "".join(out)

    lit = texts((idx > 0) & glow)
    return texts((idx > 0) & ~glow) + (f'<g filter="url(#glow)">{lit}</g>' if lit else "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--face", help="얼굴 사진 (없으면 배지 없이)")
    ap.add_argument("--face-box", help="사진에서 얼굴 영역 x0,y0,x1,y1")
    ap.add_argument("--handle", default="@htjworld")
    ap.add_argument("--message", default="MERRY CHRISTMAS")
    ap.add_argument("--out", default="christmas.svg")
    args = ap.parse_args()

    scene, sky = Scene(), Sky()
    badge = None
    if args.face:
        import pygame as pg
        pg.init()
        box = tuple(int(v) for v in args.face_box.split(",")) if args.face_box else None
        badge = FaceBadge(pg, args.face, box)

    n_intro = round(INTRO * FPS)
    times = [i / FPS for i in range(n_intro)] + [INTRO + j * P / N_LOOP for j in range(N_LOOP)]
    grids = []
    for t in times:
        gch, gcol, gem = frame_grid(scene, sky, t, args.message)
        grids.append((gch, gcol, gem >= 0.4, badge.grid(t, ring=True, face=t < INTRO) if badge else None))
    sgrid = badge.grid(INTRO, ring=False) if badge else None      # 루프 동안 고정: 얼굴+모자
    pal = make_palette([g[1][g[0] > 0] for g in grids] + ([sgrid[1][sgrid[0] > 0]] if badge else []))

    # 안 보이는 프레임은 display:none 으로 아예 빼야 안 버벅인다 (opacity:0 은 숨긴 프레임까지 매 틱 다시 계산).
    # SMIL <set>/<animate> 는 README 의 <img> 안에서도 모든 브라우저가 돌린다.
    def shown(i, t):
        if i < n_intro:                                           # 인트로: 한 번
            return f'<set attributeName="display" to="inline" begin="{t:.1f}s" dur="{1.02 / FPS:.3f}s"/>'
        return (f'<animate attributeName="display" values="inline;none" keyTimes="0;{1.02 / N_LOOP:.5f}" '
                f'calcMode="discrete" dur="{P:.4f}s" begin="{t:.4f}s" repeatCount="indefinite"/>')

    tree, over = [], []                       # 프레임별: 트리층 / 배지층(원판 위)
    for i, (t, (gch, gcol, glow, bgrid)) in enumerate(zip(times, grids)):
        tree.append(f'<g display="none">{shown(i, t)}{layer(gch, gcol, pal, CW, CH, 0, 0, glow)}</g>')
        if badge:
            b = ((badge.disc(t) if t < INTRO else "") + badge.sparkles(t)
                 + f'<g class="bf">{layer(*bgrid, pal, badge.CW, badge.CH, badge.ox, badge.oy)}</g>')
            over.append(f'<g display="none">{shown(i, t)}<g class="bob">{b}</g></g>')

    static_disc = static_face = ""
    if badge:
        on = f'<set attributeName="display" to="inline" begin="{INTRO}s"/>'
        static_disc = f'<g display="none">{on}<g class="bob">{badge.disc(INTRO)}</g></g>'
        static_face = (f'<g display="none">{on}<g class="bob"><g class="bf">'
                       f'{layer(*sgrid, pal, badge.CW, badge.CH, badge.ox, badge.oy)}</g></g></g>')

    css = (f"text{{font:bold 13px Consolas,Menlo,'DejaVu Sans Mono',monospace}}"
           f".bf text{{font-size:9px}}.s{{font-size:16px;text-anchor:middle}}"
           + "".join(f".c{c}{{fill:#{hexc(v)}}}" for c, v in zip(CLS, pal))
           + f".bob{{animation:bob {math.pi / 2.2:.3f}s ease-in-out infinite alternate}}"
           f"@keyframes bob{{from{{transform:translateY(-3px)}}to{{transform:translateY(3px)}}}}")
    nl = "\n"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {ART_H}" width="{W}" height="{ART_H}">
<style>{css}</style>
<defs><linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050712"/><stop offset="1" stop-color="#0e1224"/></linearGradient>
<radialGradient id="vg" cx=".5" cy=".4" r=".75"><stop offset=".6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".45"/></radialGradient>
<filter id="glow" x="-5%" y="-5%" width="110%" height="110%"><feGaussianBlur stdDeviation="4"/><feMerge><feMergeNode/><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>
<rect width="{W}" height="{ART_H}" fill="url(#bg)"/><rect width="{W}" height="{ART_H}" fill="url(#vg)"/>
{nl.join(tree)}
{static_disc}
{nl.join(over)}
{static_face}
<text x="16" y="{(ROWS - 3) * CH + 11}" fill="#b0a8c4">{escape(args.handle)}</text>
</svg>
"""
    open(args.out, "w", encoding="utf-8").write(svg)
    print(f"{args.out}: {len(times)} frames (intro {INTRO}s + loop {P:.2f}s), {len(svg) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
