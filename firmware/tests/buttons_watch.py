# Logs button events (L, R, LH, RH, BOTH) and raw pin levels for 45 s; LEDs mirror the pins.
import time
from machine import Pin
from buttons import Buttons
b = Buttons()
l1, l2 = Pin(28, Pin.OUT), Pin(27, Pin.OUT)
raw = (Pin(26), Pin(29))
print("watching buttons for 45 s...")
t0 = time.ticks_ms(); seen = set(); last = None
while time.ticks_diff(time.ticks_ms(), t0) < 45000:
    lv = (raw[0].value(), raw[1].value())
    l1.value(lv[0]); l2.value(lv[1])
    if lv != last:
        print("raw GP26=%d GP29=%d" % lv); last = lv
    e = b.get()
    if e:
        seen.add(e); print("EVENT", e)
    time.sleep_ms(10)
l1.off(); l2.off()
print("events seen:", sorted(seen))
