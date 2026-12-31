import ctypes as ct, random, sys
from math import *
import numpy as np, cv2
import recap as recap_data
from PIL import Image, ImageDraw, ImageFont
from functools import lru_cache

cv2.setNumThreads(1)
wind = np.loadtxt("lifts.dat")
assert wind.shape == (135, 5)
@lru_cache(None)
def rasterizer():
    library = ct.CDLL("./stage.dylib")
    library.render.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_int, ct.c_void_p]
    library.render.restype = None
    return library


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
        g = wind[max(0, min(134, int(f - (x - 120) / 53))), 0]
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
        gold = [0xC1CB36, 0x9CB72C, 0x6BA539, 0xF3CF43, 0x92B535]
        teal = [0x127857, 0x48B962, 0x25965A, 0x88C535, 0x3C995D]
        palette = gold if i in (0, 1, 2, 3, 6, 7, 10) else teal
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


ink = 0x1B1222
cream = 0xFFECC5


def face(x, y, z, kind, turn, tilt, blink, alert):
    scale = [1.24, 1.12, 1.15][kind] + 0.09 * alert
    fox = kind == 0
    ko = kind == 1
    col = [0xFF6816, 0x96ABBA, 0x984322][kind]

    def P(a, b, c):
        a, b, c = a * scale, b * scale, c * scale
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
            lag = 14 * bump(1.66, 0.11) + d * 9 * bump(2.57, 0.16)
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
            P(d * 14, -23 - alert * 7, Z),
            P(d * 29, -24 - alert * 5, Z - 4),
            3.6,
            2.3,
            ink,
        )
    if ko:
        B((0, 9, 44), (12, 17, 9), 0x241C29)
        B((0, 32, 42), (6 + 7 * alert, 3 + 9 * alert, 5), ink, l=1)
        for d in (-1, 1):
            tube(P(0, 32, 46), P(13 * d, 26, 43), 2.5, 1.7, ink)
    elif fox:
        B((0, 22, 39), (22, 15, 21), cream)
        B((0, 16, 59), (10, 7, 7), ink)
        B((0, 33, 55), (9 + 6 * alert, 2 + 13 * alert, 6), ink, l=1)
        for d in (-1, 1):
            tube(P(0, 33, 59), P(15 * d, 27, 56), 2.7, 1.7, ink)
        if alert > 0.3:
            B((0, 33 + 9 * alert, 60), (8 * alert, 4 * alert, 3), 0xFF7579, l=0.94)
    else:
        B((0, 20, 39), (30, 18, 14), 0xFFBC77)
        smile = step(0.6, 1.1)
        B((0, 23, 53), (10 + 6 * alert, 3 + 15 * alert, 5), ink)
        for sign in [-1, 1]:
            tube(
                P(0, 23, 54), P(sign * (8 + 6 * smile), 23 - 6 * smile, 53), 2, 1.6, ink
            )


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
                (0x235372, 0x0D1029, 0x121347),
                (0x519EAF, 0x322952, 0x234796),
                (0xFFDC8F, 0x5B527E, 0x5274CE),
                (0xFFBD6B, 0x9382A6, 0xFF92AB),
                (0xCE8572, 0x656691, 0x6474B7),
                (0x554461, 0x121435, 0x171B47),
                (0x1A1936, 0x100F22, 0x090D27),
            ]
        ]
    )
    y, x = np.mgrid[0:192:1, 0:108:1] * 10
    arr = np.stack(
        [np.interp(y, [0, 405, 798, 1024, 1165, 1470, 1920], c) for c in pal.T], axis=-1
    )
    sx = 923 + pan * 0.14
    sy = 499 + 16 * t
    my = 867 - 540 * step(9.86, 14.75)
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
        Y = U(390, 956)
        if j < 10:
            X = U(-180, 1180) + (1 - storm) * (-1) ** j * 870
            Y = U(510, 740) + storm * 120
        c = mix(0xFFFCE1, 0x191A37, 0x756BC4)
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
                (*c, int(42 + storm * 39)),
            )
    for layer, (height, color) in enumerate(
        [
            (706, (0xDCA470, 0x58547A, 0x786AB2)),
            (789, (0x8D7480, 0x383856, 0x454E98)),
            (924, (0x485070, 0x262641, 0x2B3476)),
            (1076, (0x282744, 0x181A36, 0x1A2352)),
        ]
    ):
        height += 338
        c = mix(*color)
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
            d.polygon(ridge + [(p + w, 1920), (p - w, 1920)], c)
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


