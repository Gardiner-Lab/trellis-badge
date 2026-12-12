# Two front buttons -> events. Left = SW3 (GP26), right = SW4 (GP29); active high, 4k7 pull-down.
# Events:
#   "L" / "R"           short press (fired on release)
#   "LH" / "RH"         held > HOLD_MS (fired once while held; no short event follows)
#   "BOTH"              both down together (fired once; no single events until both released)
import time
from machine import Pin, Timer

HOLD_MS = 900


class Buttons:
    def __init__(self):
        self.pins = (Pin(26, Pin.IN, Pin.PULL_DOWN), Pin(29, Pin.IN, Pin.PULL_DOWN))
        self.names = ("L", "R")
        self.stable = [0, 0]
        self.count = [0, 0]
        self.down_at = [0, 0]
        self.held = [False, False]
        self.chord = False
        self.events = []
        self.last_activity = time.ticks_ms()
        self.timer = Timer(period=10, mode=Timer.PERIODIC, callback=self._tick)

    def _tick(self, _t):
        now = time.ticks_ms()
        changed = [False, False]
        for i in (0, 1):                       # debounce: 2 equal samples (20 ms)
            v = self.pins[i].value()
            if v != self.stable[i]:
                self.count[i] += 1
                if self.count[i] >= 2:
                    self.stable[i] = v; self.count[i] = 0; changed[i] = True
            else:
                self.count[i] = 0
        a, b = self.stable
        if a or b:
            self.last_activity = now
        for i in (0, 1):
            if changed[i] and self.stable[i]:
                self.down_at[i] = now; self.held[i] = False
        if a and b and not self.chord:
            self.chord = True
            self.events.append("BOTH")
        if not self.chord:
            for i in (0, 1):
                if self.stable[i] and not self.held[i] and time.ticks_diff(now, self.down_at[i]) > HOLD_MS:
                    self.held[i] = True
                    self.events.append(self.names[i] + "H")
                if changed[i] and not self.stable[i] and not self.held[i]:
                    self.events.append(self.names[i])
        if not a and not b:
            self.chord = False

    def get(self):
        if self.events:
            return self.events.pop(0)
        return None

    def clear(self):
        self.events.clear()

    def idle_ms(self):
        return time.ticks_diff(time.ticks_ms(), self.last_activity)
