"""Tests 'Load from badge': pulls config/state/pictures from a badge into a temp workspace.
    python tests/test_load_from_badge.py COM13"""
import json, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import badge_setup as bs

bs.messagebox.askyesno = lambda *a, **k: True          # auto-confirm the dialog
ws = Path(tempfile.mkdtemp()) / "TB"
bs.DEFAULT_WS = ws
app = bs.App()
app.port.set(sys.argv[1])
app.do_download()
t0 = time.time()
while (app.busy or time.time() - t0 < 1) and time.time() - t0 < 120:
    app.update(); time.sleep(0.1)
for _ in range(10):
    app.update(); time.sleep(0.05)
print(app.logbox.get("1.0", "end").strip())
b = app.cfg["badges"]
print("badges:", [x["name"] for x in b], "| worn:", app.wear, b[app.wear]["name"],
      "| status:", app.status_choice.get())
print("pictures:", sorted(p.name for p in (ws / "img").glob("*.bit")))
missing = [r for r in app.referenced_images() if not (ws / "img" / r).exists()]
assert not missing, missing
app.destroy()
print("OK")