# Rank, side-to-side positioning, elevation, enamel and metal.
ranks = [
    (540, 215, 514, 0x164E47, 0xFFBE32),
    (246, 152, 394, 0x293E60, 0xC5E2F0),
    (834, 152, 308, 0x673039, 0xEE9058),
]


def box(x, z, y, b, w, depth, cut, col, lit=0):
    # Octagonal cross section, projecting front bevels.
    corners = [
        (-w + cut, depth),
        (w - cut, depth),
        (w, depth - cut),
        (w, -depth + cut),
        (w - cut, -depth),
        (-w + cut, -depth),
        (-w, -depth + cut),
        (-w, depth - cut),
    ]
    top = [(x + a, y, z + c) for a, c in corners]
    bot = [(x + a, b, z + c) for a, c in corners]
    for i in range(8):
        tri(top[i], top[i - 1], bot[i], col, lit)
        tri(bot[i], bot[i - 1], top[i - 1], col, lit)
        tri(top[i], top[i - 1], (x, y, z), col, lit)


def podium(k):
    x, z, height, col, metal, *_ = ranks[k]
    amount = wind[f, 2 + k]
    y = top(k)
    R = random.Random(k + 5)
    # A small fan of climbing roots anchors the fluted edge in the turf.
    for side in (-1, 1):
        chain(
            [
                (x + side * 87, 846, z, 30),
                (x + side * 130, 864, z + 54, 18),
                (x + side * 161, 881, z + 109, 3),
            ],
            0x733622,
        )
    box(x, z, y, 883, 140, 98, 22, 0x753F28)
    box(x, z, y + 4, 879, 138, 102, 19, col, 0.23)
    for d in (-1, 1):
        tube(
            (x + 121 * d, y + 2, z + 101),
            (x + 121 * d, 878, z + 101),
            4,
            4,
            metal,
            lit=0.5,
        )
    for Y, h, w, depth, c in [
        (859, 17, 145, 109, 0x482837),
        (850, 9, 143, 106, metal),
        (y - 4, 13, 145, 112, 0x573224),
        (y - 13, 13, 146, 113, metal),
        (y - 20, 9, 141, 108, 0x92AD3D),
    ]:
        box(x, z, Y, Y + h, w, depth, 22, c, 0.16)
    for side in [-1, 1]:
        for j in range(16):
            a = x + side * R.uniform(96, 140)
            b = z + R.uniform(-80, 90)
            ball(
                (a, y - 21, b),
                (R.uniform(8, 16), R.uniform(6, 15), 14),
                R.choice([0x7EB22D, 0xAEC93D, 0x448538]),
                n=6,
            )
            if j % 4 == 0:
                ball((a, y - 36, b), (6, 7, 6), 0xFFEDB1, n=6, lit=0.5)
    # Small celebration of airborne golden leaves from the edge at each crest.
    for j in range([65, 30, 27][k]):
        a = t - ([2.13, 1.41, 0.70][k] + R.uniform(-0.09, 0.16))
        if a <= 0:
            continue
        d = (-1) ** j
        u = R.uniform(98, 289)
        v = R.uniform(306, 633)
        p = (
            x + d * (107 + a * u) + 17 * sin(6 * a + j),
            y - 18 - v * a + 355 * a * a,
            z + R.uniform(-161, 15),
        )
        size = R.uniform(6, 16) * ease((1.46 - a) / 0.42)
        if p[1] < y + 15:
            ball(
                p,
                (size, size * 0.42, 2),
                R.choice([0xFFED77, metal, 0xFFE5A8, 0xBDDB37]),
                a * 9 + j,
                pitch=10 * a + j,
                n=6,
                lit=0.7,
            )
    animal(k, x, y - 21, z)


def top(k):
    return 842 - ranks[k][2] * wind[f, k + 2]


