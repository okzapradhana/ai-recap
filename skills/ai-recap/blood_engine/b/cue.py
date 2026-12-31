"""Composite the pre-rendered bird that drops the first letter."""
from functools import lru_cache
from pathlib import Path

from PIL import Image

ASSETS = Path(__file__).resolve().parents[2] / "assets/blood/bird"


@lru_cache(maxsize=25)
def layer_at(index):
    path = next(ASSETS.glob(f"{index:02d}-*.png"), None)
    if path is None:
        return None
    _, x, y = path.stem.split("-")
    with Image.open(path) as file:
        return file.convert("RGBA"), (int(x), int(y))


def flick(image, index):
    if index <= 24 and (layer := layer_at(index)) is not None:
        bird, position = layer
        image.paste(bird, position, bird)
