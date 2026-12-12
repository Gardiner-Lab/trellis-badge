"""Send a badge set folder to a badge through badge_setup.py's own upload code.
    python tests/send_set.py <set folder> <port>"""
import sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import badge_setup as bs

bs.DEFAULT_WS = Path(tempfile.mkdtemp()) / "TrellisBadge"   # keep the app's own bookkeeping out of the set
app = bs.App()
app.auto_load = False                                       # don't load the badge over the set
app.open_workspace(Path(sys.argv[1]))
app.port.set(sys.argv[2])
app.do_upload()
t0 = time.time()
while (app.busy or time.time() - t0 < 1) and time.time() - t0 < 180:
    app.update(); time.sleep(0.1)
for _ in range(5):
    app.update(); time.sleep(0.05)
print(app.logbox.get("1.0", "end").strip())
app.destroy()
