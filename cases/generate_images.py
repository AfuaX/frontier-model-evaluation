"""Render evaluation stimuli into a caller-specified directory."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = (384, 288)
INK = "#20314a"
PAPER = "#ffffff"
RED = "#c62e38"
BLUE = "#2164b8"
GREEN = "#278740"


def save(path, render):
    im = Image.new("RGB", SIZE, PAPER)
    render(ImageDraw.Draw(im))
    with path.open("xb") as target:
        im.save(target, format="PNG", compress_level=9)


def count_draw(draw):
    for x, y in [(85, 70), (193, 70), (298, 70), (85, 191), (298, 191)]:
        draw.ellipse((x - 27, y - 27, x + 27, y + 27), fill=BLUE)
    for x, y in [(30, 132), (354, 132), (192, 192)]:
        draw.rectangle((x - 14, y - 14, x + 14, y + 14), fill=RED)


def bars_draw(draw):
    base = 232
    for x, h, color in [(65, 72, RED), (155, 177, BLUE), (245, 122, GREEN)]:
        draw.rectangle((x, base - h, x + 53, base), fill=color)
    draw.line(((42, base + 2), (320, base + 2)), fill=INK, width=5)


def spatial_draw(draw, circle_left):
    cx, sx = (104, 276) if circle_left else (276, 104)
    draw.ellipse((cx - 40, 105, cx + 40, 185), fill=RED)
    draw.rectangle((sx - 40, 105, sx + 40, 185), fill=BLUE)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()
    fixtures = {
        "count.png": count_draw,
        "bars.png": bars_draw,
        "left.png": lambda draw: spatial_draw(draw, True),
        "right.png": lambda draw: spatial_draw(draw, False),
    }
    try:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for name in fixtures:
            if (args.out_dir / name).exists():
                raise FileExistsError(f"Refusing to overwrite {args.out_dir / name}")
        for name, render in fixtures.items():
            save(args.out_dir / name, render)
    except OSError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
