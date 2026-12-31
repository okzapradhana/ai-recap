from math import *
from multiprocessing import Pool
import argparse, os, sys, json
from pathlib import Path
import journey as j, scene
from journey import ball, tube, tri, chain, ease, np, cv2, Image

VALID_ANIMALS = {
    "ant_colony",
    "honey_badger",
    "capybara",
    "owl",
    "beaver",
    "wolf_pack",
}

timing = np.loadtxt("salam.dat")
j.wind[765:1185, :2] = scene.wind[:, :2]


def default_animal():
    env_animal = os.environ.get("RECAP_ANIMAL", "").strip()
    if env_animal:
        assert env_animal in VALID_ANIMALS, f"Unknown RECAP_ANIMAL: {env_animal}"
        return env_animal
    data_path = Path("../b/recap-data.json")
    if data_path.exists():
        animal = json.loads(data_path.read_text())["profile"]["animal"]
        assert animal in VALID_ANIMALS, f"Unknown animal in recap-data.json: {animal}"
        return animal
    return "honey_badger"


def blend(a, b, h):
    return tuple(np.array(a) * (1 - h) + np.array(b) * h)


def ramp(a, b):
    return ease((f - a) / (b - a))


def bell(a, b):
    return exp(-(((f - a) / b) ** 2))


def blossom(pos, r, angle):
    x, y, z = pos
    for i in range(6):
        q = angle + tau * i / 6
        ball(
            (x + r * cos(q), y + r * sin(q), z),
            (r * 0.93, r * 0.65, r * 0.49),
            [0xFF698A, 0xFF9BB0][i % 2],
            q,
            n=8,
            lit=0.68,
        )
    ball((x, y, z + r * 0.49), (r * 0.74,) * 3, 0xFFDB56, n=8, lit=0.93)


