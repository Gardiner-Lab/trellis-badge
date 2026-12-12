# hackstet badge - bring-up test (stock MicroPython, RPI_PICO build)
# Run:  python -m mpremote connect COM12 run firmware/bringup_test.py
# Pin map from pcb_gen/gen_board.py NETS (RP2040 QFN pin -> GPIO):
#   EPD (SSD1680, GDEY029T94) on SPI0: CS GP16, SCK GP18, MOSI GP19, DC GP12, RST GP13, BUSY GP14
#   Buttons (to 3V3, 4k7 pull-down, active high): SW3 = GP26, SW4 = GP29
#   LEDs (active high): D5 = GP28 (LED1), D1 = GP27 (LED2)
import machine, time, os, framebuf
from machine import Pin, SPI, ADC

results = []
def report(name, ok, info=""):
    results.append((name, ok, info))
    print("[%s] %s %s" % ("PASS" if ok else "FAIL", name, info))

# ---------------------------------------------------------------- system
uid = "".join("%02X" % b for b in machine.unique_id())
st = os.statvfs("/")
fs_kb = st[0] * st[2] // 1024
t_adc = ADC(4).read_u16() * 3.3 / 65535
temp_c = 27 - (t_adc - 0.706) / 0.001721
print("Board UID %s, CPU %d MHz, FS %d kB, die temp %.1f C" % (uid, machine.freq() // 1000000, fs_kb, temp_c))
report("RP2040 + 12 MHz crystal + USB", True, "(we are talking over USB)")
report("Flash W25Q16 filesystem", fs_kb > 1000, "%d kB" % fs_kb)
report("Die temperature sane", 5 < temp_c < 70, "%.1f C" % temp_c)

# ---------------------------------------------------------------- LEDs
led1 = Pin(28, Pin.OUT, value=0)
led2 = Pin(27, Pin.OUT, value=0)
print("LEDs: blinking D5 (GP28) and D1 (GP27) alternately...")
for i in range(6):
    led1.value(i % 2 == 0); led2.value(i % 2 == 1)
    time.sleep_ms(250)
led1.off(); led2.off()
report("LEDs driven", True, "(check visually: both should have blinked)")

# ---------------------------------------------------------------- display
spi = SPI(0, baudrate=4_000_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19))
cs = Pin(16, Pin.OUT, value=1)    # after SPI() so GP16 isn't left as SPI0 RX
dc = Pin(12, Pin.OUT, value=0)
rst = Pin(13, Pin.OUT, value=1)
busy = Pin(14, Pin.IN, Pin.PULL_DOWN)

def cmd(c, data=None):
    dc.off(); cs.off(); spi.write(bytes([c])); cs.on()
    if data is not None:
        dc.on(); cs.off(); spi.write(data); cs.on()

def wait_busy(timeout_ms=5000):
    t0 = time.ticks_ms()
    while busy.value():
        if time.ticks_diff(time.ticks_ms(), t0) > timeout_ms:
            return -1
        time.sleep_ms(5)
    return time.ticks_diff(time.ticks_ms(), t0)

W, H = 296, 128   # landscape drawing size

def to_panel(fb):
    # landscape 296x128 (1 = black) -> SSD1680 RAM 128 x 296, 1 = white
    p = bytearray(b"\xff" * (16 * 296))
    for x in range(W):
        row = x * 16
        for y in range(H):
            if fb.pixel(x, y):
                px = 127 - y
                p[row + (px >> 3)] &= ~(0x80 >> (px & 7))
    return p

def big_text(fb, s, x, y, scale):
    t = framebuf.FrameBuffer(bytearray(len(s) * 8), len(s) * 8, 8, framebuf.MONO_HLSB)
    t.text(s, 0, 0, 1)
    for j in range(8):
        for i in range(len(s) * 8):
            if t.pixel(i, j):
                fb.fill_rect(x + i * scale, y + j * scale, scale, scale, 1)

def epd_show(fb):
    rst.off(); time.sleep_ms(10); rst.on(); time.sleep_ms(10)
    wait_busy(1000)
    cmd(0x12); t_reset = wait_busy(2000)              # SW reset
    cmd(0x01, b"\x27\x01\x00")                        # 296 gate lines
    cmd(0x11, b"\x03")                                # X+, Y+
    cmd(0x44, b"\x00\x0f")                            # RAM X 0..15 (128 px)
    cmd(0x45, b"\x00\x00\x27\x01")                    # RAM Y 0..295
    cmd(0x3C, b"\x05")                                # border
    cmd(0x21, b"\x00\x80")
    cmd(0x18, b"\x80")                                # internal temp sensor
    cmd(0x4E, b"\x00"); cmd(0x4F, b"\x00\x00")
    wait_busy(1000)
    data = to_panel(fb)
    cmd(0x24, data)                                   # B/W RAM
    cmd(0x4E, b"\x00"); cmd(0x4F, b"\x00\x00")
    cmd(0x26, data)                                   # "old" RAM
    cmd(0x22, b"\xf7"); cmd(0x20)                     # full refresh
    # did BUSY go high at all?
    t0 = time.ticks_ms(); went_high = False
    while time.ticks_diff(time.ticks_ms(), t0) < 200:
        if busy.value():
            went_high = True; break
    t_ref = wait_busy(10000)
    cmd(0x10, b"\x01")                                # deep sleep
    return t_reset, went_high, t_ref

def screen(lines, title):
    fb = framebuf.FrameBuffer(bytearray(W * H // 8), W, H, framebuf.MONO_HLSB)
    fb.rect(0, 0, W, H, 1); fb.rect(2, 2, W - 4, H - 4, 1)
    big_text(fb, title, 8, 8, 3)
    for i, l in enumerate(lines):
        fb.text(l, 10, 42 + i * 11, 1)
    for i in range(8):                                 # checker strip, bottom right
        for j in range(2):
            if (i + j) % 2:
                fb.fill_rect(W - 8 - 64 + i * 8, H - 24 + j * 8, 8, 8, 1)
    fb.text("TL", 6, 30, 1)
    return fb

print("Display: drawing test pattern (full refresh takes ~3 s)...")
fb = screen(["Bring-up test running", "UID " + uid[:12], "MicroPython %s" % os.uname().release,
             "Press GP26 then GP29 button"], "HACKSTET")
t_reset, went_high, t_ref = epd_show(fb)
print("  SW-reset busy %d ms, refresh BUSY went high: %s, refresh time %d ms" % (t_reset, went_high, t_ref))
disp_ok = went_high and t_ref > 300
report("Display SSD1680 refresh cycle", disp_ok,
       "%d ms" % t_ref if disp_ok else "(BUSY never went busy - panel/FPC not connected or not responding?)")

# ---------------------------------------------------------------- buttons
btns = [("SW3 (GP26)", Pin(26, Pin.IN, Pin.PULL_DOWN), led1),
        ("SW4 (GP29)", Pin(29, Pin.IN, Pin.PULL_DOWN), led2)]
idle = all(b.value() == 0 for _, b, _ in btns)
report("Buttons idle low", idle, "" if idle else "(a button reads pressed while untouched)")
btn_res = []
for name, b, led in btns:
    print(">>> Press button %s now (20 s)..." % name)
    t0 = time.ticks_ms(); ok = False
    while time.ticks_diff(time.ticks_ms(), t0) < 20000:
        if b.value():
            ok = True; led.on(); time.sleep_ms(400); led.off()
            while b.value(): time.sleep_ms(10)
            break
        time.sleep_ms(5)
    report("Button " + name, ok, "" if ok else "(no press seen)")
    btn_res.append("%s %s" % (name, "OK" if ok else "--"))

# ---------------------------------------------------------------- summary on screen
passed = sum(1 for r in results if r[1])
lines = ["%d/%d checks passed" % (passed, len(results))] + btn_res + [
    "Display refresh %d ms" % t_ref, "LEDs: D5=GP28 D1=GP27"]
if disp_ok:
    epd_show(screen(lines, "ALL OK" if passed == len(results) else "RESULT"))
print("\n=== %d/%d checks passed ===" % (passed, len(results)))
for n, ok, info in results:
    print("  %-32s %s %s" % (n, "PASS" if ok else "FAIL", info))
