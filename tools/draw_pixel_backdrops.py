#!/usr/bin/env python3
"""Draw the original two-layer pixel scenery for the authored campaign."""

from pathlib import Path
import random

from PIL import Image, ImageDraw

SIZE = (384, 240)
COLUMNS = 8
PALETTES = [
    ("#30222b", "#52343b", "#59373a", "#744c3a", "#bd8250"),
    ("#26242e", "#393039", "#43333c", "#57414a", "#91756d"),
    ("#111a35", "#253d56", "#1a2a45", "#2e425a", "#95aabd"),
    ("#15252d", "#22464b", "#224047", "#30555a", "#588173"),
    ("#262a37", "#474651", "#3b3c4a", "#505064", "#b7996a"),
    ("#182235", "#2e4354", "#293849", "#384d59", "#8ba0a2"),
    ("#30242d", "#593d43", "#52333b", "#654345", "#9d7355"),
    ("#222933", "#3c4248", "#303844", "#404c54", "#8b7662"),
    ("#172735", "#2c4752", "#263b44", "#385662", "#719d9b"),
    ("#282032", "#4c3a4b", "#412d44", "#583e4c", "#a57b5c"),
    ("#1a2b48", "#3d5874", "#3f5b75", "#526d83", "#a9b5b6"),
    ("#302330", "#543b41", "#4f303b", "#683c44", "#ac715c"),
]


def rect(d, x, y, w, h, color):
    d.rectangle((x, y, x + w - 1, y + h - 1), fill=color)


def far_layer(stage, palette):
    top, bottom, shade, surface, light = palette
    image = Image.new("RGBA", SIZE, top)
    draw = ImageDraw.Draw(image)
    top_rgb, end_rgb = (bytes.fromhex(color[1:]) for color in (top, bottom))
    for y in range(0, SIZE[1], 12):
        amount = y / (SIZE[1] - 12)
        color = tuple(int(a + (b - a) * amount) for a, b in zip(top_rgb, end_rgb))
        rect(draw, 0, y, SIZE[0], 12, color)
    rng = random.Random(stage)
    if stage in (2, 10):
        for x, y in ((rng.randrange(384), rng.randrange(8, 102)) for _ in range(32)):
            rect(draw, x, y, 1, 1, light if y % 4 == 0 else surface)
        if stage == 10:
            for x, y, w in ((37, 61, 110), (218, 34, 96), (246, 94, 122)):
                rect(draw, x, y + 6, w, 4, "#62768a")
                rect(draw, x + 12, y + 1, w - 28, 7, "#566d85")
                rect(draw, x + 36, y, w - 49, 3, "#566d85")
    else:
        for x in range(20, 384, 64):
            rect(draw, x, 0, 3, 184, shade)
            rect(draw, x + 3, 0, 1, 184, surface)
        for y in range(17, 200, 36):
            rect(draw, 0, y, 384, 1, shade)
    return image


