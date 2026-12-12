"""Smoke test for badge_setup.py: builds the window on a temp workspace, edits a badge,
imports a photo through the dither pipeline, saves, screenshots the window.
    python tests/test_setup_gui.py <out.png> [--upload COMx]   (upload sends a copy of device/ config)"""
import json, os, shutil, sys, tempfile, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import badge_setup as bs
from PIL import Image, ImageGrab

out = sys.argv[1]
ws = Path(tempfile.mkdtemp()) / "TrellisBadge"
bs.DEFAULT_WS = ws
app = bs.App()
app.auto_load = False                       # don't pull in a real badge that happens to be plugged in
app.update()
assert (ws / "config.json").exists(), "workspace not created"
icons = app.images(max_h=64, min_h=33)
print("bundled icons:", icons)

# edit the first badge through the form fields
app.f["company"].set("Plant Epigenetics")
app.f["name"].set("Dr. Ada Example")
app.f["line1"].set("Ask me about methylation")
app.f["line2"].set("ada@example.org")
app.f["icon"].set("icon-dandelion.bit")
b = app.cfg["badges"][0]
assert b["company"] == "Plant Epigenetics" and b["details"][1] == "ada@example.org", b
assert b["icon"] == "/img/icon-dandelion.bit"

# photo import pipeline (what ImageDialog does), using the placeholder illustration as a source picture
src = HERE.parent / "badge_sets" / "placeholder" / "source" / "chimera-plant-plate.jpg"
g = Image.open(src).convert("L")
g = g.resize(bs.PHOTO_SIZE, Image.LANCZOS, box=(0, 0, g.size[0], g.size[0] * 128 / 104))
for m in ("Floyd-Steinberg (photos)", "Ordered (smooth shading)", "Threshold (logos, icons)"):
    mk = bs.to_mask(g, m)
    assert mk.size == bs.PHOTO_SIZE and mk.mode == "1"
bs.br.save_bit(bs.to_mask(g, "Floyd-Steinberg (photos)"), ws / "img" / "test-photo.bit")
b["image"] = "/img/test-photo.bit"
app.load_badge_fields()

# statuses + settings
app.status_entry.set("Incubating until 15:00")
app.status_add()
app.status_choice.set("Incubating until 15:00"); app.update_preview()
app.s["presets"].set("30s, 1, 5, 10, 1h")
assert app.save(quiet=True)
cfg = json.loads((ws / "config.json").read_text())
assert cfg["timer_presets"] == [30, 60, 300, 600, 3600], cfg["timer_presets"]
assert cfg["_setup"]["status"] == "Incubating until 15:00"

# fill-in templates: needs {min}/{time}, fit check, add/replace/delete, saved to config
n0 = len(app.cfg["status_templates"])
app.tpl_entry.set("PCR running"); app.tpl_add()
assert len(app.cfg["status_templates"]) == n0, "template without a placeholder was accepted"
app.tpl_entry.set("PCR done at {time}"); app.tpl_add()
assert "Fits" in app.tpl_fit.cget("text") or app.tpl_fit.cget("text") == ""
app.tpl_list.selection_set(n0); app.on_tpl_select()
app.tpl_entry.set("Thermocycler done at {time}"); app.tpl_replace()
app.tpl_entry.set("This template is far too long to ever fit in the band at the bottom of the "
                  "nametag, even on two lines, so come back at {time}")
assert "Too long" in app.tpl_fit.cget("text")
app.tpl_entry.set("")
assert app.save(quiet=True)
cfg = json.loads((ws / "config.json").read_text())
assert cfg["status_templates"][-1] == "Thermocycler done at {time}", cfg["status_templates"]
assert len(bs.TEMPLATE["status_templates"]) == n0, "TEMPLATE defaults were modified"
app.tpl_list.selection_clear(0, "end"); app.tpl_list.selection_set(n0); app.tpl_delete()
assert len(app.cfg["status_templates"]) == n0
app.tpl_entry.set("Back in {min} min")       # leave a fit message visible for the screenshot
assert bs.parse_presets("90, 2h, 45s") == [5400, 7200, 45]
print("warnings:", app.warn.cget("text") or "none")

app.badge_add(); app.badge_copy(); app.badge_move(-1); app.badge_delete()
assert len(app.cfg["badges"]) == 2

app.geometry("+20+20"); app.lift(); app.attributes("-topmost", True)
app.select_badge(0)
if "--status-tab" in sys.argv:              # screenshot the Status messages tab instead
    import tkinter.ttk as ttk

    def find_nb(w):
        if isinstance(w, ttk.Notebook):
            return w
        for c in w.winfo_children():
            r = find_nb(c)
            if r:
                return r
    nb = find_nb(app)
    nb.select(1)
for _ in range(20):
    app.update(); time.sleep(0.05)
x, y = app.winfo_rootx(), app.winfo_rooty()
ImageGrab.grab((x, y, x + app.winfo_width(), y + app.winfo_height())).save(out)
print("screenshot ->", out)

if "--upload" in sys.argv:
    # send a copy of the firmware's own config (so the badge ends up unchanged)
    ws2 = Path(tempfile.mkdtemp()) / "dev"
    shutil.copytree(HERE.parent / "device", ws2, ignore=shutil.ignore_patterns("*.py", "fonts", "apps"))
    app.open_workspace(ws2)
    app.port.set(sys.argv[sys.argv.index("--upload") + 1])
    app.do_upload()
    t0 = time.time()
    while (app.busy or time.time() - t0 < 1) and time.time() - t0 < 120:
        app.update(); time.sleep(0.1)
    print(app.logbox.get("1.0", "end").strip())
app.destroy()
print("OK")
