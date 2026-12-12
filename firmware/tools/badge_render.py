"""PC-side copy of the badge's nametag renderer (device/ui.py + device/apps/nametag.py).

Uses the same .fnt fonts and .bit images as the badge, so the preview matches the e-ink
pixel for pixel. Keep draw_badge() in step with device/apps/nametag.py.
"""
import os, struct
from PIL import Image

W, H = 296, 128
WHITE, BLACK = 255, 0
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "device", "fonts"))
BAND, TOP = 36, 26


def hlsb_to_image(data, w, h):
    """MONO_HLSB bytes (bit set = ink) -> PIL '1' mask (ink = 1)."""
    stride = (w + 7) // 8
    return Image.frombytes("1", (w, h), bytes(data[:stride * h]))


class Font:
    def __init__(self, path):
        d = open(path, "rb").read()
        assert d[:2] == b"TF", path
        self.h, self.ascent, n = d[3], d[4], d[5]
        self.glyphs = {}
        base = 6 + n * 5
        for i in range(n):
            code, adv, w, off = struct.unpack_from("<BBBH", d, 6 + i * 5)
            stride = (w + 7) // 8
            self.glyphs[code] = (adv, hlsb_to_image(d[base + off: base + off + stride * self.h], w, self.h))

    def get(self, ch):
        return self.glyphs.get(ord(ch)) or self.glyphs.get(63)

    def width(self, s):
        return sum(self.get(c)[0] for c in s if self.get(c))


_fonts = {}


def font(name):
    if name not in _fonts:
        _fonts[name] = Font(os.path.join(FONT_DIR, name + ".fnt"))
    return _fonts[name]


def load_bit(path):
    """.bit file -> PIL '1' mask (ink = 1), or None."""
    try:
        d = open(path, "rb").read()
    except OSError:
        return None
    w, h = d[0] | d[1] << 8, d[2] | d[3] << 8
    return hlsb_to_image(d[4:], w, h)


def save_bit(mask, path):
    """PIL '1' image (ink = 1) -> .bit file."""
    w, h = mask.size
    data = bytes((w & 255, w >> 8, h & 255, h >> 8)) + mask.convert("1").tobytes()
    with open(path, "wb") as f:
        f.write(data)


class Canvas:
    def __init__(self):
        self.im = Image.new("L", (W, H), WHITE)

    def fill(self, c):
        self.im.paste(c, (0, 0, W, H))

    def fill_rect(self, x, y, w, h, c):
        if w > 0 and h > 0:
            self.im.paste(c, (x, y, x + w, y + h))

    def hline(self, x, y, w, c):
        self.fill_rect(x, y, w, 1, c)

    def blit(self, mask, x, y, c):
        self.im.paste(c, (x, y), mask)

    def text(self, s, x, y, f, c=BLACK):
        fo = font(f)
        for ch in s:
            g = fo.get(ch)
            if g:
                self.blit(g[1], x, y, c)
                x += g[0]
        return x

    def text_center(self, s, cx, y, f, c=BLACK):
        self.text(s, cx - width(s, f) // 2, y, f, c)


def width(s, f):
    return font(f).width(s)


def fit(s, maxw, fonts=("c40", "c30", "b22", "b16", "s14")):
    for f in fonts:
        if width(s, f) <= maxw:
            return f
    return fonts[-1]


def wrap(s, maxw, f):
    lines, cur = [], ""
    for w_ in s.split():
        t = (cur + " " + w_) if cur else w_
        if width(t, f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


def draw_badge(b, status="", img_root="."):
    """Render one badge dict. Image paths like "/img/x.bit" resolve under img_root.
    Returns (PIL 'L' image, list of warnings)."""
    warn = []
    cv = Canvas()

    def img(p):
        return load_bit(os.path.join(img_root, p.lstrip("/"))) if p else None

    photo = img(b.get("image"))
    lw = W - photo.size[0] if photo else W
    if photo:
        cv.blit(photo, lw, (H - photo.size[1]) // 2, BLACK)

    company = b.get("company", "")
    cv.fill_rect(0, 0, lw, TOP, BLACK)
    if company:
        f = fit(company, lw - 8, ("b22", "b16", "s14"))
        if width(company, f) > lw - 8:
            warn.append("Header text is too long and gets cut off")
        cv.text_center(company, lw // 2, (TOP - font(f).h) // 2 + 1, f, WHITE)

    details = b.get("details") or []
    icons = b.get("footer_icons") or []
    has_band = bool(status or details or icons)
    mid_top, mid_bot = TOP, (H - BAND if has_band else H)

    x0 = 6
    icon = img(b.get("icon"))
    if icon:
        cv.blit(icon, 6, mid_top + (mid_bot - mid_top - icon.size[1]) // 2, BLACK)
        x0 = 6 + icon.size[0] + 6
    avail = lw - x0 - 6
    name = b.get("name", "")
    f = fit(name, avail, ("c40", "c30", "b22"))
    if width(name, f) <= avail:
        lines = [name]
    else:
        f = "b22"
        lines = wrap(name, avail, f)
        if len(lines) > 2 or any(width(l, f) > avail for l in lines):
            warn.append("Name is too long to fit")
        lines = lines[:2]
    fh = font(f).h
    y = mid_top + (mid_bot - mid_top - fh * len(lines)) // 2
    for ln in lines:
        cv.text_center(ln, x0 + avail // 2, y, f)
        y += fh

    by = H - BAND
    if status:
        cv.fill_rect(0, by, lw, BAND, BLACK)
        f = fit(status, lw - 8, ("b22", "b16"))
        if width(status, f) <= lw - 8:
            cv.text_center(status, lw // 2, by + (BAND - font(f).h) // 2, f, WHITE)
        else:
            ls = wrap(status, lw - 8, "s14")
            if len(ls) > 2:
                warn.append("Status is too long: only 2 lines fit")
            ls = ls[:2]
            yy = by + (BAND - 17 * len(ls)) // 2
            for ln in ls:
                cv.text_center(ln, lw // 2, yy, "s14", WHITE); yy += 17
    elif icons:
        cv.hline(0, by, lw, BLACK)
        n = len(icons)
        for i, p in enumerate(icons):
            m = img(p)
            if m:
                cx = lw * (2 * i + 1) // (2 * n)
                cv.blit(m, cx - 16, by + 2, BLACK)
    elif details:
        cv.hline(0, by, lw, BLACK)
        rh = BAND // 2
        for i, d in enumerate(details[:2]):
            t = d[0] if isinstance(d, list) else d
            if width(t, "s14") > lw:
                warn.append("Detail line %d is too long" % (i + 1))
            if i:
                cv.hline(0, by + rh * i, lw, BLACK)
            cv.text_center(t, lw // 2, by + rh * i + 1, "s14")
    return cv.im, warn


def status_fits(s, lw=192):
    if width(s, "b16") <= lw - 8:
        return True
    return len(wrap(s, lw - 8, "s14")) <= 2


def screen_from_bin(path):
    """Device framebuffer dump (MONO_VLSB, 1 = white) -> PIL 'L' (for tests)."""
    b = open(path, "rb").read()
    im = Image.new("L", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            px[x, y] = WHITE if b[(y >> 3) * W + x] >> (y & 7) & 1 else BLACK
    return im
