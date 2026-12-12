# Drawing helpers: fonts, images, layout. Surface: 296x128 MONO_VLSB, 1 = white, 0 = black.
import framebuf, struct

W, H = 296, 128
WHITE, BLACK = 1, 0

# palettes for blitting 1-bit HLSB sources (bit set = ink) onto the white=1 surface
_PAL_BLACK = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)
_PAL_BLACK.pixel(0, 0, 1); _PAL_BLACK.pixel(1, 0, 0)       # bg->white(key), ink->black
_PAL_WHITE = framebuf.FrameBuffer(bytearray(1), 2, 1, framebuf.MONO_HLSB)
_PAL_WHITE.pixel(0, 0, 0); _PAL_WHITE.pixel(1, 0, 1)       # bg->black(key), ink->white


def _blit(fb, src, x, y, color):
    if color == BLACK:
        fb.blit(src, x, y, 1, _PAL_BLACK)
    else:
        fb.blit(src, x, y, 0, _PAL_WHITE)


class Font:
    def __init__(self, path):
        d = bytearray(open(path, "rb").read())   # FrameBuffer needs a writable buffer
        assert d[:2] == b"TF"
        self.h, self.ascent, n = d[3], d[4], d[5]
        self.data = memoryview(d)
        self.glyphs = {}
        base = 6 + n * 5
        for i in range(n):
            code, adv, w, off = struct.unpack_from("<BBBH", d, 6 + i * 5)
            self.glyphs[code] = (adv, w, base + off)
        self._cache = {}

    def glyph(self, c):
        g = self._cache.get(c)
        if g is None:
            info = self.glyphs.get(c) or self.glyphs.get(63)    # '?' fallback
            if info is None:
                return None
            adv, w, off = info
            n = ((w + 7) // 8) * self.h
            g = (adv, framebuf.FrameBuffer(self.data[off:off + n], w, self.h, framebuf.MONO_HLSB))
            self._cache[c] = g
        return g

    def width(self, s):
        t = 0
        for ch in s:
            g = self.glyphs.get(ord(ch)) or self.glyphs.get(63)
            if g:
                t += g[0]
        return t


_fonts = {}


def font(name):
    f = _fonts.get(name)
    if f is None:
        f = _fonts[name] = Font("/fonts/%s.fnt" % name)
    return f


def text(fb, s, x, y, f="b16", color=BLACK):
    """Draw s with its top at y. Returns x after the last glyph."""
    if isinstance(f, str):
        f = font(f)
    for ch in s:
        g = f.glyph(ord(ch))
        if g:
            _blit(fb, g[1], x, y, color)
            x += g[0]
    return x


def width(s, f="b16"):
    return (font(f) if isinstance(f, str) else f).width(s)


def text_center(fb, s, cx, y, f="b16", color=BLACK):
    text(fb, s, cx - width(s, f) // 2, y, f, color)


def text_right(fb, s, rx, y, f="b16", color=BLACK):
    text(fb, s, rx - width(s, f), y, f, color)


def fit(s, maxw, fonts=("c40", "c30", "b22", "b16", "s14")):
    """Largest font in `fonts` in which s fits maxw."""
    for f in fonts:
        if width(s, f) <= maxw:
            return f
    return fonts[-1]


def wrap(s, maxw, f="b16"):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_) if cur else w_
        if width(t, f) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w_
    if cur:
        lines.append(cur)
    return lines


_img_cache = {}


def load_image(path):
    """Load a .bit file (u16 w, u16 h, MONO_HLSB rows, bit set = ink) -> (w, h, fb) or None."""
    if not path:
        return None
    im = _img_cache.get(path)
    if im is None:
        try:
            d = open(path, "rb").read()
        except OSError:
            return None
        w, h = d[0] | d[1] << 8, d[2] | d[3] << 8
        im = _img_cache[path] = (w, h, framebuf.FrameBuffer(bytearray(d[4:]), w, h, framebuf.MONO_HLSB))
    return im


def image(fb, path, x, y, color=BLACK):
    """Draw a .bit image with its top-left at x, y. Returns (w, h), (0, 0) if missing."""
    im = load_image(path)
    if im is None:
        return (0, 0)
    _blit(fb, im[2], x, y, color)
    return im[0], im[1]


def header(fb, title, right=""):
    """Black title bar, 24 px."""
    fb.fill_rect(0, 0, W, 24, BLACK)
    text(fb, title, 6, 3, "b16", WHITE)
    if right:
        text_right(fb, right, W - 6, 3, "b16", WHITE)


FOOT = H - 19     # y of the footer line


def hints(fb, left, right, extra="both: back", invert=False):
    """Footer naming what the two buttons do (L = left button GP26, R = right button GP29)."""
    y = FOOT + 2
    fg = WHITE if invert else BLACK
    fb.fill_rect(0, FOOT, W, H - FOOT, BLACK if invert else WHITE)
    fb.hline(0, FOOT, W, BLACK if not invert else WHITE)
    x = 4
    if left:
        x = text(fb, "L ", x, y, "b16", fg)
        x = text(fb, left, x, y, "s14", fg) + 10
    if right:
        x = text(fb, "R ", x, y, "b16", fg)
        x = text(fb, right, x, y, "s14", fg)
    if extra:
        text_right(fb, extra, W - 4, y, "s14", fg)


def bar(fb, x, y, w, h, frac):
    fb.rect(x, y, w, h, BLACK)
    fw = int((w - 4) * max(0.0, min(1.0, frac)))
    if fw > 0:
        fb.fill_rect(x + 2, y + 2, fw, h - 4, BLACK)


def fmt_time(ms, show_hours=None):
    s = max(0, ms) // 1000
    h, m, s = s // 3600, (s // 60) % 60, s % 60
    if h or show_hours:
        return "%d:%02d:%02d" % (h, m, s)
    return "%02d:%02d" % (m, s)
