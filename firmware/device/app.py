# Base class for Trellis Badge apps.
#
# The manager (main.py) owns the buttons and the display. It calls:
#   enter()          when the app is opened (screen gets a full refresh)
#   event(ev)        for "L", "R", "LH", "RH" ("BOTH" always goes back to the menu).
#                    Return "home" or "menu" to leave, anything else to stay.
#   tick(now)        every ~20 ms while the app is on screen; set self.dirty to redraw
#   background(now)  every loop even when not on screen; return True to jump to the front
#   draw(fb)         paint the whole 296x128 screen
#   leds(now)        (led1, led2) or None
# and reads:
#   busy             True = don't auto-return to the nametag when idle
#   summary()        short live status shown in the menu ("" = none)


class App:
    name = "App"
    desc = ""
    ack_blink = True     # manager blinks LED1 briefly on every button press
    no_auto_full = False # True: never force a full (flashing) refresh while this app is on screen
    want_full = False    # set True to get one full refresh on the next draw

    def __init__(self, ctx):
        self.ctx = ctx
        self.dirty = True

    @property
    def busy(self):
        return False

    def enter(self):
        self.dirty = True

    def event(self, ev):
        return None

    def tick(self, now):
        pass

    def background(self, now):
        return False

    def draw(self, fb):
        pass

    def leds(self, now):
        return None

    def summary(self):
        return ""