def animal(k, x, y, z):
    peak = [2.28, 1.55, 0.84][k]
    v = (t - peak + 0.06) / [0.52, 0.38, 0.61][k]
    jump = max(0, 4 * v * (1 - v)) * [84, 40, 108][k]
    squash = 17 * bump(peak - 0.13, 0.096) + 19 * bump(
        peak + [0.49, 0.35, 0.58][k], 0.09
    )
    clap = (step(2.02, 2.43) - step(3.54, 3.91)) * (0.5 + 0.5 * cos(t * 19))
    lift = step(peak - 0.26, peak + 0.06) - step(peak + 0.52, peak + 0.94)
    ball((x, y, z), (79 - jump * 0.28, 5, 53), 0x45612B, n=14)
    y -= jump
    body = y - 66 + squash + 3 * sin(5 * t + k)
    coat = [0xFD6812, 0x8CA3B3, 0x88391D][k]
    paw = [0x45202C, 0xB5C8CE, 0xFFB373][k]
    if k == 0:
        tail = []
        for j in range(14):
            u = j / 13
            tail.append(
                (
                    x - 27 - 125 * sin(u * 1.73),
                    body + 24 - 106 * u * u + u * 33 * sin(6 * t - u * 3),
                    z - 16,
                    4 + 30 * sin(pi * u) ** 0.66,
                )
            )
        chain(tail[:10], coat)
        chain(tail[9:], cream)
    if k == 2:
        chain(
            [
                (
                    x + 23 + j * 5 + 26 * sin(j * 0.36),
                    body + 18 + 33 * sin(j * 0.35 + 1) + 9 * sin(6 * t - j * 0.25),
                    z - 10,
                    9 - 0.28 * j,
                )
                for j in range(22)
            ],
            coat,
        )
    ball((x, body, z), (54, 60, 43), coat, n=12)
    ball((x, body + 1, z + 24), (40, 51, 28), cream, n=12)
    for d in (-1, 1):
        foot = (x + d * (36 + jump * 0.22), y - 12 - jump * 0.09, z + 28)
        tube((x + d * 32, body + 18, z), foot, 20, 14, coat)
        ball(foot, (22, 13, 24), paw)
        cheer = lift if k == 0 else lift * 0.91 + 0.23 * bump(2.4, 0.32)
        reach = 68 + cheer * 45 - (clap * 54 if k == 1 else 0)
        h = body + 17 - 129 * cheer - (clap * 26 if k == 1 else 0)
        if k == 2 and d == 1:
            h -= 72 * bump(2.69, 0.45) * (1 + 0.3 * sin(19 * t))
        elbow = (x + d * (55 + cheer * 18), body + 4 - 48 * cheer, z + 16)
        hand = (x + d * reach, h, z + 52)
        chain([(x + d * 31, body - 17, z, 18), (*elbow, 14), (*hand, 10)], coat)
        ball(hand, (16, 17, 14), paw)
    turn = [
        0.47 * (1 - step(0.72, 1.15)) - 0.48 * (step(0.92, 1.56) - step(1.63, 2.12)),
        0.55 * (1 - step(2.47, 3.26)),
        -0.51 * (1 - step(2.74, 3.43)),
    ][k]
    tilt = 0.13 * sin(4 * t + k) + [0.13, -0.21, 0.22][k] * bump(2.48, 0.31)
    h = body - 90 + squash * 0.35
    blink = max(
        bump(a, 0.064)
        for a in [[0.78, 2.05, 2.78, 3.88], [0.39, 1.86, 3.31], [1.41, 2.08, 3.69]][k]
    )
    face(
        x, h, z + 8, k, turn, tilt, blink, 0.56 * lift + 0.05 + 0.21 * bump(3.11, 0.29)
    )
    if k == 0:
        # A little five-point crown settles between the fox's ears.
        size = step(2.38, 2.72)
        if size > 0:
            base = h - 54 - 68 * (1 - step(2.46, 2.96)) + 7 * bump(2.99, 0.052)
            tube(
                (x, base, z + 32),
                (x, base - 17 * size, z + 32),
                34 * size,
                38 * size,
                0xFFA91E,
                n=12,
                lit=0.37,
            )
            for j in range(5):
                q = tau * j / 5
                tip = (
                    x + 43 * sin(q) * size,
                    base - size * (55 if j == 0 else 44),
                    z + 32 + 43 * cos(q) * size,
                )
                tube(
                    (
                        x + 24 * sin(q) * size,
                        base - 12 * size,
                        z + 32 + 24 * cos(q) * size,
                    ),
                    tip,
                    19 * size,
                    1,
                    0xFFD437,
                    lit=0.56,
                )
                ball(tip, (6 * size,) * 3, 0xFFF3A1, n=8, lit=1)
            ball(
                (x, base - 11 * size, z + 69 * size),
                (8 * size, 10 * size, 6 * size),
                0xFC385D,
                lit=0.5,
            )


