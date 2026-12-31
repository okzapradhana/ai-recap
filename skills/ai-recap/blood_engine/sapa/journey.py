import ctypes as ct, random, sys
from math import *
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache

cv2.setNumThreads(1)
wind = np.loadtxt("growth.dat")
assert wind.shape == (1455, 5)
lib = ct.CDLL("./mesh.dylib")
lib.render.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_int, ct.c_void_p]
lib.render.restype = None


def ease(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def step(a, b):
    return ease((t - a) / (b - a))


def bump(a, w):
    return exp(-(((t - a) / w) ** 2))


def ball(p, size, col, r=0, yaw=0, pitch=0, n=10, lit=0):
    rows.append((0, n, col, lit, *p, *size, r, yaw, pitch))


def tube(a, b, r, s, col, n=8, lit=0):
    rows.append((1, n, col, lit, *a, *b, r, s, 0))


def tri(a, b, c, col, lit=0):
    rows.append((2, 0, col, lit, *a, *b, *c))


def chain(points, col):
    for a, b in zip(points, points[1:]):
        tube(a[:3], b[:3], a[3], b[3], col)


def ground():
    R = random.Random(66)
    U = R.uniform
    last = None
    for k, (radius, height) in enumerate(
        [(1, 884), (1.015, 931), (0.81, 1002), (0.52, 1060), (0.24, 1108), (0.02, 1150)]
    ):
        ring = []
        for i in range(26):
            q = tau * (i + 0.28 * k) / 26
            v = radius * U(0.94, 1.05)
            ring.append(
                (
                    540 + v * 421 * cos(q),
                    height + U(-7, 7) * (1 + k * 0.65),
                    v * 308 * sin(q),
                )
            )
        for i, a in enumerate(ring):
            b = ring[i - 1]
            if not k:
                tri(a, b, (540, 872, 0), R.choice([0x809D38, 0x668F37, 0x83A544]))
            else:
                for p in [(a, b, last[i]), (last[i], last[i - 1], b)]:
                    tri(
                        *p,
                        R.choice(
                            (
                                [0x487539, 0x35653C, 0x678330]
                                if k == 1
                                else [0x3C3045, 0x513644, 0x292A42, 0x58404A, 0x36324A]
                            )
                        ),
                    )
        last = ring
    for i in range(116):
        q = U(0, tau)
        x = 540 + 407 * cos(q)
        z = 295 * sin(q)
        ball(
            (x, 895 + U(-8, 14), z),
            (U(16, 54), U(14, 35), U(20, 44)),
            R.choice([0x567E36, 0x83A531, 0x456630, 0x799632]),
            n=6,
        )
        if i % 5 == 0:
            a = x, 903, z
            for j in range(R.randrange(4, 12)):
                b = x + sin(j * 0.7 + i) * 10, 919 + j * 12, z * 1.06
                tube(a, b, 2, 1, 0x435C35)
                ball(b, (7, 11, 4), 0x619049, sin(j), n=6)
                a = b
    for i in range(1350):
        q = U(0, tau)
        v = sqrt(U(0.08, 1))
        x = 540 + 411 * v * cos(q)
        z = 292 * v * sin(q)
        y = 873 + 13 * v
        h = U(9, 38) * (0.5 if z > 60 and v < 0.86 else 1)
        g = wind[max(0, min(1454, int(I - (x - 120) / 53))), 0]
        lean = 0.22 * sin(x * 0.057 + 3 * t + z * 0.014) + g * 0.66 + U(-0.25, 0.25)
        tri(
            (x - 3, y, z),
            (x + 3, y, z),
            (x + h * lean, y - h / (1 + 0.33 * lean**2), z + 4),
            R.choice([0xACC645, 0x8EB934, 0x457733, 0xC4CB51, 0x568436]),
        )
        if i % 22 == 0:
            ball(
                (x + h * lean, y - h, z),
                (4, 5, 4),
                R.choice([0xFFCD63, 0xFF9078, 0xFFFFB6]),
                n=6,
                lit=0.6,
            )
    if T < 13.5:
        return
    for i in range(14):
        q = i * 2.4
        chain(
            [
                (540, 818, 0, 43),
                (540 + cos(q) * 63, 858, sin(q) * 60, 20),
                (540 + cos(q) * 143, 880, sin(q) * 116, 3),
            ],
            0x663C36,
        )


def tree():
    global perch
    R = random.Random(37)
    U = R.uniform
    bark = 0x794235
    chain(
        [
            (540, 886, 0, 76),
            (512, 796, 4, 54),
            (539, 682, 0, 46),
            (506, 602, -7, 38),
            (550 + sw * 0.5, 502, -21, 31),
            (530 + sw, 365, -24, 17),
            (565 + sw, 269, -12, 5),
        ],
        bark,
    )
    # An open fork at right keeps the acrobat clear of the crown
    perch = (753 + sw * 0.58, 568 + load + 6 * sin(t * 3) + 4 * gust, 40)
    px, py, pz = perch
    chain(
        [
            (524, 664, 0, 33),
            (610 + sw * 0.24, 588 + load * 0.24, 18, 24),
            (px, py, 40, 17),
            (px + 96, py - 38, 25, 9),
            (px + 133, py - 102, 17, 2),
        ],
        bark,
    )
    centers = [
        (232, 493, -28),
        (307, 391, 16),
        (407, 314, -8),
        (519, 249, -68),
        (609, 303, -95),
        (683, 361, -128),
        (431, 457, -73),
        (347, 515, -104),
        (540, 388, 33),
        (873, 508, -150),
        (268, 560, -111),
    ]
    for i, (x, y, z) in enumerate(centers):
        x += sw * (0.75 + 0.24 * sin(i)) + sin(2 * t + i) * 5
        y += 5 * sin(i + 2 * t) + gust * (i % 3) * 4
        a = (
            (524, 625, -12, 26)
            if i in (0, 1, 7, 10)
            else (542 + sw * 0.6, 481, -33, 21)
        )
        if i == 9:
            a = px + 65, py - 26, 28, 10
        m = (a[0] * 0.48 + x * 0.52, a[1] * 0.65 + y * 0.35, z * 0.48, 14)
        chain([a, m, (x, y, z, 6)], bark)
        gold = [0xF98324, 0xFFB324, 0xF45522, 0xF8C834, 0xE95127]
        teal = [0x168E92, 0x15BCB2, 0x219C98, 0x43D4B4, 0x22717E]
        green = (
            [0x9FB92F, 0xC4CA46, 0x659627, 0xBBC933, 0x74A330]
            if i in (0, 1, 2, 3, 6, 7, 10)
            else [0x14855C, 0x43B569, 0x249657, 0x79CA48, 0x318659]
        )
        palette = gold if i in (0, 1, 2, 3, 6, 7, 10) else teal
        palette = [blendcolor(g, c, S(22, 25.5)) for g, c in zip(green, palette)]
        for j in range(10):
            q = j * 2.4
            r = U(10, 91) * (0.62 if i == 9 else 1)
            X = x + r * cos(q) + 4 * sin(4 * t + i + j)
            Y = y + r * 0.55 * sin(q)
            Z = z + U(-35, 52)
            tube(m[:3], (X, Y, Z), 6, 1, bark, n=5)
            col = R.choice(palette)
            ball(
                (X, Y, Z),
                (U(37, 73), U(26, 55), U(37, 60)),
                col,
                U(-0.45, 0.45) + gust * 0.1,
                n=8,
            )
            for h in range(8):
                angle = U(0, tau)
                l = U(34, 68)
                ball(
                    (X + l * cos(angle), Y + l * 0.74 * sin(angle), Z + U(10, 62)),
                    (U(8, 20), U(4, 9), 5),
                    R.choice(palette),
                    angle + 0.32 * sin(5 * t + h + i) + gust * 0.42,
                    pitch=sin(t * 5 + j),
                    n=6,
                )
        if i in (0, 1, 4, 6, 7, 9):
            vfruit = wind[I, 4] if T < 22 else 1
            for k in range(3 if i in (4, 9) else 4):
                a = x - 42 + k * 26, y + 23, z + 46
                b = (
                    a[0] + 8 * sin(3 * t + i + k) + sw * 0.51,
                    a[1] + vfruit * (54 + 16 * cos(i + k)),
                    a[2],
                )
                reach = S(18.1, 18.98) - S(21.41, 22.52) if i == 9 else 0
                a = tuple(np.array(a) * (1 - reach) + np.array([753, 312, -12]) * reach)
                b = tuple(
                    np.array(b) * (1 - reach)
                    + np.array(
                        [
                            875 + k * 34 + 13 * sin(3 * T + k),
                            323 + vfruit * 58 + k * 27,
                            116,
                        ]
                    )
                    * reach
                )
                tube(a, b, 2, 1, bark)
                radius = (wind[I, 4] if T < 22 else 1) * (
                    1 + reach * (1.6 if k == 0 else 0.67)
                )
                ball(
                    b,
                    (11 * radius, 14 * radius, 11 * radius),
                    0xEA2246 if k % 3 else 0xFFAD22,
                    lit=0.24,
                )
        for j in range(3 + (i == 3)):
            q = j * 2.1 + i * 0.71
            X = x + cos(q) * 76
            Y = y + sin(q) * 49
            Z = z + 112
            opening = step(
                10.25 + (i * 7 + j * 3) % 23 * 0.097,
                11.57 + (i * 7 + j * 3) % 23 * 0.097,
            )
            if opening:
                for k in range(5):
                    a = q + k * tau / 5
                    v = opening * 16
                    ball(
                        (X + v * cos(a), Y + v * sin(a), Z + 6),
                        (17 * opening, 10 * opening, 5 * opening),
                        0xFF90B5 if j else 0xFFCD63,
                        a,
                        pitch=1.4 * (1 - opening),
                        n=8,
                        lit=0.72,
                    )
                ball((X, Y, Z + 12), (8 * opening,) * 3, 0xFFF6A8, n=8, lit=1)


ink = 0x1B1222
cream = 0xFFECC5


def face(x, y, z, kind, turn, tilt, blink, alert):
    attend = attention[kind]
    reply = answers[kind]
    turn += ([-0.77, 0.21, -0.53][kind] - turn) * attend
    tilt += ([-0.05, 0.16, -0.22][kind] - tilt) * attend + 0.14 * reply * sin(10 * t)
    blink = max(blink, blink_reply[kind])
    alert += 0.23 * attend
    y += [10, 8, 8][kind] * reply
    x += [-15, 5, -7][kind] * attend
    shock = min(
        1,
        sum(
            bump(at, 0.23)
            for at in [[4.89, 6.34, 8.16], [5.3, 6.19, 8.12], [6.22, 6.54, 8.19, 8.59]][
                kind
            ]
        ),
    )
    alert = min(1, 0.38 * alert + shock)
    tilt += [-0.34, 0.31, -0.29][kind] * shock
    turn *= 1 - 0.72 * shock
    scale = 1.035 + 0.125 * shock
    fox = kind == 0
    ko = kind == 1
    col = [0xFF6816, 0x96ABBA, 0x984322][kind]

    def P(a, b, c):
        a, b, c = a * scale, b * scale, c * scale
        pitch = [0.035, 0.23, 0.24][kind] * attend + 0.07 * reply
        b, c = b * cos(pitch) + c * sin(pitch), c * cos(pitch) - b * sin(pitch)
        X = a * cos(turn) + c * sin(turn)
        return (
            x + X * cos(tilt) - b * sin(tilt),
            y + X * sin(tilt) + b * cos(tilt),
            z + c * cos(turn) - a * sin(turn),
        )

    def B(p, s, c, r=0, l=0.24):
        ball(P(*p), tuple(scale * j for j in s), c, r + tilt, turn, n=12, lit=l)

    B((0, 0, 0), (56, 47, 44), col)
    for d in [-1, 1]:
        if fox:
            v = 22 * alert - 28 * bump(4.78, 0.12) + 4 * sin(4 * t) + 6 * gust
            tube(P(d * 32, -26, 0), P(d * (52 + v), -82 + v, 1), 24, 2, col)
            tri(
                P(d * 20, -35, 22),
                P(d * 47, -29, 18),
                P(d * (51 + v), -73 + v, 7),
                0x632638,
            )
            B((d * 24, 19, 24), (32, 16, 17), cream, -d * 0.36)
        elif ko:
            lag = (
                9 * step(5.46, 5.78)
                - 9 * step(12.68, 13.14)
                + 22 * bump(8.26, 0.13)
                + d * 22 * bump(13.56, 0.064)
            )
            B((d * 51, -26 + lag, 0), (29, 32, 21), col)
            B((d * 52, -25 + lag, 12), (22, 23, 14), 0xFCD2C9)
        else:
            B((d * 52, -4, -2), (20, 20, 14), col)
            B((d * 54, -4, 7), (14, 14, 10), 0xF69968)
            B((d * 17, -2, 32), (26, 30, 15), 0xFFBC77)
        h = (10 + 8 * alert) * (1 - 0.94 * blink)
        Z = 48 if kind == 2 else 42
        B((d * 22, -5, Z), (9 + 5 * alert, h, 6), 0xFFF9DC, l=0.97)
        pupil = 8 - 2 * alert
        ex = d * 22 + 3 * alert * sin(8 * t + kind)
        B((ex, -5 - 3 * alert, Z + 5), (pupil, h * (0.98 - 0.43 * alert), 5), ink, l=1)
        if blink < 0.6:
            B((ex - 2, -8 - 3 * alert, Z + 10), (2.5, 2.5, 2), 0xFFFFFF, l=1)
        tube(
            P(d * 14, -24 - alert * 8, Z),
            P(d * 29, -21 - alert * 5, Z - 4),
            3.6,
            2.3,
            ink,
        )
    if ko:
        B((0, 9, 44), (12, 17, 9), 0x241C29)
        for sign in (-1, 1):
            tube(P(0, 28, 39), P(9 * sign, 24, 40), 2.3, 1.6, ink, lit=1)
    elif fox:
        B((0, 22, 39), (22, 15, 21), cream)
        B((0, 16, 59), (10, 7, 7), ink)
        for sign in (-1, 1):
            tube(P(0, 29, 51), P(11 * sign, 24, 51), 2.2, 1.6, ink, lit=1)
        if alert > 0.3:
            B((0, 33 + 9 * alert, 60), (8 * alert, 4 * alert, 3), 0xFF7579, l=0.94)
    else:
        B((0, 20, 39), (30, 18, 14), 0xFFBC77)
        smile = step(11.3, 12.48)
        B((0, 23, 53), (10 + 6 * alert, 3 + 15 * alert, 5), ink)
        for sign in [-1, 1]:
            tube(
                P(0, 23, 54), P(sign * (8 + 6 * smile), 23 - 6 * smile, 53), 2, 1.6, ink
            )


def animals():
    # fox changes bearing through depth. Paw travel follows distance.
    x = (
        303
        + 502 * step(5.23, 6.48)
        - 537 * step(6.84, 8.24)
        + 419 * step(8.7, 10.29)
        + 38 * step(10.32, 10.76)
    )
    speed = 3.9 * sum(
        (
            max(0, v * (1 - v))
            for v in [(t - 5.23) / 1.25, (t - 6.84) / 1.4, (t - 8.7) / 1.59]
        )
    )
    angle = pi * (step(6.35, 6.86) - step(8.15, 8.7) + step(10.33, 11.22))
    D = cos(angle)
    A = sin(angle)
    z = 155
    distance = S(0.24, 2) - 0.85 * S(6.5, 8.8)
    walking = S(0.22, 0.67) - S(1.55, 2.12) + S(6.45, 6.91) - S(8.39, 8.96)
    speed += 0.59 * walking
    phase = tau * (x / 188 + 0.5 * step(10.3, 10.73) + distance * 1.22)
    skid = bump(6.38, 0.23) + bump(8.18, 0.21)
    low = 26 * bump(5.15, 0.16) + 20 * skid + 11 * bump(10.34, 0.24)
    y = 820 + 13 * step(11, 12.28) + low + speed * 8 * cos(phase * 2) + 2 * sin(t * 4)

    spring = 38 * bump(4.89, 0.135)
    y -= spring

    def P(a, b, c=0):
        return x + D * a - A * c, y + b, z + A * a + D * c

    orange = 0xF56012
    ball((x, 878, z), (102, 5, 50), 0x384431, yaw=-angle)
    tail = [(*P(-50, 0), 17)]
    for i in range(1, 10):
        v = i / 9
        tail.append(
            (
                *P(
                    -50 - 126 * v,
                    33 * sin(v * pi)
                    - 61 * v * v
                    + v
                    * (
                        20 * sin(t * 3 - v * 2)
                        + 28 * speed
                        + 13 * gust
                        + 37 * step(11, 12.88)
                        - answers[0] * (58 + 24 * sin(t * 10))
                    ),
                    21 * sin(t * 2 + v),
                ),
                4 + 34 * sin(pi * v) ** 0.7,
            )
        )
    chain(tail[:8], orange)
    chain(tail[7:], cream)
    for d in [-1, 1]:
        for side in [-1, 1]:
            q = phase + d * 1.54 + side * 0.85
            # Linear support phase, smooth airborne return
            stride = (q / tau) % 1
            sweep = (
                38 - 188 * stride
                if stride < 0.4
                else -37.2 + 75.2 * ease((stride - 0.4) / 0.6)
            )
            dx = 42 * d + ease(speed / 0.49) * sweep * D + d * 24 * skid
            foot = P(
                dx,
                876
                - y
                - spring * 0.75
                - 34 * speed * sin(pi * max(0, stride - 0.4) / 0.6) ** 1.4,
                side * 23,
            )
            if d == 1 and side == -1:
                r = answers[0]
                foot = P(
                    dx + r * (39 + 9 * sin(t * 15)),
                    876 - y - r * (36 + 9 * cos(15 * t)),
                    side * 29,
                )
            knee = P(dx * 0.65 - d * 10, 24 - 10 * speed * cos(q), side * 22)
            tube(P(d * 39, 0, side * 19), knee, 19, 11, orange)
            tube(knee, foot, 11, 7, 0x502632)
            ball(foot, (14, 8, 10), 0x361F2D)
    ball(P(0, 0), (75, 36, 35), orange, yaw=-angle, n=12)
    ball(P(48, -7), (34, 43, 34), cream)
    look = (
        0.24 * sin(T * 2.5) * (1 - S(12, 13))
        + 0.42
        + 0.49 * step(1.17, 1.9)
        - 0.64 * step(3.74, 4.4)
        + 0.54 * speed
    )
    face(
        *P(59, -41 + low * 0.37 + 3 * sin(t * 3), 4),
        0,
        D * look,
        -0.24 * D * step(1.1, 1.9) + 0.22 * D * skid - 0.30 * D * step(11.32, 12.84),
        max(bump(a, 0.066) for a in [0.62, 3.8, 6.39, 10.65, 12.64]),
        storm,
    )
    foxend = len(rows)
    # koala
    hold = step(5.24, 5.53) - step(12.42, 13.09)
    climb = step(0.34, 1.96)
    X = 470 + 18 * hold + hold * 4.4 * sin(39 * t)
    Y = (
        702
        - 53 * climb
        + 3 * sin(t * 4)
        + 6 * hold * sin(t * 21)
        - 32 * bump(8.13, 0.14)
        - 13 * bump(5.37, 0.23)
    )
    ball((X, Y + 51, 42), (43, 60, 37), 0x8699A9)
    ball((X + 8, Y + 57, 65), (30, 45, 24), 0xE2DFD5)
    for i in [-1, 1]:
        a = X + i * 30, Y + 34, 64
        b = (
            518 + 24 * hold + i * 26,
            Y + 42 + i * (21 - 12 * hold) + 10 * sin(t * 4) * (1 - climb),
            94,
        )
        if i < 0:
            v = answers[1]
            b = tuple(
                np.array(b) * (1 - v)
                + np.array([X - 101 + 12 * sin(t * 15), Y + 3 + 13 * cos(t * 15), 130])
                * v
            )
        tube(a, b, 14, 11, 0x9CAEBD)
        ball(b, (14, 13, 11), 0xB6C4CE)
        ball((X + 12 + i * 27, Y + 93, 70), (18, 16, 14), 0x718799)
    face(
        X - 9,
        Y,
        86,
        1,
        0.28 - 0.52 * step(2, 2.55) + 0.53 * hold + 0.47 * step(12.43, 13.35),
        -0.17 + 0.19 * hold + 0.14 * bump(13.64, 0.09),
        max(bump(a, 0.08) for a in [1, 4.2, 7.9, 12.49, 13.56]),
        hold,
    )
    koend = len(rows)
    # spring on loaded branch
    X, Y, Z = perch
    jump = 0
    for start, end in [(181, 205), (238, 268)]:
        v = (f - start) / (end - start)
        jump += max(0, 4 * v * (1 - v))
    reach = step(2, 2.84) - step(3.86, 4.32) + S(18.48, 19.56) - S(20.5, 21.8)
    crouch = sum(bump(a, 0.15) for a in [5.92, 6.91, 7.8, 9.04])
    X += jump * 34
    Y -= jump * 185 + 19
    Z += 23
    torso = Y - 54 + crouch * 23 + step(10.06, 11.23) * 19 + 3 * sin(3 * t)
    brown = 0x853D24
    tail = []
    for i in range(19):
        a = i / 18 * 5.8
        tail.append(
            (
                X - 22 - 19 * a - 18 * sin(a) + 29 * cos(a) * ease(a / 3),
                torso + 32 + 44 * sin(a - 1) + 31 + 10 * sin(t * 4 - a),
                Z + 25,
                9 - i * 0.21,
            )
        )
    chain(tail, brown)
    ball((X, torso, Z), (34, 48, 29), brown)
    ball((X, torso + 4, Z + 15), (25, 35, 20), 0xFFAF69)
    for d in [-1, 1]:
        a = X + d * 16, torso + 16, Z
        b = X + d * (34 + 16 * crouch), torso + 28, Z + 14
        c = X + d * (23 + 19 * jump), Y - 7 - jump * 17, Z + 8
        chain([(*a, 13), (*b, 10), (*c, 8)], brown)
        ball(c, (17, 9, 12), 0xFFAE66)
        v = reach if d > 0 else reach * 0.14
        h = jump + 0.23 * storm + 0.38 * bump(6.15, 0.14) + 0.38 * bump(8.2, 0.12)
        a = X + d * 25, torso - 17, Z
        b = X + d * (43 + 29 * v + 24 * h), torso + 12 - 45 * v - 52 * h, Z + 10
        c = (
            X + d * (41 + 65 * v + 47 * h),
            torso + 38 - 130 * v - 114 * h + 11 * h * sin(17 * t + d),
            Z + 19,
        )
        if d == 1:
            v = answers[2]
            b = tuple(
                np.array(b) * (1 - v) + np.array([X + 63, torso - 35, Z + 19]) * v
            )
            c = tuple(
                np.array(c) * (1 - v)
                + np.array(
                    [X + 92 + 21 * sin(16 * t), torso - 92 + 11 * cos(16 * t), Z + 42]
                )
                * v
            )
        chain([(*a, 11), (*b, 9), (*c, 7)], brown)
        ball(c, (13, 14, 11), 0xFFB46B)
        if d > 0 and 1.4 < t < 4.5:
            l = step(2.92, 3.64)
            ball(
                (
                    c[0] + 16 + 117 * l + 56 * (1 - v),
                    c[1] - 45 - 116 * l + 14 * sin(6 * t),
                    c[2] + 14,
                ),
                (30, 13, 5),
                0xFFC340,
                t * 4,
                pitch=t * 6,
                lit=0.4,
            )
    face(
        X + 15 * reach,
        torso - 64,
        Z + 13,
        2,
        0.57 * reach - 0.33 * step(10, 11),
        -0.14 + 0.43 * sin(t * 9) * jump + 0.25 * reach,
        max(bump(a, 0.067) for a in [1.55, 3.61, 6.91, 9.08, 11.8]),
        min(1, storm + jump),
    )
    return foxend, koend
    if 13.14 < t < 13.53:
        ball((408, 459 + 1160 * (t - 13.14) ** 2, 110), (5, 9, 5), 0xBCEDFF, lit=0.9)


def air():
    R = random.Random(745)
    U = R.uniform
    for i in range(8):
        born = [-3, 3, 7, 12, 21][min(i, 4)]
        if T < born:
            continue
        if i >= 5 and t < 4.44:
            continue
        d = (-1) ** i
        v = step(4.53 + i * 0.043, 5.63 + i * 0.09)
        u = step(9.65 + i * 0.19, 11.94 + i * 0.22)
        a = t * (0.45 + i * 0.011) + i * 0.86
        x = 540 + 390 * sin(a) + d * v * (1 - u) * (470 + 145 * sin(i + 3 * t))
        y = (
            185
            + 76 * cos(a * 1.67)
            + 33 * sin(a * 4)
            + v * (1 - u) * (230 + 180 * sin(t * 3 + i))
        )
        z = -110 + 120 * cos(a)
        y += (345 - 250 * S(4, 13)) * (1 - S(11, 13)) + 430 * (S(born, born + 1.38) - 1)
        if i >= 5:
            z -= 470 * (1 - u)
            y -= 380 * (1 - step(4.44, 5.26))
        heading = 1.35 * tanh(4 * cos(a)) * (1 - v + u) + d * 1.35 * (v - u)
        if i == 0:
            heading -= 2.35 * (step(0.54, 0.95) - step(1.9, 2.57))
        D = sin(heading)
        A = cos(heading)

        def P(l, b, w):
            return x + l * D + w * A, y + b, z + l * A - w * D

        s = 1.27 if i == 0 else 0.86
        q = t * (16 + 2 * i) + i * 3
        ball(P(0, 0, 0), (13 * s, 12 * s, 26 * s), 0x3B3958, yaw=heading)
        ball(P(17 * s, -6, 0), (10 * s, 11 * s, 11 * s), 0x292344)
        tube(P(24 * s, -5, 0), P(38 * s, -4, 0), 5, 0, 0xFFB645)
        for k in [-1, 1]:
            ball(P(20 * s, -9, k * 9 * s), (2, 2, 2), cream, lit=1)
            b = P(1, -29 * s * sin(q), k * 28 * s)
            c = P(-22 * s, -47 * s * sin(q - 0.8), k * 50 * s)
            tri(P(13, 0, 0), P(-18, 0, 0), b, 0x343357)
            tri(b, P(-18, 0, 0), c, 0x201E39)
            tri(P(-12, 0, 0), P(-38 * s, 2, k * 10), P(-28, 0, 0), ink)
    if T < 18:
        return
    global actor_end
    actor_end = len(rows)
    for i in range(18):
        d = (-1) ** i
        v = U(0, 1)
        w = U(45, 110)
        a = i * 3 + t * U(3, 7)
        x = (U(0, 1550) + d * t * w + drift * 4 + 58 * sin(a * 0.47)) % 1550 - 225
        y = (v * 1300 + w * t + 35 * sin(a * 0.71) - 48 * gust) % 1300 - 100
        z = U(-225, -110) if 350 < y < 915 else U(-196, 350)
        size = U(7, 19) * ease((1130 - y) / 230) * ease((y - 45) / 190)
        ball(
            (x, y, z),
            (size, size * 0.43, 1.8),
            0xFFB023 if d == 1 else 0x44E7D8,
            a * 0.65,
            pitch=a,
            n=6,
            lit=0.46,
        )
    for x, y, time in [(206, 678, 4.99), (589, 553, 8.15), (894, 362, 6.12)]:
        s = bump(time, 0.26)
        if s > 0.04:
            Y = y - 73 * (t - time)
            tube(
                (x, Y, 160),
                (x + 10 * s, Y - 42 * s, 160),
                4 * s,
                9 * s,
                0xFF654A,
                lit=1,
            )
            ball((x - 3, Y + 11, 160), (6 * s,) * 3, 0xFFDF83, lit=1)


def rgb(v):
    return np.array([v >> 16, (v >> 8) & 255, v & 255], float)


def mix(a, b, c):
    return tuple(
        np.clip(
            rgb(a) * (1 - storm - night) + rgb(b) * storm + rgb(c) * night, 0, 255
        ).astype(int)
    )


def sky():
    R = random.Random(793)
    U = R.uniform
    pal = np.array(
        [
            mix(*r)
            for r in [
                (0x713976, 0x0D1029, 0x121347),
                (0xFA6561, 0x322952, 0x234796),
                (0xFFB05E, 0x5B527E, 0x5274CE),
                (0xFFDC85, 0x9382A6, 0xFF92AB),
                (0xF78968, 0x656691, 0x6474B7),
                (0x301836, 0x121435, 0x171B47),
                (0x140F24, 0x100F22, 0x090D27),
            ]
        ]
    )
    if T < 25.5:
        dawn = np.array(
            [
                rgb(c)
                for c in [
                    0x7155A2,
                    0xD794A2,
                    0xFFC588,
                    0xFFF2BF,
                    0xDDA896,
                    0x30263C,
                    0x140F26,
                ]
            ]
        )
        day = np.array(
            [
                rgb(c)
                for c in [
                    0x255574,
                    0x53ABCF,
                    0x97E0DF,
                    0xFFEB98,
                    0xD98D77,
                    0x24243B,
                    0x17122B,
                ]
            ]
        )
        noon = dawn + (day - dawn) * S(0.8, 9)
        pal = noon + (pal - noon) * S(18, 25.5)
    if T > 39:
        pal = pal * (1 - 0.48 * S(39.5, 46))
    y, x = np.mgrid[0:192:1, 0:108:1] * 10
    arr = np.stack(
        [np.interp(y, [0, 310, 585, 782, 955, 1270, 1920], c) for c in pal.T], axis=-1
    )
    sx = 876 + pan * 0.14
    sy = 721 - 469 * S(-1, 11) + 347 * S(14, 25.5)
    my = 357 - 169 * S(39.5, 48.5)
    for X, Y, s, h, c in [
        (sx, sy, 236, 1 - storm - night, [58, 88, 62]),
        (152, my, 179, night, [67, 115, 129]),
        (184 if t < 5 or t > 7 else 851, 360, 540, flash, [151, 175, 203]),
    ]:
        arr += np.exp(-((x - X) ** 2 + (y - Y) ** 2) / s**2)[..., None] * h * c
    img = Image.fromarray(
        cv2.resize(
            np.clip(arr, 0, 255).astype("uint8"),
            (1080, 1920),
            interpolation=cv2.INTER_LINEAR,
        )
    )
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(130):
        X, Y = U(0, 1080), U(62, 605)
        s = U(0.7, 2.6)
        d.ellipse(
            (X - s, Y - s, X + s, Y + s),
            fill=(255, 239, 213, int(night * (155 + 96 * sin(t * 3 + i)))),
        )
        if i % 13 == 0:
            d.line((X, Y - 7, X, Y + 7), (247, 234, 255, int(night * 160)), 2)
    if T > 39:
        rng = random.Random(943)
        for j in range(70):
            px, py = rng.uniform(0, 1080), rng.uniform(93, 642)
            d.ellipse((px, py, px + 3, py + 3), (244, 243, 223, int(210 * S(42, 46))))
        if False:
            d.polygon([(452, 0), (630, 0), (948, 816), (125, 816)], (178, 220, 255, 26))
            d.polygon([(525, 0), (581, 0), (840, 810), (241, 810)], (179, 250, 245, 19))
    for X, Y, opacity in [(sx, sy, 1 - storm - night), (152, my, night)]:
        for r, a in [(148, 18), (119, 24), (93, 248)]:
            d.ellipse((X - r, Y - r, X + r, Y + r), (255, 248, 201, int(a * opacity)))
    for i in range(15):
        q = U(0, tau)
        r = U(29, 77)
        s = U(3, 15)
        X = 152 + r * cos(q)
        Y = my + r * sin(q)
        d.ellipse((X - s, Y - s, X + s, Y + s), (185, 181, 188, int(61 * night)))
    # torn cloud banks
    for j in range(26):
        X = (U(-490, 1600) + t * U(21, 53) + storm * 135) % 2090 - 505
        Y = U(-50, 630)
        if j < 10:
            X = U(-180, 1180) + (1 - storm) * (-1) ** j * 870
            Y = U(-40, 170) + storm * 120
        c = mix(0xFFB385, 0x191A37, 0x756BC4)
        for k in range(9):
            x0 = X + U(-185, 135)
            l = U(55, 262)
            h = U(9, 51) * (1 + storm)
            y0 = Y + U(-40, 40)
            d.polygon(
                [
                    (x0 - l, y0),
                    (x0 - l * 0.33, y0 - h * 0.54),
                    (x0, y0 - h),
                    (x0 + l, y0 - 8),
                    (x0 + l * 0.4, y0 + 8),
                ],
                (*c, int(24 + storm * 39)),
            )
    for layer, (height, color) in enumerate(
        [
            (706, (0xE98164, 0x58547A, 0x786AB2)),
            (789, (0xC05C62, 0x383856, 0x454E98)),
            (924, (0x813C5A, 0x262641, 0x2B3476)),
            (1076, (0x462348, 0x181A36, 0x1A2352)),
        ]
    ):
        c = mix(*color)
        if T < 25.5:
            target = np.array(
                [rgb(x) for x in [0xC79592, 0x927B95, 0x60536E, 0x3B355A]]
            )[layer]
            target = target + (
                np.array([rgb(x) for x in [0xA2BEB9, 0x7196A6, 0x53617A, 0x313353]])[
                    layer
                ]
                - target
            ) * S(1, 9)
            c = tuple((target + (np.array(c) - target) * S(18, 25.5)).astype(int))
        p = -310 + pan * (0.1 + 0.11 * layer)
        for peak in range(12):
            w = U(139, 365)
            Y = height - U(5, 184) + 108 * sin(pi * p / 1080)
            r = p + U(-88, 82)
            ridge = [
                (p - w, Y + 352),
                (p - w * 0.61, Y + 181),
                (p - w * 0.47, Y + 170),
                (p - w * 0.24, Y + 67),
                (p - w * 0.17, Y + 65),
                (p, Y),
                (p + w * 0.23, Y + 90),
                (p + w * 0.33, Y + 84),
                (p + w * 0.67, Y + 217),
                (p + w, Y + 300),
            ]
            d.polygon(ridge + [(p + w, 1460), (p - w, 1460)], c)
            d.polygon(
                [(p - w, Y + 352), (p, Y), (r, Y + 151), (p - 43, Y + 254)],
                (255, 181, 161, 42),
            )
            d.polygon([(p, Y), (p + w, Y + 300), (r, Y + 151)], (27, 15, 71, 37))
            if layer < 2:
                d.polygon(
                    [
                        (p - w * 0.26, Y + 91),
                        (p, Y),
                        (p + w * 0.21, Y + 63),
                        (p + 8, Y + 43),
                        (p - 23, Y + 68),
                    ],
                    (255, 239, 225, 98),
                )
            if layer >= 2:
                for j in range(54):
                    v = U(-1, 1)
                    a = p + w * v
                    b = Y + (352 if v < 0 else 300) * abs(v) + 7
                    h = U(8, 44) * (layer - 1)
                    d.polygon([(a - 7, b), (a, b - h), (a + 7, b)], c)
            p += w * 0.85
        for j in range(15):
            X = (U(0, 1780) + t * (7 + 5 * layer)) % 1780 - 350
            Y = height + U(40, 188)
            d.ellipse((X - 305, Y, X + 305, Y + U(7, 32)), (255, 196, 221, 15))
    return img


@lru_cache(None)
def font(size, w):
    a = ImageFont.truetype("Geist.ttf", size)
    a.set_variation_by_axes([w])
    return a


def finish(img):
    R = random.Random(962)
    d = ImageDraw.Draw(img, "RGBA")
    for k in range(6 if T > 22 else 0):
        sign = (-1) ** k
        center = (260 * t + k * 415) % 2100 - 490
        for j in range(80):
            x = 540 + sign * (center - 540 + j * 4)
            y = 323 + k * 104 + 41 * sin(0.008 * x + k + sign * t)
            a = sin(pi * j / 80) ** 2 * (1 - storm - night)
            d.line(
                (x, y, x + sign * 4, y + sign * 1.31 * cos(0.008 * x + k + sign * t)),
                (255, 245, 179, int(146 * a))
                if sign == 1
                else (144, 255, 255, int(161 * a)),
                2,
            )
    for i in range(520 if storm else 0):
        x = (R.random() * 1240 + 535 * t) % 1240 - 100
        y = (R.random() * 1310 + t * R.uniform(1090, 1610)) % 1310 - 85
        v = R.uniform(14, 66)
        d.line(
            (x, y, x + v * 0.42, y + v),
            (210, 235, 255, int(storm * R.randrange(44, 136))),
            R.choice([1, 2]),
        )
    for i in range(96):
        x = (R.random() * 1200 + t * 31 + sin(i + t) * 21) % 1200
        y = R.uniform(290, 1180) + sin(i + 2 * t) * 27
        s = R.uniform(1, 4)
        h = int((1 - storm) * (142 + 108 * sin(t * 3 + i)))
        d.ellipse((x - s, y - s, x + s, y + s), (255, 238, 132, h))
    for k in range(21):
        v = (t * 2.2 + k * 0.732) % 1
        x = 146 + (k * 191) % 791
        y = 913 + 41 * sin(k * 8)
        if 10 < t < 11.84 and t - v / 2.2 < 11.38:
            h = 138 * v * v
            d.ellipse((x, y + h, x + 4, y + h + 9), (171, 224, 255, int((1 - v) * 190)))
    # light diffusion before type
    a = np.asarray(img)
    b = cv2.resize(a, (180, 320), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(cv2.subtract(b, (151, 147, 139, 0)), (0, 0), 4)
    img.paste(
        Image.fromarray(cv2.addWeighted(a, 1, cv2.resize(b, (1080, 1920)), 0.55, 0))
    )
    for y in range(984, 1920):
        d.line(
            (0, y, 1080, y),
            (*mix(0x21132B, 0x101026, 0x0C1231), int(252 * ease((y - 984) / 392))),
        )
    return


import awards


def S(a, b):
    return ease((T - a) / (b - a))


def blendcolor(a, b, h):
    r, g, b = (rgb(a) * (1 - h) + rgb(b) * h).astype(int)
    return int(r) * 65536 + int(g) * 256 + int(b)


def transform(group, anchor, scale, offset=(0, 0, 0)):
    if not group or scale < 0.002:
        return []
    data = np.array(group, float)
    for start, mask in [
        (4, data[:, 0] >= 0),
        (7, data[:, 0] >= 1),
        (10, data[:, 0] == 2),
    ]:
        data[mask, start : start + 3] = (
            (data[mask, start : start + 3] - anchor) * scale + np.array(anchor) + offset
        )
    data[data[:, 0] == 0, 7:10] *= scale
    data[data[:, 0] == 1, 10:12] *= scale
    return data.tolist()
