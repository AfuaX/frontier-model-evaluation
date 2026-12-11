"""Regenerate original benchmark graphics; no fonts or external data needed."""

from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent / "images"
SIZE = (384, 288)
INK = "#20314a"
PAPER = "#ffffff"
RED = "#c62e38"
BLUE = "#2164b8"
GREEN = "#278740"


def save(name, render):
    im = Image.new("RGB", SIZE, PAPER)
    render(ImageDraw.Draw(im))
    im.save(OUT / name, format="PNG", compress_level=9)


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
    OUT.mkdir(exist_ok=True)
    save("count.png", count_draw)
    save("bars.png", bars_draw)
    save("left.png", lambda draw: spatial_draw(draw, True))
    save("right.png", lambda draw: spatial_draw(draw, False))


if __name__ == "__main__":
    main()