def ant(x, y, z, h, step, move, main=False, climb=0):
    co, si = cos(climb), sin(climb)

    def P(a, b, c):
        return x + h * (co * a + si * b), y + h * (-si * a + co * b), z + h * c

    def bead(a, b, c, r, col, lit=0.29):
        ball(P(a, b, c), tuple(h * n for n in r), col, -climb, n=12, lit=lit)

    up = wave if main else 0.13 * wave
    bend = lag if main else 0
    bob = 2.6 * sin(2 * step) * move + 1.8 * sin(t * 4 + x * 0.02) - up * 5
    body = 0x602039
    red = 0xF55733
    if climb == 0:
        bead(-1, 1, -3, (84, 3, 32), 0x344125, 0.06)
    bead(-52, -40 + bob, -9, (41, 33, 33), body)
    bead(-5, -43 + bob, 0, (35, 24, 26), 0xC1442B)
    for k in range(3):
        for d in [-1, 1]:
            a = step + pi * (k + (d == 1))
            m = P(-33 + k * 29, -44 + 7 * sin(a) * move, 39 * d)
            foot = P(
                -35 + 34 * k + 12 * sin(a) * move, -max(0, 16 * cos(a)) * move, 45 * d
            )
            if main and d > 0 and k == 2:
                m = blend(m, P(57, -30, 50), up)
                foot = blend(
                    foot, P(94 + 9 * sin(16 * t), -67 + 10 * cos(t * 16), 52), up
                )
            tube(P(-27 + k * 23, -32 + bob, 0), m, 7 * h, 5 * h, body)
            tube(m, foot, 5 * h, 3 * h, body)
            ball(foot, (6 * h, 4 * h, 5 * h), body)
    nod = (bell(177, 6) + bell(268, 6) + bell(357, 7)) * 10 if main else 0
    look = ramp(221, 250) - ramp(336, 368) if main else 0
    Y = -76 + bob + nod - up * 5
    bead(42, Y, 18, (43, 41, 40), red, 0.43)
    blink = 1 - 0.94 * max(bell(i, 2.0) for i in [148, 177, 266, 358])
    for d in (-1, 1):
        X = 54 + 15 * d - 10 * look
        bead(X, Y - 4 - 9 * look, 53, (8, 13 * blink, 7), 0x171327, 0.94)
        if blink > 0.45:
            bead(X + 1, Y - 9 - 9 * look, 60, (3.1, 3.7, 3), 0xFFF5D3, 1)
        tip = P(
            43
            + (30 * bell(233, 6) if main and v == 0 and d > 0 else 0)
            + d * (43 - 12 * bend)
            + 8 * sin(t * 8 + d)
            + 17 * sin(15 * t) * bend,
            Y - 80 - 12 * bend + 7 * sin(6 * t + d),
            43,
        )
        elbow = P(40 + 27 * d, Y - 57, 32)
        chain(
            [(*P(42 + d * 12, Y - 29, 19), 3.6 * h), (*elbow, 3 * h), (*tip, 2.4 * h)],
            body,
        )
        ball(tip, (7 * h,) * 3, 0xFFE161, lit=1)
        tube(
            P(52 - 10 * look, Y + 18 - 9 * look, 58),
            P(52 - 10 * look + 10 * d, Y + 13 - 9 * look, 57),
            2 * h,
            2 * h,
            body,
        )
    if not main or v == 0:

        def cube(a, b, c):
            return P(a * 29 - 35, b * 29 - 102 + bob, c * 29)

        for face, col in [
            ([(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], 0x22CCB4),
            ([(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], 0xB5FFF4),
            ([(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)], 0x176477),
        ]:
            a, b, c, d = [cube(*p) for p in face]
            tri(a, b, c, col, 0.88)
            tri(a, c, d, col, 0.88)
        for d in [-1, 1]:
            for m in [-1, 1]:
                tube(
                    cube(0.52 * d, 0, 1.07),
                    cube(0.18 * d, 0.34 * m, 1.07),
                    3 * h,
                    3 * h,
                    0xFFFFED,
                    lit=1,
                )


def honey_badger(x, y, z, size, step, move, paw_sig, tail_sig, lunge_sig, shake_sig):
    """Storybook low-poly Honey Badger driven by Blood salam dynamics."""
    charcoal = 0x22202E
    slate = 0x3A374C
    trim = 0x8F99AC
    silver = 0xE6ECF2
    cream_eye = 0xFFF9DC
    ink = 0x161221
    claw_col = 0xFFF0D0

    lunge = max(-0.25, min(1.35, lunge_sig))
    paw = max(-0.15, min(1.25, paw_sig))
    tail_lift = max(-0.2, min(1.45, tail_sig))
    shake = max(-1.1, min(1.1, shake_sig))

    showcase = ramp(112, 130) - ramp(184, 212)
    greet_fox = ramp(208, 238) - 0.45 * ramp(338, 376)
    turn = 0.28 + 0.58 * showcase - 0.10 * greet_fox

    x_shift = 20 * max(0.0, lunge)
    crouch = 8 * max(0.0, lunge) - 6.0 * max(0.0, paw)
    bounce = move * (3.0 * sin(step * 2)) + 1.5 * sin(t * 4.2) + crouch
    body_pitch = 0.07 * lunge - 0.05 * paw

    def P(a, b, c=0.0):
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(body_pitch), sin(body_pitch)
        a1 = a * cp - b * sp
        b1 = a * sp + b * cp
        return (
            x + size * (a1 * ca - c * sa + x_shift * 0.7),
            y + size * b1,
            z + size * (a1 * sa + c * ca),
        )

    def B(a, b, c, radii, color, pitch=0.0, glow=0.22, sides=12):
        ball(
            P(a, b, c),
            tuple(size * d for d in radii),
            color,
            pitch + body_pitch,
            -turn,
            n=sides,
            lit=glow,
        )

    ball(
        (x + size * x_shift * 0.55, y + 5, z - 5),
        (size * 40, size * 1.8, size * 13),
        0x35271C,
        yaw=-turn,
        n=10,
        lit=0.05,
    )

    B(-10, -33 + bounce, 0, (43, 25, 25), charcoal, -0.04, glow=0.20)
    B(-37, -31 + bounce, 0, (24, 22, 23), charcoal, 0.04, glow=0.20)
    B(16, -32 + bounce, 0, (24, 23, 24), slate, -0.03, glow=0.24)
    B(-11, -45 + bounce, 0, (43, 14, 24), trim, -0.06, glow=0.30)
    B(-12, -51 + bounce, 0, (42, 13.5, 22), silver, -0.07, glow=0.44)
    B(-34, -45 + bounce, 0, (21, 12, 18), silver, 0.10, glow=0.42)
    B(14, -49 + bounce, 0, (23, 13, 21), silver, -0.10, glow=0.45)

    tail_pts = []
    for k in range(8):
        u = k / 7.0
        tx = -45 - 38 * u + 4 * u * u * tail_lift
        ty = (
            -35
            + bounce
            - (21 * tail_lift + 7) * (u**1.35)
            + 4 * sin(t * 7 + u * 2) * (0.25 + abs(tail_lift))
        )
        tz = 9 * u * sin(t * 5.5 + shake * 2.0) * (0.2 + 0.5 * abs(tail_lift))
        rad = size * (8.2 - 3.2 * u + 2.4 * sin(pi * u))
        tail_pts.append((*P(tx, ty, tz), rad))
    chain(tail_pts[:6], charcoal)
    chain(tail_pts[5:], trim)
    ball(tail_pts[-1][:3], (size * 5.8,) * 3, silver, n=10, lit=0.40)

    for side in (-1, 1):
        for idx, anchor in enumerate((-35, 16)):
            swing = sin(step + pi * (idx + (side == 1)))
            lift_foot = max(0.0, swing) * move * 10.0
            is_front = idx == 1
            act = (
                max(0.0, paw)
                if (side == 1 and is_front)
                else (0.55 * max(0.0, lunge) if (side == -1 and is_front) else 0.0)
            )
            wave_wiggle = (
                sin(t * 17.0) * 6.5 * max(0.0, paw) if (side == 1 and is_front) else 0.0
            )

            hip = P(anchor, -24 + bounce, side * 17)
            knee = P(
                anchor + 6 * swing * move + 14 * act,
                -14 + bounce * 0.4 - lift_foot * 0.4 - 16 * act,
                side * (19 + 5 * act),
            )
            foot_a = anchor + 10 * swing * move + 27 * act + wave_wiggle * 0.6
            foot_b = -5 - lift_foot - 32 * act + wave_wiggle * 0.5
            foot_c = side * (19 + 9 * act)
            foot = P(foot_a, foot_b, foot_c)

            tube(hip, knee, size * 8.2, size * 6.5, charcoal, n=10)
            tube(knee, foot, size * 6.5, size * 5.4, slate, n=10)
            B(foot_a + 3, foot_b + 1, foot_c, (10.0, 6.0, 8.0), charcoal, glow=0.22, sides=10)

            spread = 1.0 + 0.55 * max(act, max(0.0, lunge) * (1.0 if is_front else 0.2))
            claw_len = 8.5 + 4.0 * act
            for c_i in (-1, 0, 1):
                cc = foot_c + c_i * 3.4 * spread
                c_start = P(foot_a + 9.0, foot_b + 0.5, cc)
                c_tip = P(
                    foot_a + 9.0 + claw_len,
                    foot_b + 2.2 - 3.8 * act,
                    cc + c_i * 1.4 * spread,
                )
                tube(c_start, c_tip, size * 1.8, size * 0.45, claw_col, n=6, lit=0.86)

    nod = 5.5 * max(0.0, paw) * sin(t * 10.5) - 5.0 * max(0.0, lunge)
    head_yaw = turn + 0.34 * shake + 0.24 * showcase
    head_tilt = 0.22 * shake + 0.08 * max(0.0, paw) * sin(t * 9.0)
    hx, hy, hz = P(31, -41 + bounce + nod, 0)

    def H(a, b, c):
        b1 = b * cos(head_tilt) - c * sin(head_tilt)
        c1 = b * sin(head_tilt) + c * cos(head_tilt)
        ca, sa = cos(head_yaw), sin(head_yaw)
        return (
            hx + size * (a * ca - c1 * sa),
            hy + size * b1,
            hz + size * (a * sa + c1 * ca),
        )

    def HB(a, b, c, radii, color, pitch=0.0, glow=0.26, sides=12):
        ball(H(a, b, c), tuple(size * d for d in radii), color, pitch, -head_yaw, n=sides, lit=glow)

    HB(0, 2, 0, (25, 22, 23), charcoal, glow=0.24)
    HB(-3, -11, 0, (26, 13.5, 21), silver, 0.10, glow=0.48)
    HB(8, -10.5, 0, (19, 9.5, 17.5), silver, 0.18, glow=0.48)
    for side in (-1, 1):
        HB(-5, 4, side * 19, (9, 10, 8), slate, glow=0.26, sides=10)
        HB(-6, -13, side * 19, (8.2, 8.2, 5.5), silver, glow=0.44, sides=10)
        HB(-4, -12, side * 19.5, (5.0, 5.0, 3.8), charcoal, glow=0.20, sides=10)

    HB(20, 8, 0, (16.5, 11.5, 13.5), slate, 0.10, glow=0.30)
    HB(32, 6, 0, (6.8, 5.4, 7.6), ink, glow=0.35, sides=10)
    HB(33.5, 4, -2, (2.2, 1.6, 2.2), 0x9CA6B8, glow=0.80, sides=8)
    for side in (-1, 1):
        tube(
            H(29, 13, 0),
            H(23, 13.5 - 2.6 * max(0.0, paw), side * 7.8),
            size * 1.5,
            size * 1.1,
            ink,
            n=6,
            lit=0.8,
        )

    blink = 1.0 - 0.92 * max(bell(i, 2.1) for i in (115, 184, 252, 342))
    fierce = max(0.0, lunge)
    for side in (-1, 1):
        ey_h = (7.2 - 1.5 * fierce) * blink
        HB(17.5, -2.2, side * 14.0, (5.6, ey_h, 6.8), cream_eye, glow=0.97, sides=10)
        HB(20.5, -2.4, side * 14.6, (3.6, ey_h * 0.85, 4.6), ink, glow=1.0, sides=10)
        if blink > 0.45:
            HB(22.4, -4.6, side * 15.2, (1.8, 1.8, 1.8), 0xFFFFFF, glow=1.0, sides=8)
        brow_inner_y = -9.6 + 3.6 * fierce - 1.5 * max(0.0, paw)
        brow_outer_y = -11.4 - 2.2 * fierce
        tube(
            H(20.5, brow_inner_y, side * 8.8),
            H(15.5, brow_outer_y, side * 18.8),
            size * 2.5,
            size * 2.0,
            ink,
            n=6,
            lit=0.85,
        )


def capybara(x, y, z, size, step, move, breath_sig, yuzu_sig, ear_sig, blink_sig, paw_sig):
    """Storybook low-poly Capybara with Blood breathing bob, ear twitch, sleepy blink & yuzu wobble."""
    fur_mid = 0xA87447
    fur_dark = 0x7A4F30
    fur_warm = 0xC69260
    muzzle_dark = 0x523626
    paw_dark = 0x452D20
    ink = 0x1A1318
    cream_eye = 0xFFF8E0
    yuzu_gold = 0xFFA81E
    yuzu_hi = 0xFFD85C
    leaf_green = 0x4FB848

    breath = max(0.0, min(1.25, breath_sig))
    yuzu_dyn = max(-0.5, min(2.0, yuzu_sig))
    ear_tw = max(-0.3, min(1.35, ear_sig))
    blink = max(0.0, min(1.0, blink_sig))
    greet_wave = max(0.0, min(1.0, paw_sig)) * ramp(212, 234)

    showcase = ramp(112, 132) - ramp(184, 212)
    greet_fox = ramp(206, 236) - 0.45 * ramp(338, 376)
    turn = 0.28 + 0.56 * showcase - 0.14 * greet_fox

    # Gentle calm breathing bob & chill stride
    bob = move * (2.4 * sin(step * 2)) - 4.2 * breath + 1.0 * sin(t * 2.5)
    body_pitch = -0.025 * breath

    def P(a, b, c=0.0):
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(body_pitch), sin(body_pitch)
        a1 = a * cp - b * sp
        b1 = a * sp + b * cp
        return (
            x + size * (a1 * ca - c * sa),
            y + size * b1,
            z + size * (a1 * sa + c * ca),
        )

    def B(a, b, c, radii, color, pitch=0.0, glow=0.26, sides=12):
        ball(
            P(a, b, c),
            tuple(size * d for d in radii),
            color,
            pitch + body_pitch,
            -turn,
            n=sides,
            lit=glow,
        )

    # Ground contact shadow
    ball(
        (x, y + 5, z - 4),
        (size * 44, size * 1.8, size * 16),
        0x35271C,
        yaw=-turn,
        n=10,
        lit=0.05,
    )

    # Plump, serene barrel-loaf torso that expands subtly on inhale
    sw = 2.6 * breath
    B(-10, -37 + bob, 0, (46, 28 + sw, 27 + sw * 0.8), fur_mid, -0.03, glow=0.28)
    B(-39, -34 + bob, 0, (25, 25 + sw * 0.5, 26), fur_dark, 0.06, glow=0.24)
    B(16, -38 + bob, 0, (24, 24 + sw * 0.6, 24), fur_mid, -0.05, glow=0.30)
    B(-8, -24 + bob + sw * 0.4, 0, (39, 17, 25), fur_warm, 0.0, glow=0.32)
    # Cozy darker dorsal ridge along the back
    B(-14, -55 + bob - sw * 0.5, 0, (38, 12, 20), fur_dark, -0.04, glow=0.24)

    # Four sturdy short legs planted calmly on the moss root
    for side in (-1, 1):
        for idx, anchor in enumerate((-34, 18)):
            swing = sin(step + pi * (idx + (side == 1)))
            lift_f = max(0.0, swing) * move * 7.5
            is_front = idx == 1
            act = greet_wave * 0.72 if (side == 1 and is_front) else 0.0
            wiggle = sin(t * 12.0) * 4.0 * act

            hip = P(anchor, -23 + bob * 0.7, side * 17)
            knee = P(
                anchor + 5 * swing * move + 10 * act,
                -12 + bob * 0.3 - lift_f * 0.4 - 11 * act,
                side * (18 + 3 * act),
            )
            fa = anchor + 8 * swing * move + 19 * act + wiggle * 0.5
            fb = -4 - lift_f - 21 * act + wiggle * 0.4
            fc = side * (18 + 6 * act)
            foot = P(fa, fb, fc)

            tube(hip, knee, size * 9.0, size * 7.2, fur_dark, n=10)
            tube(knee, foot, size * 7.0, size * 5.8, paw_dark, n=10)
            B(fa + 3, fb + 1, fc, (9.5, 5.5, 7.6), paw_dark, glow=0.20, sides=10)

    # Iconic blocky-rectangular Capybara head with gentle zen nod
    nod = -3.8 * breath + 3.5 * greet_wave * sin(t * 8.0)
    head_yaw = turn + 0.24 * showcase
    head_tilt = 0.05 * sin(t * 2.2) + 0.07 * greet_wave * sin(t * 7.0)
    hx, hy, hz = P(35, -51 + bob + nod, 0)

    def H(a, b, c):
        b1 = b * cos(head_tilt) - c * sin(head_tilt)
        c1 = b * sin(head_tilt) + c * cos(head_tilt)
        ca, sa = cos(head_yaw), sin(head_yaw)
        return (
            hx + size * (a * ca - c1 * sa),
            hy + size * b1,
            hz + size * (a * sa + c1 * ca),
        )

    def HB(a, b, c, radii, color, pitch=0.0, glow=0.30, sides=12):
        ball(H(a, b, c), tuple(size * d for d in radii), color, pitch, -head_yaw, n=sides, lit=glow)

    # Broad flat-topped rectangular skull + elongated square snout
    HB(-2, 0, 0, (24, 21, 21), fur_mid, 0.02, glow=0.30)
    HB(18, 2.5, 0, (22, 16.5, 16.8), fur_mid, 0.04, glow=0.32)
    HB(31, 4.0, 0, (13.5, 14.2, 14.2), fur_warm, 0.02, glow=0.30)
    # Soft toasted jowls / cheeks
    for side in (-1, 1):
        HB(10, 10, side * 13.5, (14, 11.5, 10), fur_warm, glow=0.32, sides=10)
    # Flat dark cocoa nose block & serene little smile
    HB(40, 2.0, 0, (6.5, 9.8, 11.8), muzzle_dark, glow=0.26, sides=10)
    for side in (-1, 1):
        HB(43.5, -1.5, side * 4.5, (2.2, 2.4, 2.2), ink, glow=0.5, sides=8)
        tube(H(41, 9.5, 0), H(32, 12.2 - 1.5 * greet_wave, side * 7.5), size * 1.4, size * 1.1, ink, n=6, lit=0.75)

    # Small rounded ears set high & back — right ear twitches crisply from Blood ear_sig!
    for side in (-1, 1):
        tw = ear_tw if side == 1 else 0.35 * ear_tw
        ear_a = -10 - 3.5 * tw
        ear_b = -18 - 4.0 * tw
        ear_c = side * (16.5 + 4.8 * tw)
        HB(ear_a, ear_b, ear_c, (6.8, 7.6, 4.8), fur_dark, -0.25 * tw, glow=0.28, sides=10)
        HB(ear_a + 1.5, ear_b + 0.5, ear_c + side * 0.8, (4.0, 4.6, 3.0), muzzle_dark, -0.25 * tw, glow=0.22, sides=8)

    # Signature chill half-lidded eyes transitioning into peaceful sleepy blink (Blood blink_sig)
    for side in (-1, 1):
        if blink < 0.72:
            open_h = max(1.6, 5.6 * (1.0 - blink * 1.12))
            HB(16.0, -3.2, side * 15.8, (5.4, open_h, 6.0), cream_eye, glow=0.96, sides=10)
            HB(18.6, -3.2, side * 16.6, (3.6, open_h * 0.85, 4.2), ink, glow=1.0, sides=10)
            if blink < 0.35:
                HB(20.2, -4.5, side * 17.2, (1.5, 1.5, 1.5), 0xFFFFFF, glow=1.0, sides=8)
            # Relaxed half-drooped chill upper eyelid bar
            tube(
                H(11.5, -6.5 + 2.5 * blink, side * 17.4),
                H(23.0, -6.0 + 2.5 * blink, side * 15.8),
                size * 2.6,
                size * 2.3,
                fur_dark,
                n=6,
                lit=0.40,
            )
        else:
            # Deep serene closed smiling-sleepy eyelid curve
            chain(
                [
                    (*H(12.0, -3.6, side * 17.4), size * 2.3),
                    (*H(17.5, -1.6, side * 18.2), size * 2.6),
                    (*H(23.0, -3.4, side * 16.8), size * 2.2),
                ],
                ink,
            )

    # Iconic golden Yuzu nestled snugly on top of head with secondary Blood spring lag & wobble!
    y_lag = yuzu_dyn - 0.85 * breath
    yuzu_a = 8.0 - 4.8 * y_lag
    yuzu_b = -22.2 - 1.7 * yuzu_dyn + 0.9 * abs(y_lag)
    yuzu_c = 3.8 * sin(t * 4.5) * (0.25 + 0.55 * abs(y_lag))
    yuzu_tilt = 0.24 * y_lag
    HB(yuzu_a, yuzu_b, yuzu_c, (12.6, 10.4, 12.6), yuzu_gold, yuzu_tilt, glow=0.72, sides=12)
    HB(yuzu_a + 1.5, yuzu_b - 3.8, yuzu_c + 2.5, (6.4, 4.2, 6.4), yuzu_hi, yuzu_tilt, glow=0.90, sides=10)
    # Little woody stem + fresh emerald yuzu leaf wobbling with spring lag
    stem_base = H(yuzu_a, yuzu_b - 9.2, yuzu_c)
    stem_top = H(yuzu_a - 2.0 * y_lag, yuzu_b - 14.5, yuzu_c + 1.5 * y_lag)
    tube(stem_base, stem_top, size * 1.5, size * 1.1, 0x5B3B22, n=6, lit=0.45)
    leaf_pos = H(yuzu_a + 8.0 - 2.5 * y_lag, yuzu_b - 15.0 - 1.4 * y_lag, yuzu_c + 3.5)
    ball(leaf_pos, (size * 8.4, size * 2.8, size * 4.8), leaf_green, -0.35 + yuzu_tilt, -head_yaw, n=8, lit=0.72)


def draw_owl_perch():
    """Natural mossy wooden perch rising organically from the moss root for the Barn Owl."""
    bark = 0x6E4031
    bark_hi = 0x85503D
    moss = 0x88B238
    pts = [
        (366, 864, 205, 19),
        (398, 816, 211, 15),
        (446, 794, 215, 13.5),
        (518, 786, 215, 11.5),
        (566, 764, 204, 5.5),
    ]
    chain(pts, bark)
    # Secondary side fork twig on left for natural woodland character
    chain([(398, 816, 211, 10), (366, 790, 202, 7.5), (336, 774, 194, 3.0)], bark_hi)
    # Soft moss ribbon hugging the top of the perch
    for a, b in zip(pts[:4], pts[1:5]):
        tube((a[0], a[1] - a[3] * 0.72, a[2] + 2), (b[0], b[1] - b[3] * 0.72, b[2] + 2), 4.5, 3.8, moss, n=6)
    # Tiny leaves & blossoms adorning the branch tips
    for lx, ly, lz, ang in [
        (344, 772, 198, -0.5),
        (362, 782, 208, 0.4),
        (556, 760, 210, -0.3),
        (572, 756, 205, 0.5),
    ]:
        ball((lx, ly, lz), (12, 5.5, 4), 0x66A942, ang, n=7, lit=0.45)
    blossom((352, 776, 204), 5.5, 0.4 + 0.08 * sin(t * 3))
    blossom((562, 764, 212), 5.0, 1.8 + 0.08 * sin(t * 3))


def barn_owl(x, y, z, size, spread_sig, flap_sig, smile_sig):
    """Storybook low-poly Barn Owl on a branch perch with Blood spring wings & smiling curved eyes."""
    buff = 0xD6944B
    ochre = 0xB46E30
    honey = 0xE9BE7E
    dark_tip = 0x4D3226
    cream = 0xFFF6E4
    breast_col = 0xFBF0DC
    rim_col = 0xBC702E
    beak_col = 0xEAA93C
    talon_col = 0xE4C382
    ink = 0x1A131F
    blush = 0xF6B69C

    spread = max(0.0, min(1.22, spread_sig))
    flap = max(-0.25, min(1.42, flap_sig))
    smile = max(0.0, min(1.0, smile_sig))

    showcase = ramp(112, 130) - ramp(186, 210)
    greet_fox = ramp(206, 236) - 0.45 * ramp(340, 376)
    # Turn nearly front-facing during spotlight (turn ~ 1.38) so BOTH unfolded wings & heart face shine symmetrically!
    turn = 0.72 + 0.66 * showcase - 0.34 * greet_fox

    # Cozy perch bob reacts softly to Blood wingbeat lift
    bob = -6.5 * max(0.0, flap) * spread + 1.8 * sin(t * 3.4)
    body_pitch = -0.05 * spread + 0.03 * flap

    def P(a, b, c=0.0):
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(body_pitch), sin(body_pitch)
        a1 = a * cp - b * sp
        b1 = a * sp + b * cp
        return (
            x + size * (a1 * ca - c * sa),
            y + size * b1,
            z + size * (a1 * sa + c * ca),
        )

    def B(a, b, c, radii, color, pitch=0.0, glow=0.30, sides=12):
        ball(
            P(a, b, c),
            tuple(size * d for d in radii),
            color,
            pitch + body_pitch,
            -turn,
            n=sides,
            lit=glow,
        )

    # Sturdy pale-gold legs & curled gripping talons wrapping around the branch
    for side in (-1, 1):
        hip = P(0, -14 + bob * 0.5, side * 12)
        ankle = P(4, -2, side * 12)
        tube(hip, ankle, size * 5.2, size * 3.8, breast_col, n=8)
        for toe in (-1, 0, 1):
            t_tip = P(11 + 2 * (toe == 0), 4, side * 12 + toe * 4.5)
            tube(ankle, t_tip, size * 2.4, size * 1.4, talon_col, n=6, lit=0.55)
        tube(ankle, P(-6, 4, side * 12), size * 2.3, size * 1.3, talon_col, n=6, lit=0.55)

    # Layered folded tail feathers angling cleanly down behind the branch
    for k in (-1, 0, 1):
        tri(
            P(-10, -12 + bob, k * 6),
            P(-30, 22 + bob, k * 10 - 5),
            P(-30, 22 + bob, k * 10 + 5),
            ochre if k else buff,
            lit=0.30,
        )

    # Plump owl body: golden-buff back + snowy speckled cream chest
    B(-4, -36 + bob, 0, (25, 31, 24), buff, -0.14, glow=0.32)
    B(7, -34 + bob, 0, (22, 29, 22), breast_col, -0.10, glow=0.46)
    B(-10, -42 + bob, 0, (21, 24, 21), ochre, -0.16, glow=0.28)
    # Subtle warm chest speckles
    for sx, sy, sc in [(26, -38, -8), (27, -28, 7), (26, -20, -5), (27, -45, 5)]:
        B(sx, sy + bob, sc, (2.2, 2.8, 2.0), ochre, glow=0.35, sides=6)

    # Articulated wings driven by Blood owl_spread & owl_flap springs!
    for side in (-1, 1):
        # Folded wing shield visible when wings are tucked
        if spread < 0.35:
            fold_s = 1.0 - spread / 0.35
            B(
                -5,
                -35 + bob,
                side * 22,
                (20 * (0.65 + 0.35 * fold_s), 26, 9.5),
                ochre,
                0.15,
                glow=0.32,
                sides=10,
            )
            B(
                -9,
                -22 + bob,
                side * 21,
                (14 * (0.65 + 0.35 * fold_s), 17, 7.5),
                dark_tip,
                0.22,
                glow=0.24,
                sides=8,
            )

        # Unfolded & flapping lush layered low-poly wings!
        if spread > 0.04:
            sh = P(-4, -46 + bob, side * 19)
            # Wingbeat elevation driven by Blood flap spring
            beat_up = -42 * flap + 16 * (1.0 - flap)
            elbow_a = -8 - 6 * spread
            elbow_b = -46 + bob + beat_up * 0.46 * spread
            elbow_c = side * (22 + 38 * spread)
            elbow = P(elbow_a, elbow_b, elbow_c)

            tip_a = -14 - 10 * spread + 6 * flap
            tip_b = -40 + bob + beat_up * 0.98 * spread
            tip_c = side * (28 + 74 * spread)
            tip = P(tip_a, tip_b, tip_c)

            rear_in = P(-18, -16 + bob + 8 * flap, side * (16 + 18 * spread))
            rear_mid = P(-26, -14 + bob + beat_up * 0.45 * spread, side * (24 + 48 * spread))
            rear_out = P(-24, -18 + bob + beat_up * 0.78 * spread, side * (26 + 68 * spread))

            # Full feathered leading wing edge & layered covert plumage
            chain([(*sh, size * 7.8), (*elbow, size * 6.8), (*tip, size * 3.8)], buff)
            tri(sh, elbow, rear_in, buff, lit=0.42)
            tri(elbow, rear_mid, rear_in, honey, lit=0.48)
            tri(elbow, tip, rear_mid, buff, lit=0.40)
            tri(tip, rear_out, rear_mid, ochre, lit=0.38)
            # 5 sculpted fanned dark-tipped primary flight feathers radiating smoothly at wingtip!
            for fk in range(5):
                u = fk / 4.0
                fa = elbow_a * (1 - u) + tip_a * u
                fb = elbow_b * (1 - u) + tip_b * u
                fc = elbow_c * (1 - u) + tip_c * u
                f_base = P(fa, fb, fc)
                f_tip = P(
                    fa - 16 - 8 * u,
                    fb + 22 - 14 * u + 8 * flap * (1 - u),
                    fc + side * (12 + 16 * u),
                )
                f_edge = P(
                    fa - 10 - 5 * u,
                    fb + 13 - 8 * u + 5 * flap,
                    fc + side * (4 + 6 * u),
                )
                tri(f_base, f_tip, f_edge, dark_tip if fk >= 2 else ochre, lit=0.36)
                tube(f_base, f_tip, size * 3.2, size * 1.4, honey if fk < 2 else dark_tip, n=6, lit=0.40)

    # Expressive Barn Owl head with iconic heart-shaped facial disc
    head_yaw = turn + 0.08 * showcase
    head_tilt = 0.14 * smile * sin(t * 5.5) + 0.08 * greet_fox * sin(t * 4.0)
    hx, hy, hz = P(4, -74 + bob - 3.5 * smile, 0)

    def H(a, b, c):
        b1 = b * cos(head_tilt) - c * sin(head_tilt)
        c1 = b * sin(head_tilt) + c * cos(head_tilt)
        ca, sa = cos(head_yaw), sin(head_yaw)
        return (
            hx + size * (a * ca - c1 * sa),
            hy + size * b1,
            hz + size * (a * sa + c1 * ca),
        )

    def HB(a, b, c, radii, color, pitch=0.0, glow=0.34, sides=12):
        ball(H(a, b, c), tuple(size * d for d in radii), color, pitch, -head_yaw, n=sides, lit=glow)

    # Golden-ochre crown & nape
    HB(-2, 0, 0, (28, 25, 26), buff, glow=0.34)
    HB(-7, -8, 0, (25, 19, 24), ochre, glow=0.30)
    # Iconic heart-shaped rimmed facial disc (flatter front profile so eyes & beak sit cleanly in front!)
    for side in (-1, 1):
        HB(14, -3, side * 10.8, (10.5, 15.8, 14.8), rim_col, glow=0.38, sides=10)
        HB(17.5, -2.5, side * 10.4, (8.8, 13.8, 12.8), cream, glow=0.68, sides=10)
    # Lower point of the heart facial disc
    HB(16, 10.5, 0, (9.5, 11.5, 11.5), rim_col, glow=0.36, sides=10)
    HB(18.8, 9.5, 0, (8.0, 9.8, 9.8), cream, glow=0.68, sides=10)
    # Cute hooked golden beak clearly protruding from center of the heart
    tube(H(25.5, 2.5, 0), H(34.5, 10.0, 0), size * 5.2, size * 1.2, beak_col, n=8, lit=0.68)
    HB(26.5, 2.0, 0, (5.0, 4.2, 4.4), beak_col, glow=0.65, sides=8)

    # Eyes positioned cleanly IN FRONT of the cream facial disc (a ~ 27..29)!
    blink_idle = 1.0 - 0.90 * max(bell(i, 2.0) for i in (112, 206, 336))
    for side in (-1, 1):
        if smile > 0.35:
            # Joyful curved smiling crescent eye arcs (^ ^) crisp & dark against cream disc
            arch = 5.2 * smile
            chain(
                [
                    (*H(26.8, 0.5, side * 5.2), size * 2.6),
                    (*H(28.8, -5.2 - arch * 0.45, side * 10.8), size * 2.9),
                    (*H(25.6, 0.8, side * 16.4), size * 2.5),
                ],
                ink,
            )
            # Warm rosy cheek puff right below each smiling eye
            HB(26.0, 5.2, side * 14.5, (4.2, 2.6, 4.6), blush, glow=0.82, sides=8)
        else:
            ey_h = 6.8 * blink_idle
            HB(26.5, -2.5, side * 10.8, (4.8, ey_h, 5.8), ink, glow=0.95, sides=10)
            if blink_idle > 0.45:
                HB(29.8, -4.8, side * 10.0, (2.2, 2.2, 2.1), 0xFFFFFF, glow=1.0, sides=8)
                HB(29.2, -0.5, side * 12.2, (1.2, 1.2, 1.1), 0xFFF3C6, glow=1.0, sides=8)


def draw_beaver_log(gnaw_sig):
    """Freshly gnawed birch/oak log resting on the front edge of the moss root for the Beaver."""
    bark = 0x7A4830
    pale = 0xECD09B
    pale_hi = 0xFFF0C6
    # Positioned slightly forward in +z so Beaver gnaws right into it, then trots cleanly behind it to Fox!
    p_left = (438, 848, 236)
    p_mid_l = (452, 845, 235)
    p_notch = (463, 843, 234)
    p_mid_r = (474, 841, 233)
    p_right = (490, 838, 231)
    tube(p_left, p_mid_l, 13.5, 13.0, bark, n=9)
    tube(p_mid_l, p_notch, 12.5, 7.8, pale, n=9, lit=0.35)
    tube(p_notch, p_mid_r, 7.8, 12.5, pale, n=9, lit=0.35)
    tube(p_mid_r, p_right, 13.0, 13.5, bark, n=9)
    ball(p_left, (5.5, 12.0, 12.0), pale_hi, n=8, lit=0.42)
    ball(p_right, (5.5, 12.0, 12.0), pale_hi, n=8, lit=0.42)
    if gnaw_sig > 0.35:
        for k in range(5):
            u = ((f * 0.22 + k * 0.37) % 1.0)
            ang = -1.9 + k * 0.55
            cx = p_notch[0] + 28 * u * cos(ang)
            cy = p_notch[1] - 12 - 36 * u * (1.0 - 0.55 * u)
            cz = p_notch[2] + 8 + 8 * sin(k * 2.1)
            ball((cx, cy, cz), (4.6 * (1 - 0.4 * u), 2.4, 2.2), pale_hi, ang + f * 0.4, n=6, lit=0.78)


def beaver(x, y, z, size, step, move, gnaw_sig, slap_sig, bounce_sig, paw_sig):
    """Storybook low-poly Beaver with Blood wood-gnaw nods & flat paddle-tail slap bounce."""
    fur_rich = 0x864B2B
    fur_dark = 0x5D311B
    fur_warm = 0xB87A4A
    muzzle = 0xD29E6E
    paw_col = 0x3A241A
    tail_col = 0x3D3A46
    tail_grid = 0x5E5A6C
    tooth_col = 0xFFF8E6
    ink = 0x1A131A
    cream_eye = 0xFFF9DE

    gnaw = max(-0.25, min(1.30, gnaw_sig))
    slap = max(-0.90, min(1.35, slap_sig))
    bounce = max(-0.15, min(1.45, bounce_sig))
    greet_wave = max(0.0, min(1.0, paw_sig)) * ramp(214, 236)

    showcase = ramp(112, 130) - ramp(184, 212)
    greet_fox = ramp(208, 238) - 0.45 * ramp(338, 376)
    # Show 3/4 side-front during showcase so BOTH the buck-teeth gnaw AND the big flat paddle tail shine!
    turn = 0.24 + 0.46 * showcase - 0.10 * greet_fox

    # Elastic upward hop recoil from Blood beaver_bounce + industrious trot
    hop = -18.5 * max(0.0, bounce)
    bob = move * (3.2 * sin(step * 2)) + 1.2 * sin(t * 4.5) + hop
    body_pitch = 0.10 * max(0.0, gnaw) - 0.12 * max(0.0, bounce) + 0.05 * slap

    def P(a, b, c=0.0):
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(body_pitch), sin(body_pitch)
        a1 = a * cp - b * sp
        b1 = a * sp + b * cp
        return (
            x + size * (a1 * ca - c * sa),
            y + size * b1,
            z + size * (a1 * sa + c * ca),
        )

    def B(a, b, c, radii, color, pitch=0.0, glow=0.26, sides=12):
        ball(
            P(a, b, c),
            tuple(size * d for d in radii),
            color,
            pitch + body_pitch,
            -turn,
            n=sides,
            lit=glow,
        )

    # Ground contact shadow (shrinks subtly while hopping on bounce!)
    sh_scale = max(0.65, 1.0 - 0.22 * max(0.0, bounce))
    ball(
        (x - size * 6, y + 5, z - 4),
        (size * 44 * sh_scale, size * 1.8, size * 15 * sh_scale),
        0x35271C,
        yaw=-turn,
        n=10,
        lit=0.05,
    )

    # Chunky pear-shaped Beaver torso
    B(-12, -33 + bob, 0, (42, 27, 27), fur_rich, -0.06, glow=0.26)
    B(-34, -30 + bob, 0, (25, 24, 26), fur_dark, 0.05, glow=0.22)
    B(14, -35 + bob, 0, (22, 23, 22), fur_rich, -0.08, glow=0.28)
    B(-2, -23 + bob, 0, (32, 16, 22), fur_warm, 0.0, glow=0.30)

    # Iconic BROAD FLAT CROSS-HATCHED PADDLE TAIL driven by Blood beaver_slap!
    # Slight roll (~0.48 rad) presents the broad cross-hatched paddle face toward camera even at peak windup!
    tail_ang = 0.08 + 0.86 * slap
    tx0, ty0, tz0 = -43, -22 + bob, 0
    ct, st = cos(tail_ang), sin(tail_ang)
    cr, sr = cos(0.46), sin(0.46)

    def T(u, v, w=0.0):
        # Roll paddle face gently toward camera (+c / -b) so wide flat silhouette & cross-hatch pop!
        v1 = v * cr - w * sr
        w1 = v * sr + w * cr
        return P(tx0 - u * ct - v1 * st, ty0 - u * st + v1 * ct, tz0 + w1)

    for u, r_len, r_w in [(15, 16, 14.0), (35, 19, 19.5), (55, 16, 17.5), (70, 11, 11.5)]:
        ball(
            T(u, 0, 0),
            (size * r_len, size * 5.2, size * r_w),
            tail_col,
            tail_ang + body_pitch,
            -turn,
            pitch=0.46,
            n=10,
            lit=0.30,
        )
    # Crisp lighter crisscross scaly diamond ridges on the paddle face
    for u_i in (19, 34, 49, 62):
        w_span = 13.0 if u_i in (34, 49) else 9.0
        tube(T(u_i - 6.5, -5.6, -w_span), T(u_i + 6.5, -5.6, w_span), size * 1.5, size * 1.5, 0x747088, n=5, lit=0.55)
        tube(T(u_i - 6.5, -5.6, w_span), T(u_i + 6.5, -5.6, -w_span), size * 1.5, size * 1.5, 0x747088, n=5, lit=0.55)

    # Sturdy webbed hind feet & nimble front paws
    for side in (-1, 1):
        for idx, anchor in enumerate((-30, 18)):
            swing = sin(step + pi * (idx + (side == 1)))
            lift_f = max(0.0, swing) * move * 8.5
            is_front = idx == 1
            act = greet_wave * 0.88 if (side == 1 and is_front) else 0.0
            gnaw_hold = 0.45 * max(0.0, gnaw) if is_front else 0.0
            wiggle = sin(t * 15.0) * 5.5 * act

            hip = P(anchor, -20 + bob * 0.7, side * 16)
            knee = P(
                anchor + 5 * swing * move + 12 * (act + gnaw_hold * 0.6),
                -11 + bob * 0.4 - lift_f * 0.4 - 13 * act - 6 * gnaw_hold,
                side * (17 + 4 * act),
            )
            fa = anchor + 8 * swing * move + 22 * act + 12 * gnaw_hold + wiggle * 0.5
            fb = -4 + hop * 0.45 - lift_f - 26 * act - 10 * gnaw_hold + wiggle * 0.4
            fc = side * (17 + 7 * act - 4 * gnaw_hold)
            foot = P(fa, fb, fc)

            tube(hip, knee, size * 8.4, size * 6.4, fur_dark, n=10)
            tube(knee, foot, size * 6.2, size * 5.0, paw_col, n=10)
            B(fa + 4, fb + 1, fc, (11.5 if not is_front else 8.2, 4.8, 8.8 if not is_front else 6.6), paw_col, glow=0.22, sides=10)

    # Expressive industrious Beaver head with rapid Blood gnaw nods & twin buck teeth!
    head_yaw = turn + 0.24 * showcase
    gnaw_nod = 0.34 * gnaw
    head_tilt = 0.09 * greet_wave * sin(t * 9.0)
    hx, hy, hz = P(31, -46 + bob + 4.5 * gnaw, 0)

    def H(a, b, c):
        # Pitch nose down during wood-gnaw chomps
        cg, sg = cos(gnaw_nod), sin(gnaw_nod)
        a0 = a * cg - b * sg
        b0 = a * sg + b * cg
        b1 = b0 * cos(head_tilt) - c * sin(head_tilt)
        c1 = b0 * sin(head_tilt) + c * cos(head_tilt)
        ca, sa = cos(head_yaw), sin(head_yaw)
        return (
            hx + size * (a0 * ca - c1 * sa),
            hy + size * b1,
            hz + size * (a0 * sa + c1 * ca),
        )

    def HB(a, b, c, radii, color, pitch=0.0, glow=0.30, sides=12):
        ball(H(a, b, c), tuple(size * d for d in radii), color, pitch + gnaw_nod, -head_yaw, n=sides, lit=glow)

    HB(0, 0, 0, (24, 21, 22), fur_rich, glow=0.30)
    for side in (-1, 1):
        # Plump rounded beaver cheeks & neat small round ears
        HB(11, 8, side * 14, (13.5, 11.5, 11), fur_warm, glow=0.34, sides=10)
        HB(-7, -15, side * 16.5, (6.8, 7.2, 4.8), fur_dark, glow=0.26, sides=10)
        HB(-5.5, -14.5, side * 17.0, (4.0, 4.4, 3.0), fur_warm, glow=0.34, sides=8)
    # Rounded muzzle + glossy dark button nose
    HB(19, 5, 0, (14.5, 11.2, 13.5), muzzle, glow=0.34, sides=10)
    HB(31, 2.5, 0, (6.2, 5.2, 7.0), ink, glow=0.40, sides=10)
    HB(32.5, 0.8, -1.8, (1.8, 1.4, 1.8), 0x99909C, glow=0.80, sides=8)

    # SIGNATURE TWIN IVORY BUCK TEETH right below the nose!
    for side in (-1, 1):
        HB(29.5, 13.5, side * 3.4, (3.2, 6.2, 2.9), tooth_col, glow=0.92, sides=8)
    # Cute whisker dots / smile crease
    for side in (-1, 1):
        tube(H(28, 8.5, 0), H(23, 10.2, side * 8.0), size * 1.4, size * 1.0, ink, n=6, lit=0.75)

    # Bright cheerful storybook eyes + expressive brows
    blink_idle = 1.0 - 0.90 * max(bell(i, 2.0) for i in (114, 198, 264, 344))
    for side in (-1, 1):
        ey_h = 6.8 * blink_idle
        HB(15.5, -3.5, side * 14.5, (5.2, ey_h, 6.2), cream_eye, glow=0.97, sides=10)
        HB(18.2, -3.5, side * 15.2, (3.4, ey_h * 0.86, 4.2), ink, glow=1.0, sides=10)
        if blink_idle > 0.45:
            HB(20.0, -5.6, side * 15.8, (1.6, 1.6, 1.6), 0xFFFFFF, glow=1.0, sides=8)
        brow_lift = -1.8 * max(0.0, bounce) + 1.8 * max(0.0, gnaw)
        tube(
            H(18.5, -11.0 + brow_lift, side * 9.5),
            H(13.0, -11.8, side * 18.5),
            size * 2.2,
            size * 1.8,
            ink,
            n=6,
            lit=0.80,
        )


def draw_wolf_ledge():
    """Natural rocky-moss stepped cliff ledge behind & along the moss root for the 4-wolf pack."""
    rock_a = 0x524F68
    rock_b = 0x413E56
    rock_hi = 0x67647E
    moss_a = 0x6D9B3A
    moss_b = 0x87B240
    boulders = [
        ((354, 838, 162), (76, 36, 48), rock_a, -0.06),
        ((354, 811, 164), (66, 12, 42), moss_a, -0.05),
        ((518, 854, 164), (72, 34, 46), rock_b, 0.08),
        ((518, 828, 166), (62, 11, 40), moss_b, 0.06),
        ((430, 846, 168), (82, 32, 46), rock_hi, 0.02),
        ((430, 822, 170), (70, 10, 38), moss_a, 0.0),
        ((368, 874, 224), (56, 22, 34), rock_b, -0.08),
        ((368, 858, 224), (48, 8, 28), moss_b, -0.06),
    ]
    for pos, rad, col, roll in boulders:
        ball(pos, rad, col, roll, n=8, lit=0.14)


def wolf(x, y, z, size, step, move, howl_sig, turn, palette, paw_sig=0.0):
    """Storybook low-poly Timber Wolf with Blood skyward chorus howl & moonlight breath wisps."""
    coat, saddle, ruff, ear_in, eye_gold = palette
    ink = 0x171321
    mouth_dark = 0x2B1626
    paw_dark = 0x333747

    howl = max(0.0, min(1.12, howl_sig))
    greet_wave = max(0.0, min(1.0, paw_sig))

    bob = move * (3.2 * sin(step * 2)) + 1.2 * sin(t * 3.6 + x * 0.02) - 3.5 * howl
    # Noble proud chest lift when howling
    body_pitch = -0.11 * howl - 0.04 * greet_wave

    def P(a, b, c=0.0):
        ca, sa = cos(turn), sin(turn)
        cp, sp = cos(body_pitch), sin(body_pitch)
        a1 = a * cp - b * sp
        b1 = a * sp + b * cp
        return (
            x + size * (a1 * ca - c * sa),
            y + size * b1,
            z + size * (a1 * sa + c * ca),
        )

    def B(a, b, c, radii, color, pitch=0.0, glow=0.26, sides=12):
        ball(
            P(a, b, c),
            tuple(size * d for d in radii),
            color,
            pitch + body_pitch,
            -turn,
            n=sides,
            lit=glow,
        )

    # Contact shadow
    ball(
        (x, y + 5, z - 4),
        (size * 38, size * 1.8, size * 13),
        0x312622,
        yaw=-turn,
        n=10,
        lit=0.05,
    )

    # Sleek athletic canine torso + dark dorsal saddle + luminous snow-cream chest ruff
    B(-6, -37 + bob, 0, (42, 20, 20), coat, -0.04, glow=0.28)
    B(-12, -44 + bob, 0, (36, 13, 18), saddle, -0.05, glow=0.22)
    B(-34, -34 + bob, 0, (20, 19, 18), coat, 0.06, glow=0.26)
    # Swelling fluffy chest ruff!
    ruff_s = 1.0 + 0.14 * howl
    B(20, -39 + bob, 0, (22 * ruff_s, 23 * ruff_s, 21 * ruff_s), ruff, -0.10, glow=0.46)
    B(10, -27 + bob, 0, (26, 14, 17), ruff, 0.0, glow=0.40)

    # Fluffy bushy wolf tail lifting gently during howl & wagging warmly on greeting
    tail_pts = []
    wag = sin(t * 9.0 + x * 0.05) * (0.35 + 0.85 * greet_wave)
    for k in range(8):
        u = k / 7.0
        tx = -42 - 38 * u
        ty = -36 + bob + 14 * u * (1.0 - 0.85 * howl) - 16 * howl * u * u
        tz = 10 * u * wag
        rad = size * (5.5 + 5.2 * sin(pi * u) - 1.8 * u)
        tail_pts.append((*P(tx, ty, tz), rad))
    chain(tail_pts[:5], saddle)
    chain(tail_pts[4:], ruff)

    # Four slender agile wolf legs
    for side in (-1, 1):
        for idx, anchor in enumerate((-32, 18)):
            swing = sin(step + pi * (idx + (side == 1)))
            lift_f = max(0.0, swing) * move * 11.0
            is_front = idx == 1
            act = greet_wave * 0.85 if (side == 1 and is_front) else 0.0
            wiggle = sin(t * 14.0) * 5.0 * act

            hip = P(anchor, -28 + bob * 0.7, side * 14)
            knee = P(
                anchor + 6 * swing * move + 12 * act,
                -15 + bob * 0.3 - lift_f * 0.4 - 14 * act,
                side * (14.5 + 3 * act),
            )
            fa = anchor + 11 * swing * move + 24 * act + wiggle * 0.5
            fb = -4 - lift_f - 26 * act + wiggle * 0.4
            fc = side * (14.5 + 6 * act)
            foot = P(fa, fb, fc)

            tube(hip, knee, size * 7.2, size * 5.2, coat, n=9)
            tube(knee, foot, size * 5.0, size * 3.8, ruff, n=9)
            B(fa + 3, fb + 1, fc, (7.5, 4.2, 5.8), paw_dark, glow=0.22, sides=8)

    # Neck extending smoothly skyward during chorus howl
    neck_base = P(22, -46 + bob, 0)
    hx, hy, hz = P(31 - 4 * howl, -62 + bob - 13 * howl, 0)
    tube(neck_base, (hx, hy + size * 6, hz), size * 15.5, size * 12.5, ruff, n=10, lit=0.38)
    tube(P(16, -50 + bob, 0), (hx - size * 4, hy + size * 3, hz), size * 12.0, size * 10.5, saddle, n=10, lit=0.24)

    # Head tilts sharply skyward (~56 degrees) for the chorus howl!
    head_pitch = -0.98 * howl + 0.06 * sin(t * 6.0) * howl
    head_yaw = turn
    head_tilt = 0.08 * greet_wave * sin(t * 8.0)

    def H(a, b, c):
        # Pitch upward around local c-axis (negative pitch rotates +a snout toward -b sky!)
        cp, sp = cos(head_pitch), sin(head_pitch)
        a0 = a * cp - b * sp
        b0 = a * sp + b * cp
        b1 = b0 * cos(head_tilt) - c * sin(head_tilt)
        c1 = b0 * sin(head_tilt) + c * cos(head_tilt)
        ca, sa = cos(head_yaw), sin(head_yaw)
        return (
            hx + size * (a0 * ca - c1 * sa),
            hy + size * b1,
            hz + size * (a0 * sa + c1 * ca),
        )

    def HB(a, b, c, radii, color, pitch=0.0, glow=0.30, sides=12):
        ball(H(a, b, c), tuple(size * d for d in radii), color, pitch + head_pitch, -head_yaw, n=sides, lit=glow)

    # Noble wolf skull, cheek ruffs & tall pointed triangular ears
    HB(0, 0, 0, (21, 18, 19), coat, glow=0.30)
    HB(-3, -6, 0, (19, 13, 17), saddle, glow=0.24)
    for side in (-1, 1):
        HB(2, 6, side * 14.5, (13, 10, 9), ruff, glow=0.46, sides=10)
        # Tall pointed ears angling slightly back during peak howl
        eb_a = -4 - 7 * howl
        eb_b = -34 + 5 * howl
        tube(H(-3, -13, side * 11), H(eb_a, eb_b, side * 15), size * 7.8, size * 1.6, saddle, n=8)
        tri(H(2, -13, side * 10), H(-4, -14, side * 15), H(eb_a + 1, eb_b + 4, side * 14.5), ear_in, lit=0.42)

    # Elongated wolf muzzle & howling "O" mouth
    HB(20, 3, 0, (17.5, 9.2, 10.2), coat, 0.04, glow=0.32, sides=10)
    HB(18, 8.5, 0, (15.5, 6.2, 9.2), ruff, 0.05, glow=0.44, sides=10)
    HB(34, 1.5, 0, (5.2, 4.4, 5.4), ink, glow=0.45, sides=8)

    if howl > 0.25:
        # Open howling "O" muzzle with dropped lower jaw + luminous rising moonlight howl wisps!
        HB(26, 10.2, 0, (7.4, 6.2 * howl, 5.4 * howl), mouth_dark, glow=0.72, sides=8)
        HB(20, 14.8, 0, (12.0, 4.0, 7.0), ruff, 0.22 * howl, glow=0.44, sides=8)
        snout_tip = H(38, 5, 0)
        for wk in range(4):
            u = (t * 1.45 + wk * 0.25 + x * 0.013) % 1.0
            wx = snout_tip[0] + size * (12 * cos(turn) * u + 8 * sin(t * 5 + wk))
            wy = snout_tip[1] - size * (12 + 52 * u)
            wz = snout_tip[2] + size * (12 * sin(turn) * u)
            rad = size * (5.6 * sin(u * pi) * howl)
            ball((wx, wy, wz), (rad, rad * 0.85, rad), 0xD4F2FF if wk % 2 == 0 else 0xFFF5D2, n=8, lit=0.98)
    else:
        for side in (-1, 1):
            tube(H(30, 8.5, 0), H(22, 9.5, side * 6.5), size * 1.3, size * 1.0, ink, n=6, lit=0.75)

    # Eyes: bright amber-gold alert eyes -> focused closed howling arcs when howling!
    blink_idle = 1.0 - 0.90 * max(bell(i, 2.1) for i in (110, 214, 338))
    for side in (-1, 1):
        if howl > 0.42:
            chain(
                [
                    (*H(11.0, -3.5, side * 12.2), size * 1.8),
                    (*H(15.5, -5.2, side * 13.0), size * 2.0),
                    (*H(19.5, -3.2, side * 11.4), size * 1.7),
                ],
                ink,
            )
        else:
            ey_h = 5.6 * blink_idle
            HB(14.5, -3.2, side * 12.0, (4.8, ey_h, 5.4), eye_gold, glow=0.95, sides=10)
            HB(17.2, -3.2, side * 12.6, (3.0, ey_h * 0.82, 3.6), ink, glow=1.0, sides=10)
            if blink_idle > 0.45:
                HB(18.8, -4.8, side * 13.1, (1.4, 1.4, 1.4), 0xFFFFFF, glow=1.0, sides=8)
            tube(H(17.5, -9.2, side * 8.2), H(11.5, -10.5, side * 15.2), size * 2.0, size * 1.6, saddle, n=6, lit=0.55)


def render(key):
    global f, t, v, wave, lag
    if len(key) == 4:
        v, f, profile, out_dir = key
    else:
        v, f = key
        profile = default_animal()
        out_dir = "frames"

    i = 1065 + f
    j.I = i
    j.T = i / 30
    j.f = i - 765
    j.t = t = j.f / 30

    row = timing[f]
    walk, wave, lag, r0, r1, r2, lunge, shake = row[:8]
    c_breath, c_yuzu, c_ear, c_blink = row[8:12]
    o_spread, o_flap, o_smile = row[12:15]
    b_gnaw, b_slap, b_bounce = row[15:18]
    w_alpha, w_p1, w_p2, w_p3 = row[18:22]

    j.answers = [r0, r1, r2]
    j.attention = [
        ramp(a, a + 14) - 0.82 * ramp(344, 377)
        for a in (116, 208, 249)
    ]
    j.blink_reply = [max(bell(a, 2.4), bell(a + 44, 2.3)) for a in (254, 283, 311)]
    j.gust, branch = j.wind[i, :2]
    j.load = 33 * scene.wind[min(419, j.f), 2]
    j.sw = 26 * branch + 7 * sin(2 * t)
    j.storm = 1 - ramp(-11, 59)
    j.flash = 0
    j.night = 1 - j.storm
    j.drift = j.wind[765:i, 0].sum()
    j.rows = []
    j.ground()
    j.tree()
    j.animals()
    j.air()

    x = 251 + 266 * walk
    move = max(0, min(1, (timing[min(f + 1, 389), 0] - timing[max(f - 1, 0), 0]) * 64))
    y = 872 - 34 * ease((x - 295) / 192)

    # Moss-covered root carrying the profile animal to the front of the trunk
    last = None
    for k in range(25):
        X = 246 + 13 * k
        Y = 872 - 34 * ease((X - 295) / 192)
        p = (X, Y + 24, 205)
        if last:
            tube(last, p, 26, 26, 0x794637, n=9)
            tube((last[0], last[1] - 20, 206), (X, Y + 4, 206), 6, 6, 0x93B735, n=7)
        last = p
    for k in range(5):
        ball(
            (252 + 16 * k, 857, 235),
            (16, 52 - 4 * k, 9),
            [0x468846, 0x76AB3C][k % 2],
            0.31 * k - 0.8,
        )

    # Animal-specific natural stage features
    if profile == "owl":
        draw_owl_perch()
    elif profile == "beaver":
        draw_beaver_log(b_gnaw)
    elif profile == "wolf_pack":
        draw_wolf_ledge()

    # Golden greeting sparkle burst when hero greets Fox (f=231..246)
    if v == 0:
        for k in range(6):
            u = ramp(231, 246)
            if 0 < u < 1:
                a = k * tau / 6
                ball(
                    (578 + 34 * u * cos(a), 742 + 34 * u * sin(a) - 17 * u, 240),
                    (3.3 * sin(u * pi),) * 3,
                    0xFFE18A,
                    lit=1,
                )
        # Signature showcase micro-particles per animal
        if profile == "honey_badger":
            u_stomp = ramp(134, 156)
            if 0 < u_stomp < 1:
                for k in range(7):
                    a = -0.3 + k * 0.48
                    rad = 22 + 54 * u_stomp
                    ball(
                        (
                            x + 48 + rad * cos(a),
                            y - 4 - 22 * sin(u_stomp * pi) - 8 * abs(sin(a)),
                            232 + 10 * sin(k),
                        ),
                        (4.4 * sin(u_stomp * pi),) * 3,
                        0xFFE38C if k % 2 == 0 else 0xA8E878,
                        n=8,
                        lit=0.95,
                    )
        elif profile == "capybara":
            u_zen = ramp(132, 168)
            if 0 < u_zen < 1:
                for k in range(6):
                    a = k * tau / 6 + u_zen * 1.4
                    rad = 26 + 26 * u_zen
                    ball(
                        (
                            x + 36 + rad * cos(a),
                            y - 84 - 22 * u_zen + 8 * sin(a),
                            234,
                        ),
                        (3.2 * sin(u_zen * pi),) * 3,
                        0xFFE07A if k % 2 == 0 else 0xC8F59A,
                        n=8,
                        lit=0.95,
                    )
        elif profile == "owl":
            u_feath = ramp(130, 178)
            if 0 < u_feath < 1:
                for k in range(6):
                    a = -2.4 + k * 0.95
                    rad = 38 + 56 * u_feath
                    ball(
                        (
                            446 + rad * cos(a),
                            746 + 18 * u_feath + 14 * sin(a + t * 2),
                            234,
                        ),
                        (5.2 * sin(u_feath * pi), 2.2 * sin(u_feath * pi), 2.0),
                        0xFFF1C8 if k % 2 == 0 else 0xF0BA6E,
                        a + u_feath * 2.0,
                        n=6,
                        lit=0.88,
                    )
        elif profile == "beaver":
            u_slap = ramp(164, 182)
            if 0 < u_slap < 1:
                for k in range(8):
                    a = -2.8 + k * 0.42
                    rad = 20 + 52 * u_slap
                    ball(
                        (
                            x - 52 + rad * cos(a),
                            y - 8 - 26 * sin(u_slap * pi) - 6 * abs(sin(a)),
                            226 + 8 * sin(k),
                        ),
                        (4.2 * sin(u_slap * pi),) * 3,
                        0xFFE48E if k % 2 == 0 else 0x9BE474,
                        n=8,
                        lit=0.95,
                    )

    # Render the selected AI profile animal
    if profile == "honey_badger":
        if f > 60:
            honey_badger(
                x, y, 212,
                1.12 * ramp(60, 88),
                x * 0.145,
                move,
                wave,
                lag,
                lunge,
                shake,
            )
    elif profile == "capybara":
        if f > 60:
            capybara(
                x, y, 212,
                1.08 * ramp(60, 88),
                x * 0.125,
                move,
                c_breath,
                c_yuzu,
                c_ear,
                c_blink,
                wave,
            )
    elif profile == "owl":
        if f > 60:
            arrive = ramp(60, 114)
            hop_fox = ramp(186, 224)
            ox = 190 + (446 - 190) * arrive + (514 - 446) * hop_fox
            oy = (
                556
                + (790 - 556) * arrive
                - 36 * sin(arrive * pi)
                + (783 - 790) * hop_fox
                - 28 * sin(hop_fox * pi)
            )
            oz = 166 + (216 - 166) * arrive
            barn_owl(
                ox, oy, oz,
                1.12 * ramp(60, 82),
                o_spread,
                o_flap,
                o_smile,
            )
    elif profile == "beaver":
        if f > 60:
            bx = 248 + 258 * walk
            by = 872 - 34 * ease((bx - 295) / 192)
            beaver(
                bx, by, 212,
                1.10 * ramp(60, 88),
                bx * 0.148,
                move,
                b_gnaw,
                b_slap,
                b_bounce,
                wave,
            )
    elif profile == "wolf_pack":
        pal_alpha = (0x8D98AC, 0x454D62, 0xF0F4FA, 0xD9A7B2, 0xFFB938)
        pal_p1 = (0x727D93, 0x3A4154, 0xDFE6F0, 0xC89AA8, 0xF5B33C)
        pal_p2 = (0x92877C, 0x4E4641, 0xF2EAE0, 0xD6A69E, 0xF0AE38)
        pal_p3 = (0xA3AEC4, 0x515C74, 0xF4F7FC, 0xE0B3BE, 0xFFC24A)

        showcase = ramp(112, 130) - ramp(186, 212)
        greet_fox = ramp(206, 236) - 0.45 * ramp(340, 376)

        # Alpha wolf leads onto the front root ledge, then advances to greet Fox
        if f > 58:
            alpha_x = 258 + 258 * walk
            alpha_y = 872 - 34 * ease((alpha_x - 295) / 192)
            alpha_turn = 0.30 + 0.46 * showcase - 0.16 * greet_fox
            wolf(
                alpha_x,
                alpha_y,
                210,
                1.00 * ramp(58, 86),
                alpha_x * 0.14,
                move,
                w_alpha,
                alpha_turn,
                pal_alpha,
                wave * ramp(212, 236),
            )
        # Packmate 1 steps onto upper-left rocky ledge (staggered arrival)
        if f > 68:
            u1 = ramp(68, 114)
            p1_x = 224 + (356 - 224) * u1
            p1_y = 836 + (808 - 836) * u1
            p1_move = max(0, min(1, 4.0 * u1 * (1 - u1)))
            wolf(
                p1_x,
                p1_y,
                164,
                0.84 * ramp(68, 92),
                p1_x * 0.15,
                p1_move,
                w_p1,
                0.56 + 0.16 * showcase,
                pal_p1,
            )
        # Packmate 2 steps onto upper-right rocky ledge (clear of Koala's feet)
        if f > 76:
            u2 = ramp(76, 122)
            p2_x = 408 + (518 - 408) * u2
            p2_y = 840 + (824 - 840) * u2
            p2_move = max(0, min(1, 4.0 * u2 * (1 - u2)))
            wolf(
                p2_x,
                p2_y,
                166,
                0.82 * ramp(76, 98),
                p2_x * 0.15,
                p2_move,
                w_p2,
                0.88 - 0.12 * greet_fox,
                pal_p2,
            )
        # Packmate 3 (smaller frost-silver scout/pup) steps onto front-left ledge
        if f > 82:
            u3 = ramp(82, 126)
            p3_x = 244 + (362 - 244) * u3
            p3_y = 876 + (856 - 876) * u3
            p3_move = max(0, min(1, 4.0 * u3 * (1 - u3)))
            wolf(
                p3_x,
                p3_y,
                224,
                0.70 * ramp(82, 104),
                p3_x * 0.18,
                p3_move,
                w_p3,
                0.48 + 0.22 * showcase,
                pal_p3,
            )
    else:
        if f > 60:
            ant(x, y, 207, 0.65 * ramp(60, 91), x * 0.152, move, True)
        for k in range(4):
            u = f - 147 - k * 18
            if u <= 0:
                continue
            dist = min(468 - k * 46, u * 2.35)
            X = 263 + min(286, dist) + 21 * ease((dist - 263) / 84)
            Y = 864 - 36 * ease(dist / 240) - max(0, dist - 273)
            z = 158 - 50 * ease((dist - 150) / 130)
            a = pi / 2 * ease((dist - 246) / 48)
            ant(
                X,
                Y,
                z,
                0.212 * ease(u / 18),
                dist * 0.36,
                float(dist < 468 - k * 46),
                False,
                a,
            )

    # Cluster of tiny wild flowers along the root
    for k in range(8):
        X = 287 + 41 * k
        Y = 880 - 24 * ease((X - 290) / 205)
        blossom((X, Y + 4 * sin(k * 3), 235), 4 + 0.8 * sin(k), k + 0.08 * sin(t * 3))

    def cam(a, X, Y, z, yaw):
        return a, np.array([X, Y, log(z), yaw])

    if profile == "owl":
        keys = [
            cam(0, 540, 650, 1.02, 0.06),
            cam(60, 540, 650, 0.97, 0.08),
            cam(118, 448, 766, 2.85, -0.04),
            cam(155, 452, 764, 3.05, -0.02),
            cam(195, 496, 774, 2.80, 0.00),
            cam(228, 558, 772, 2.45, 0.025),
            cam(255, 576, 748, 2.02, 0.042),
            cam(296, 556, 674, 1.60, -0.050),
            cam(334, 543, 637, 1.21, 0.01),
            cam(389, 540, 642, 0.92, 0.11),
        ]
    elif profile == "wolf_pack":
        keys = [
            cam(0, 540, 650, 1.02, 0.06),
            cam(60, 540, 650, 0.97, 0.08),
            cam(118, 434, 796, 2.45, -0.05),
            cam(162, 438, 790, 2.60, -0.03),
            cam(196, 486, 794, 2.45, 0.00),
            cam(228, 546, 782, 2.35, 0.025),
            cam(255, 572, 750, 2.00, 0.042),
            cam(296, 556, 674, 1.60, -0.050),
            cam(334, 543, 637, 1.21, 0.01),
            cam(389, 540, 642, 0.92, 0.11),
        ]
    elif profile in {"honey_badger", "capybara", "beaver"}:
        keys = [
            cam(0, 540, 650, 1.02, 0.06),
            cam(60, 540, 650, 0.97, 0.08),
            cam(118, 434, 822, 3.20, -0.06),
            cam(155, 450, 830, 3.55, -0.03),
            cam(195, 498, 816, 3.15, -0.01),
            cam(228, 565, 790, 2.65, 0.025),
            cam(255, 578, 755, 2.08, 0.042),
            cam(296, 556, 674, 1.60, -0.050),
            cam(334, 543, 637, 1.21, 0.01),
            cam(389, 540, 642, 0.92, 0.11),
        ]
    else:
        keys = [
            cam(0, 540, 650, 1.02, 0.06),
            cam(60, 540, 650, 0.97, 0.08),
            cam(123, 435, 792, 2.85, -0.09),
            cam(163, 445, 825, 4.32, -0.05),
            cam(220, 580, 790, 2.75, 0.025),
            cam(250, 583, 759, 2.11, 0.045),
            cam(294, 558, 674, 1.63, -0.055),
            cam(333, 543, 637, 1.22, 0.01),
            cam(389, 540, 642, 0.92, 0.11),
        ]

    for (a, start), (b, end) in zip(keys, keys[1:]):
        if a <= f <= b:
            X, Y, l, yaw = start + (end - start) * ramp(a, b)
            break
    zoom = exp(l)
    j.pan = -(X - 540) * zoom
    cam_vec = np.array(
        [yaw, zoom, j.pan, -(Y - 650) * zoom, j.storm, j.night, 0], float
    )
    buf = np.zeros((2450, 2160, 4), np.uint8)
    rows = np.asarray(j.rows, float)
    j.lib.render(buf.ctypes.data, rows.ctypes.data, len(rows), cam_vec.ctypes.data)
    world = Image.fromarray(cv2.resize(buf, (1080, 1225), interpolation=cv2.INTER_AREA))
    img = j.sky()
    img.paste(world, (0, 0), world)
    j.finish(img)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(f"{out_dir}/{v}-{f:03}.jpg", quality=97, subsampling=0)


def parse_args(argv):
    parser = argparse.ArgumentParser(description="Render Blood+Python AI animal frames")
    parser.add_argument(
        "--animal",
        choices=sorted(VALID_ANIMALS),
        default=None,
        help="Animal profile to render (overrides RECAP_ANIMAL and recap-data.json)",
    )
    parser.add_argument(
        "--out",
        default="frames",
        help="Output directory for rendered frames (default: frames)",
    )
    parser.add_argument(
        "frames",
        nargs="*",
        type=int,
        help="Specific local frame indices (0..389); defaults to all 390 frames",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args(sys.argv[1:])
    animal = args.animal or default_animal()
    out_dir = args.out
    frame_list = args.frames or list(range(390))
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    with Pool(6) as p:
        for n, _ in enumerate(
            p.imap(
                render,
                [(0, frame_idx, animal, out_dir) for frame_idx in frame_list],
            )
        ):
            if n % 60 == 0:
                print(f"[{animal}] rendered {n}/{len(frame_list)}", flush=True)
