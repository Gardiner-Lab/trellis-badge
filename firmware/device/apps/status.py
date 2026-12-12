# Status message shown in the nametag's bottom band (stays visible when unplugged).
#   list:  L next, hold L previous, R set (fixed status) or fill in (template)
#   fill:  L + step, hold L + big step, R done -> nametag
# Templates come from config "status_templates"; {min} = minutes, {time} = a clock time HH:MM.
import time
import ui
from ui import W, H, BLACK, WHITE
from app import App

DEFAULT_TEMPLATES = [
    "Back in {min} min",
    "Back at {time}",
    "Gel running until {time}",
    "Incubating until {time}",
    "Centrifuge done at {time}",
    "In a meeting until {time}",
]


def blank(t):
    return t.replace("{min}", "__").replace("{time}", "__:__")


class Status(App):
    name = "Status"
    desc = "Message on your nametag"

    def fixed(self):
        return ["(no status)"] + list(self.ctx.cfg.get("statuses") or [])

    def templates(self):
        t = self.ctx.cfg.get("status_templates")
        return list(DEFAULT_TEMPLATES if t is None else t)

    def options(self):
        return self.fixed() + self.templates()

    def enter(self):
        st = self.ctx.state.get("status", 0)
        self.i = st % len(self.fixed()) if st >= 0 else 0
        self.mode = "list"
        self.dirty = True

    def summary(self):
        s = self.ctx.status_text()
        return ("now: " + s) if s else ""

    # -- fill-in -------------------------------------------------------------------
    def start_fill(self, tpl):
        self.tpl = tpl
        self.mode = "fill"
        if "{time}" in tpl:
            self.kind = "time"
            try:
                from machine import RTC
                dt = RTC().datetime()             # (y, m, d, wd, h, mi, s, sub)
                clock_set = dt[0] >= 2025         # set by the setup app's "Send to badge"
            except Exception:
                clock_set = False
            if clock_set:
                m = dt[4] * 60 + dt[5] + 30
                self.value = ((m + 14) // 15 * 15) % 1440   # now + 30 min, rounded up to :15
            else:
                self.value = 12 * 60
            self.clock_set = clock_set
        else:
            self.kind = "min"
            self.value = self.ctx.state.get("status_min", 15)
        self.dirty = True

    def text(self):
        if self.kind == "time":
            s = "%d:%02d" % (self.value // 60, self.value % 60)
            return self.tpl.replace("{time}", s)
        return self.tpl.replace("{min}", str(self.value))

    def step(self, big):
        if self.kind == "time":
            self.value = (self.value + (60 if big else 15)) % 1440
        else:
            v = self.value + (30 if big else 5)
            self.value = v if v <= 240 else 5

    # -- input -------------------------------------------------------------------------
    def event(self, ev):
        if self.mode == "fill":
            if ev == "L":
                self.step(False)
            elif ev == "LH":
                self.step(True)
            elif ev in ("R", "RH"):
                if self.kind == "min":
                    self.ctx.state["status_min"] = self.value
                self.ctx.state["status"] = -1
                self.ctx.state["status_custom"] = self.text()
                self.ctx.save()
                return "home"
            self.dirty = True
            return
        n = len(self.options())
        if ev == "L":
            self.i = (self.i + 1) % n; self.dirty = True
        elif ev == "LH":
            self.i = (self.i - 1) % n; self.dirty = True
        elif ev in ("R", "RH"):
            nf = len(self.fixed())
            if self.i < nf:
                self.ctx.state["status"] = self.i
                self.ctx.save()
                return "home"
            self.start_fill(self.templates()[self.i - nf])

    # -- screens -----------------------------------------------------------------------
    def big_text(self, fb, s):
        f = ui.fit(s, W - 16, ("c30", "b22"))
        if ui.width(s, f) <= W - 16:
            lines = [s]
        else:
            f = "b22"
            lines = ui.wrap(s, W - 16, f)[:3]
        fh = ui.font(f).h
        y = 24 + (ui.FOOT - 24 - fh * len(lines)) // 2
        for ln in lines:
            ui.text_center(fb, ln, W // 2, y, f); y += fh

    def draw(self, fb):
        fb.fill(WHITE)
        if self.mode == "fill":
            ui.header(fb, "Fill in your status", "" if self.kind == "min" or self.clock_set else "no clock")
            self.big_text(fb, self.text())
            if self.kind == "time":
                ui.hints(fb, "+15 min", "done", "hold L: +1 h")
            else:
                ui.hints(fb, "+5 min", "done", "hold L: +30")
            return
        opts = self.options()
        nf = len(self.fixed())
        is_tpl = self.i >= nf
        st = self.ctx.state.get("status", 0)
        ui.header(fb, "Status" + ("  - fill in" if is_tpl else ""), "%d/%d" % (self.i + 1, len(opts)))
        self.big_text(fb, blank(opts[self.i]) if is_tpl else opts[self.i])
        if not is_tpl and st == self.i:
            ui.text_right(fb, "(current)", W - 6, ui.FOOT - 18, "s14")
        ui.hints(fb, "next", "fill in" if is_tpl else "set", "hold L: back")