def project(x, y, z):
    a = (x - 540) * cos(yaw) + z * sin(yaw)
    b = z * cos(yaw) - (x - 540) * sin(yaw)
    k = zoom * 3000 / (3000 - b + 0.145 * (y - 650))
    return 540 + pan + a * k, 1095 + liftcam + (y - 650 + 0.145 * b) * k


@lru_cache(None)
def plate(k, lang, kind="model"):
    x, z, H, c, m = ranks[k]
    if kind == "harness":
        entry = recap_data.tools[k] if k < len(recap_data.tools) else {"display_name": "—", "hours": 0, "sessions": 0}
        name = entry["display_name"]
        sub = ""
        hrs = entry.get("hours", 0)
        num = f"{hrs:,.1f}" if hrs else "—"
    else:
        model = recap_data.models[k] if k < len(recap_data.models) else {"model": "—", "hours": 0}
        segments = model["model"].split("-")
        name = "-".join(segments[:2])
        sub = " ".join(segments[2:]).title()
        hrs = model.get("hours", 0)
        num = f"{hrs:,.1f}" if hrs else "—"
    H -= 32
    plate = Image.new("RGBA", (472, H * 2))
    d = ImageDraw.Draw(plate)

    def txt(y, label, size, weight, col):
        fo = font(size * 2, weight)
        while d.textlength(label, font=fo) >= 448:
            size -= 1
            fo = font(size * 2, weight)
        d.text((236, y * 2), label, font=fo, anchor="mm", fill=col)

    metal = ["#ffda61", "#ccf5ff", "#ffba89"][k]
    rankY = H * (0.145 if k == 2 else 0.18)
    txt(rankY, str(k + 1), [108, 84, 66][k], 800, metal)
    for side in [-1, 1]:
        for j in range(5):
            theta = j * 0.27
            u = 236 + side * (70 + 61 * sin(theta))
            v = rankY * 2 + 41 - 102 * (1 - cos(theta))
            d.polygon(
                [
                    (u, v + 8),
                    (u - side * 6, v - 15),
                    (u + side * 16, v - 31),
                    (u + side * 13, v - 6),
                ],
                fill=metal,
            )
            if j:
                d.line((prev, (u, v)), metal, 4)
            prev = (u, v)
    if sub:
        txt(H * (0.36 if k == 2 else 0.4), name, [55, 55, 47][k], 650, "#fff7dc")
        txt(
            H * (0.36 if k == 2 else 0.4) + (46 if k == 2 else 52),
            sub,
            [50, 49, 48][k],
            650,
            "#fff7dc",
        )
    else:
        txt(H * (0.43 if k == 2 else 0.46), name, [58, 56, 49][k], 700, "#fff7dc")
    y = H * 0.76 + 1
    if k != 2:
        d.line((127, (y - 42) * 2, 345, (y - 42) * 2), fill=metal, width=3)
    txt(y, num if lang == "en" else num.replace(".", ","), 51, 690, metal)
    txt(y + 43, "hours" if lang == "en" else "jam", 34, 460, "#ffefd7")
    return np.asarray(plate)


def labels(img, lang, kind="model"):
    for k, (x, z, H, *_) in enumerate(ranks):
        y = top(k) + 18
        visibility = ease((wind[f, k + 2] - 0.59) / 0.35)
        if visibility == 0:
            continue
        p = plate(k, lang, kind=kind)
        h, w = p.shape[:2]
        bounds = np.float32(
            [
                project(x + dx, Y, z + 103)
                for dx, Y in [(-118, y), (118, y), (118, 847), (-118, 847)]
            ]
        )
        origin = bounds.min(axis=0).astype(int)
        size = tuple((bounds.max(axis=0) - origin + 2).astype(int))
        transform = cv2.getPerspectiveTransform(
            np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(bounds - origin)
        )
        tile = Image.fromarray(
            cv2.warpPerspective(p, transform, size, flags=cv2.INTER_CUBIC)
        )
        img.paste(
            tile,
            tuple(origin),
            tile.getchannel("A").point(lambda a: round(a * visibility)),
        )


