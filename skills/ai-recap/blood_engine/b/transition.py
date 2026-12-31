"""Pass a bough close to the camera on the four changes of composition."""

from PIL import Image, ImageDraw
import cv2, numpy as np
from math import cos, sin, pi
from functools import lru_cache


@lru_cache(None)
def leaves(night):
    # Faceted foreground leaves at three depths. The centre leaf covers the lens.
    im = Image.new("RGBA", (1680, 1080))
    d = ImageDraw.Draw(im)

    def leaf(x, y, rx, ry, angle, palette):
        def p(u, v):
            return x + u * rx * cos(angle) - v * ry * sin(angle), y + u * rx * sin(
                angle
            ) + v * ry * cos(angle)

        for direction in (-1, 1):
            for j in range(8):
                a = j * pi / 8
                b = (j + 1) * pi / 8
                v0 = p(cos(a), direction * sin(a) ** 1.55)
                v1 = p(cos(b), direction * sin(b) ** 1.55)
                c0 = p(cos(a), 0)
                c1 = p(cos(b), 0)
                d.polygon([v0, v1, c0], palette[(j + direction) % 3])
                d.polygon([c0, v1, c1], palette[(j + 2 * direction) % 4])
                d.line([v1, c1], palette[3], 4)
        d.line([p(-1, 0), p(1, 0)], palette[4], 9)

    colors = (
        ["#233371", "#3c4487", "#352958", "#554080", "#b670a2"]
        if night
        else ["#588638", "#75a141", "#3e702e", "#91b93d", "#d1da68"]
    )
    leaf(570, 286, 622, 335, 0.42, colors)
    leaf(1160, 884, 578, 378, 0.58, colors)
    leaf(826, 508, 910, 689, -0.88, colors)
    return cv2.GaussianBlur(np.array(im), (0, 0), 14)


def passby(im, i):
    for cue in [1185, 1305]:
        if -10 < i - cue < 11:
            # Fade into a pool of light. Keep the new performer visible on the cue.
            k = i - cue
            strength = (1 - abs(k) / 10) ** 2
            limit = 186 if k < 0 else 126
            mask = Image.new("L", (1080, 1920), int(limit * strength))
            im.paste((17, 21, 59), (0, 0, 1080, 1920), mask)
    for cut in [405, 540]:
        if cut - 7 <= i < cut + 7:
            offset = (i - cut + 0.5) / 6.5
            if cut in [540, 1305]:
                offset = -offset
            x = 570 + int(offset * 1220)
            fil = leaves(cut > 1000)
            if x >= 1680 or x <= -540:
                return im
            mask = np.zeros((960, 540, 4), np.uint8)
            mask[:, max(0, -x) : min(540, 1680 - x)] = fil[
                60:1020, max(0, x) : min(1680, x + 540)
            ]
            pane = Image.fromarray(cv2.resize(mask, (1080, 1920)))
            im.paste(pane, (0, 0), pane)
    return im
