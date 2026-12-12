"""Render TTF fonts into the badge's 1-bit .fnt format (run on the PC: python tools/make_fonts.py).

Format (little endian):
  b"TF" ver(1)=1 height(1) ascent(1) count(1)
  count x [code(1) advance(1) width(1) offset(2)]
  glyph data: MONO_HLSB rows, stride (width+7)//8, `height` rows, bit set = ink
Fonts: Roboto / Roboto Condensed (Apache License 2.0).
"""
import os, struct
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "device", "fonts")
WINFONTS = r"C:\Windows\Fonts"
ASCII = "".join(chr(c) for c in range(32, 127))
DIGITS = "0123456789:+-. "

FONTS = [
    # name,  ttf file,                   px, chars
    ("s14", "Roboto_Regular.ttf", 14, ASCII),
    ("b16", "Roboto_Bold.ttf", 16, ASCII),
    ("b22", "Roboto_Bold.ttf", 22, ASCII),
    ("c30", "RobotoCondensed_Bold.ttf", 30, ASCII),
    ("c40", "RobotoCondensed_Bold.ttf", 40, ASCII),
    ("d56", "Roboto_Bold.ttf", 56, DIGITS),
    ("d84", "Roboto_Bold.ttf", 84, DIGITS),
]


def build(name, ttf, px, chars):
    font = ImageFont.truetype(os.path.join(WINFONTS, ttf), px)
    ascent, descent = font.getmetrics()
    h = ascent + descent
    if name.startswith("d"):          # digits: trim the empty space above/below figures
        top = min(font.getbbox(c)[1] for c in "0123456789")
        bot = max(font.getbbox(c)[3] for c in "0123456789")
    else:
        top, bot = 0, h
    h = bot - top
    table, data = [], bytearray()
    for ch in chars:
        adv = int(round(font.getlength(ch)))
        bbox = font.getbbox(ch)
        w = max(adv, bbox[2], 1)
        im = Image.new("1", (w, h), 0)
        d = ImageDraw.Draw(im)
        d.fontmode = "1"                # hinted, aliased: crisp on e-ink
        d.text((0, -top), ch, font=font, fill=1)
        stride = (w + 7) // 8
        g = bytearray(stride * h)
        p = im.load()
        for y in range(h):
            for x in range(w):
                if p[x, y]:
                    g[y * stride + (x >> 3)] |= 0x80 >> (x & 7)
        table.append((ord(ch), adv, w, len(data)))
        data += g
    assert len(data) < 65536 and h < 256
    out = bytearray(b"TF" + bytes((1, h, ascent - top, len(table))))
    for code, adv, w, off in table:
        out += struct.pack("<BBBH", code, adv, w, off)
    out += data
    with open(os.path.join(OUT, name + ".fnt"), "wb") as f:
        f.write(out)
    print("%-4s %-28s %3dpx h=%3d %5d bytes" % (name, ttf, px, h, len(out)))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for spec in FONTS:
        build(*spec)