def frame(i):
    global rows, t, f, sw, load, gust, storm, night, flash, pan, yaw, zoom, liftcam
    f = i
    t = i / 30
    rows = []
    gust, branch = wind[i, :2]
    sw = 32 * branch + 6 * sin(t * 2)
    storm = night = flash = load = 0
    yaw = -0.21 + 0.29 * step(-0.5, 3.67) - 0.06 * step(2.55, 4.8)
    pan = 36 - 58 * step(-0.2, 1.54) + 27 * step(1.5, 3.9)
    zoom = 0.953 + 0.085 * step(-1, 3.32)
    liftcam = 42 - 37 * step(0.35, 2.72) + 3 * sin(t * 2)
    cam = np.array([yaw, zoom, pan, liftcam, 0, 0, 0], float)
    tree()
    # Stretch the trunk upwards to keep the opening fork legible.
    data = np.array(rows, float)
    for j, mask in [(4, data[:, 0] >= 0), (7, data[:, 0] >= 1), (10, data[:, 0] == 2)]:
        data[mask, j] = 540 + (data[mask, j] - 540) * 1.18
    for j, mask in [(5, data[:, 0] >= 0), (8, data[:, 0] >= 1), (11, data[:, 0] == 2)]:
        data[mask, j] = 880 + (data[mask, j] - 880) * 1.31
    rows = []
    ground()
    for k in [1, 2, 0]:
        podium(k)
    data = np.vstack((data, np.asarray(rows, float)))
    buf = np.zeros((3840, 2160, 4), np.uint8)
    rasterizer().render(buf.ctypes.data, data.ctypes.data, len(data), cam.ctypes.data)
    world = Image.fromarray(buf).resize((1080, 1920), Image.Resampling.LANCZOS)
    img = sky()
    img.paste(world, (0, 0), world)
    R = random.Random(100)
    d = ImageDraw.Draw(img, "RGBA")
    for j in range(148):
        X = (R.random() * 1170 + 39 * t + 10 * sin(t + j)) % 1170
        Y = R.uniform(405, 1790) + 29 * sin(j + 0.9 * t)
        if 780 < Y < 1460 or Y > 1690:
            continue
        r = R.uniform(1, 4)
        d.ellipse(
            (X - r, Y - r, X + r, Y + r),
            (255, 243, 133, int(146 + 97 * sin(j + 4 * t))),
        )
    a = np.asarray(img)
    b = cv2.resize(a, (180, 320), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(cv2.subtract(b, (155, 145, 137, 0)), (0, 0), 4)
    img = Image.fromarray(cv2.addWeighted(a, 1, cv2.resize(b, (1080, 1920)), 0.52, 0))
    # Points of light catch on the crown after its little bounce.
    d = ImageDraw.Draw(img, "RGBA")
    for a, x, y in [
        (3.03, 511, 439),
        (3.16, 581, 459),
        (3.35, 543, 414),
        (4.17, 574, 455),
    ]:
        r = 27 * bump(a, 0.093)
        if r > 1:
            d.polygon(
                [
                    (x, y - r),
                    (x + 3, y - 3),
                    (x + r * 0.76, y),
                    (x + 3, y + 3),
                    (x, y + r),
                    (x - 3, y + 3),
                    (x - r * 0.76, y),
                    (x - 3, y - 3),
                ],
                (255, 255, 199, 230),
            )
    for y in range(1470, 1920):
        d.line((0, y, 1080, y), (23, 22, 48, int(244 * ease((y - 1470) / 220))))
    return img


def pose(i):
    global rows, t, f, sw, load, gust, storm, night, flash, pan, yaw, zoom, liftcam
    f = i
    t = i / 30
    rows = []
    gust, branch = wind[i, :2]
    sw = 32 * branch + 6 * sin(t * 2)
    storm = night = flash = load = 0
    yaw = -0.21 + 0.29 * step(-0.5, 3.67) - 0.06 * step(2.55, 4.8)
    pan = 36 - 58 * step(-0.2, 1.54) + 27 * step(1.5, 3.9)
    zoom = 0.953 + 0.085 * step(-1, 3.32)
    liftcam = 42 - 37 * step(0.35, 2.72) + 3 * sin(t * 2)
    cam = np.array([yaw, zoom, pan, liftcam, 0, 0, 0], float)
