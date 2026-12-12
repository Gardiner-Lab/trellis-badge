# Measures full vs partial refresh time on the real panel (needs /epd.py on the badge).
import time
from epd import EPD, W, H

e = EPD()
fb = e.fb
fb.fill(1)
fb.text("Partial refresh test", 10, 10, 0)
t = time.ticks_ms(); e.update(full=True); print("full refresh: %d ms" % time.ticks_diff(time.ticks_ms(), t))
times = []
for i in range(10, -1, -1):
    fb.fill_rect(10, 40, 280, 80, 1)
    s = "%02d" % i
    for j, ch in enumerate(s):      # chunky 8x scaled digits
        for yy in range(8):
            for xx in range(8):
                pass
    fb.text("countdown %02d" % i, 10, 40, 0)
    fb.fill_rect(10, 60, 27 * i, 20, 0)
    t0 = time.ticks_ms(); e.update(); dt = time.ticks_diff(time.ticks_ms(), t0)
    times.append(dt)
    time.sleep_ms(max(0, 1000 - dt))
print("partial refresh ms:", times)
e.power_off()
