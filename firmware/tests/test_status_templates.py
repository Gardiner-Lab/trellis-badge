"""PC test of the Status app's fill-in templates (display code stubbed out) and template fit.
    python tests/test_status_templates.py"""
import sys, types
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FW))
import badge_setup as bs

# --- every default template fits the nametag band when filled with its widest values ---
for t in bs.TEMPLATE["status_templates"]:
    w = bs.App.tpl_widest(t)
    assert bs.br.status_fits(w), "too long: " + w
print("fit: all %d default templates fit" % len(bs.TEMPLATE["status_templates"]))

# --- run device/apps/status.py with stub ui/app modules -------------------------------
ui = types.ModuleType("ui")
ui.W, ui.H, ui.BLACK, ui.WHITE, ui.FOOT = 296, 128, 0, 1, 109
for f in ("header", "hints", "text_center", "text_right"):
    setattr(ui, f, lambda *a, **k: None)
ui.fit = lambda s, w, fonts: fonts[-1]
ui.width = lambda s, f: len(s) * 12
ui.wrap = lambda s, w, f: [s]
ui.font = lambda f: types.SimpleNamespace(h=22)
app = types.ModuleType("app")


class App:
    def __init__(self, ctx):
        self.ctx, self.dirty = ctx, False


app.App = App
sys.modules.update(ui=ui, app=app)
sys.path.insert(0, str(FW / "device"))
from apps.status import Status, DEFAULT_TEMPLATES

assert DEFAULT_TEMPLATES == bs.TEMPLATE["status_templates"], "device and setup app defaults differ"


class Ctx:
    def __init__(self, cfg):
        self.cfg, self.state = cfg, {}

    def save(self, delay=False):
        pass

    def status_text(self):                        # same logic as main.py
        i = self.state.get("status", 0)
        if i == -1:
            return self.state.get("status_custom", "")
        s = self.cfg.get("statuses") or []
        return s[i - 1] if 0 < i <= len(s) else ""


fb = types.SimpleNamespace(fill=lambda c: None)
ctx = Ctx({"statuses": ["Do not disturb"], "status_templates": ["Back in {min} min", "Gel running until {time}"]})
s = Status(ctx)
s.enter(); s.draw(fb)
assert len(s.options()) == 4                      # (no status), Do not disturb, 2 templates

# minutes template: starts at 15, L L -> 25, hold L -> 55, R -> nametag
s.event("L"); s.event("L")                         # (no status) -> Do not disturb -> template 1
assert s.i == 2
s.draw(fb)
s.event("R"); assert s.mode == "fill" and s.kind == "min"
s.draw(fb)
s.event("L"); s.event("L"); s.event("LH")
assert s.event("R") == "home"
assert ctx.status_text() == "Back in 55 min", ctx.status_text()
print("min:", ctx.status_text())

# wraps 240 -> 5
s.enter(); s.i = 2; s.event("R"); s.value = 240; s.event("L"); assert s.value == 5

# time template without a clock: starts 12:00, +15, +1 h, wraps at midnight
s.enter(); s.i = 3; s.event("R")
assert s.kind == "time"
s.clock_set or print("time: (no clock on PC stub -> starts at 12:00)")
start = s.value
s.event("L"); s.event("LH"); assert s.value == (start + 75) % 1440
s.value = 23 * 60 + 45; s.event("L"); assert s.value == 0
s.value = 17 * 60 + 30
assert s.event("R") == "home"
assert ctx.status_text() == "Gel running until 17:30", ctx.status_text()
print("time:", ctx.status_text())

# re-entering after a custom status starts on the list, and a fixed status still works
s.enter(); assert s.i == 0 and s.mode == "list"
s.event("L"); assert s.event("R") == "home" and ctx.status_text() == "Do not disturb"

# no templates in config -> defaults; empty list -> none
assert len(Status(Ctx({"statuses": []})).templates()) == len(DEFAULT_TEMPLATES)
assert Status(Ctx({"statuses": [], "status_templates": []})).templates() == []
print("all status template tests passed")
