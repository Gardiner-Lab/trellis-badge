# SSD1680 driver for the GDEY029T94 2.9" panel on the hackstet / Trellis badge.
# Drawing surface: 296x128 landscape framebuf.MONO_VLSB, colour 1 = white, 0 = black.
# With that layout every framebuffer byte maps 1:1 onto a panel RAM byte, so the
# rotation into the controller's 128x296 portrait RAM is a pure byte shuffle.
import time, framebuf, micropython
from machine import Pin, SPI

W, H = 296, 128
WHITE, BLACK = 1, 0


@micropython.viper
def _rotate(src: ptr8, dst: ptr8):
    for x in range(296):
        row = x * 16
        for k in range(16):
            dst[row + k] = src[(15 - k) * 296 + x]


class EPD:
    def __init__(self):
        self.spi = SPI(0, baudrate=10_000_000, sck=Pin(18), mosi=Pin(19))
        self.cs = Pin(16, Pin.OUT, value=1)  # after SPI() so GP16 isn't SPI0 RX
        self.dc = Pin(12, Pin.OUT, value=0)
        self.rst = Pin(13, Pin.OUT, value=1)
        self.busy = Pin(14, Pin.IN, Pin.PULL_DOWN)
        self.buf = bytearray(W * H // 8)
        self.fb = framebuf.FrameBuffer(self.buf, W, H, framebuf.MONO_VLSB)
        self._ram = bytearray(W * H // 8)
        self.partials = 0
        self.powered = False
        self._init()

    # -- low level ---------------------------------------------------------
    def _cmd(self, c, data=None):
        self.dc.off(); self.cs.off(); self.spi.write(bytes((c,))); self.cs.on()
        if data is not None:
            self.dc.on(); self.cs.off(); self.spi.write(data); self.cs.on()

    def wait(self, timeout_ms=6000):
        t0 = time.ticks_ms()
        while self.busy.value():
            if time.ticks_diff(time.ticks_ms(), t0) > timeout_ms:
                return False
            time.sleep_ms(2)
        return True

    def _init(self):
        self.rst.off(); time.sleep_ms(10); self.rst.on(); time.sleep_ms(10)
        self.wait(1000)
        self._cmd(0x12); self.wait(1000)          # software reset
        self._cmd(0x01, b"\x27\x01\x00")           # 296 gate lines
        self._cmd(0x11, b"\x03")                   # X+, Y+
        self._cmd(0x44, b"\x00\x0f")               # RAM X 0..15
        self._cmd(0x45, b"\x00\x00\x27\x01")       # RAM Y 0..295
        self._cmd(0x3C, b"\x05")                   # border follows LUT
        self._cmd(0x21, b"\x00\x80")
        self._cmd(0x18, b"\x80")                   # internal temperature sensor
        self.wait(1000)

    def _write_ram(self, reg):
        self._cmd(0x4E, b"\x00"); self._cmd(0x4F, b"\x00\x00")
        self._cmd(reg, self._ram)

    # -- public ------------------------------------------------------------
    def update(self, full=False):
        """Send the framebuffer. full=True: flashing full refresh (~1.8 s, clean).
        full=False: partial refresh (fast, no flash, slight ghosting)."""
        _rotate(self.buf, self._ram)
        self._write_ram(0x24)
        if full:
            self._cmd(0x3C, b"\x05")
            self._write_ram(0x26)
            self._cmd(0x22, b"\xf7")               # full update, power off after
            self.partials = 0
            self.powered = False
        else:
            self._cmd(0x3C, b"\x80")
            self._cmd(0x22, b"\xfc")               # display mode 2 (partial), stay powered
            self.partials += 1
            self.powered = True
        self._cmd(0x20)
        self.wait()
        self._write_ram(0x26)                      # new image becomes "old" for next partial

    def power_off(self):
        if self.powered:
            self._cmd(0x22, b"\x83"); self._cmd(0x20); self.wait(1000)
            self.powered = False