def near_layer(stage, palette):
    _, _, dark, mid, light = palette
    image = Image.new("RGBA", SIZE)
    draw = ImageDraw.Draw(image)

    def bar(x, y, w, h, color=mid):
        rect(draw, x, y, w, h, color)

    def arch(x, y, width, height, surface=mid, shadow=dark):
        draw.rounded_rectangle((x, y, x + width, y + height), width // 2, fill=surface)
        draw.rounded_rectangle((x + 5, y + 6, x + width - 5, y + height + 1), width // 2 - 5, fill=shadow)

    def wheel(x, y, radius):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=dark, outline=mid, width=3)
        bar(x - radius + 3, y - 1, radius * 2 - 5, 3)
        bar(x - 1, y - radius + 3, 3, radius * 2 - 5)
        bar(x - 3, y - 3, 7, 7, light)

    if stage == 0:
        for x, y, w in ((17, 47, 59), (141, 38, 71), (277, 49, 74)):
            arch(x, y, w, 85)
            bar(x + 11, y + 27, w - 20, 29, "#80583f")
            bar(x + w // 2, y + 19, 3, 46, mid)
            bar(x + 10, y + 45, w - 18, 3, dark)
            bar(x + 6, y + 67, w - 7, 4, light)
        for x in (12, 118, 251):
            bar(x, 162, 85, 7, dark)
            bar(x, 162, 85, 2)
            for i, size in enumerate((13, 9, 15, 6)):
                xx = x + 7 + i * 19
                bar(xx, 162 - size, 12, size, dark)
                bar(xx + 2, 163 - size, 8, 3)
    elif stage == 1:
        for x in (8, 134, 260):
            arch(x, 35, 101, 138)
            for i in range(3):
                xx = x + 9 + i * 26
                draw.ellipse((xx, 125 - i * 4, xx + 28, 164 - i * 4), fill=mid, outline=dark, width=2)
                bar(xx + 3, 139 - i * 4, 22, 2, light)
                bar(xx + 3, 151 - i * 4, 22, 2, dark)
    elif stage == 2:
        for x, y, w in ((11, 128, 38), (62, 111, 44), (118, 146, 34), (172, 105, 61),
                        (241, 134, 44), (298, 121, 34), (342, 138, 29)):
            bar(x, y, w, 240 - y, dark)
            bar(x + 3, y - 3, w - 4, 3, mid)
            bar(x + w - 11, y - 17, 6, 14, dark)
            for xx in range(x + 7, x + w - 5, 12):
                bar(xx, y + 8, 4, 6, "#665b62")
    elif stage == 3:
        for x in (14, 142, 270):
            arch(x, 57, 91, 147)
            bar(x + 10, 123, 71, 3)
            for delta in (22, 38, 53, 69):
                bar(x + delta, 109, 3, 76)
        for x in range(12, 371, 44):
            bar(x, 183 + x % 9, 32, 1, light)
            bar(x + 12, 190 + x % 9, 14, 1, mid)
    elif stage == 4:
        bar(0, 54, 384, 8, dark)
        for x in (29, 125, 221, 317):
            bar(x + 15, 54, 3, 26, dark)
            bar(x, 80, 33, 6)
            bar(x + 5, 86, 23, 3, light)
            bar(x - 8, 115, 49, 59, dark)
            bar(x - 4, 118, 41, 5)
            bar(x + 11, 125, 21, 2, "#7b716a")
    elif stage == 5:
        for x in (12, 109, 207, 304):
            arch(x, 42, 64, 130)
            bar(x + 9, 77, 45, 37, "#223140")
            bar(x + 13, 81, 37, 2, light)
            bar(x + 14, 94, 19, 2, mid)
            bar(x + 41, 85, 4, 22, dark)
        bar(0, 183, 384, 3, dark)
    elif stage == 6:
        for x, y, h in ((33, 67, 117), (174, 51, 153), (319, 81, 106)):
            bar(x, y, 7, h, dark)
            bar(x, y, 57, 5)
            draw.line((x + 7, y + 40, x + 55, y + 5), fill=mid, width=3)
            bar(x + 49, y + 4, 1, 53, light)
            bar(x + 45, y + 56, 9, 4, mid)
            wheel(x + 17, 174, 23)
    elif stage == 7:
        for x in (12, 131, 250):
            bar(x, 69, 82, 71, dark)
            for col in range(4):
                bar(x + 5 + col * 19, 75, 15, 59, mid)
                bar(x + 7 + col * 19, 78, 4, 3, light)
            wheel(x + 40, 160, 19)
        bar(0, 49, 384, 7, dark)
    elif stage == 8:
        for x in (22, 143, 266):
            bar(x, 80, 58, 69, dark)
            bar(x + 4, 84, 49, 51)
            for y in range(88, 125, 6):
                bar(x + 13, y, 31, 2, dark)
                bar(x + 13, y, 3, 2, light)
            bar(x + 8, 151, 42, 4, mid)
    elif stage == 9:
        for x, y, r in ((54, 85, 37), (166, 115, 23), (295, 74, 35)):
            wheel(x, y, r)
            for dx, dy in ((0, -r + 6), (0, r - 6), (-r + 6, 0), (r - 6, 0)):
                bar(x + dx - 1, y + dy - 1, 3, 3, light)
            draw.line((x, y, x + r // 2, y - r // 2), fill=light, width=2)
            bar(x - 1, y + r, 3, 30)
    elif stage == 10:
        for x in (24, 126, 234, 334):
            draw.line((x, 151, x + 48, 132), fill=dark, width=3)
            bar(x + 4, 151, 6, 89)
            bar(x + 41, 137, 4, 103)
            bar(x + 37, 166, 13, 2, light)
        bar(0, 192, 384, 6, dark)
    elif stage == 11:
        for x, y in ((18, 52), (148, 67), (276, 46)):
            bar(x + 29, 22, 9, 150, dark)
            bar(x, y + 47, 75, 8)
            draw.ellipse((x + 7, y, x + 35, y + 28), fill=dark, outline=mid, width=3)
            draw.line((x + 22, y + 15, x + 26, y + 7), fill=light, width=2)
            bar(x + 43, y + 4, 22, 21, dark)
            for k in range(3):
                bar(x + 45, y + 8 + k * 5, 14, 1, light if k == 1 else mid)
    return image


def main():
    atlas = Image.new("RGBA", (COLUMNS * SIZE[0], 3 * SIZE[1]))
    for stage, palette in enumerate(PALETTES):
        for layer, image in enumerate((far_layer(stage, palette), near_layer(stage, palette))):
            index = stage * 2 + layer
            atlas.paste(image, ((index % COLUMNS) * SIZE[0], (index // COLUMNS) * SIZE[1]))
    destination = Path(__file__).resolve().parents[1] / "pixel/art/backdrops.png"
    atlas.save(destination, optimize=True)


if __name__ == "__main__":
    main()
