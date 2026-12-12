"""The setup app on a computer that only has badge_setup.py + badge_render.py (copied off a badge):
it must get fonts, icons and nametags from the (simulated) badge.
    python tests/test_standalone.py <screenshot.png>"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
root = Path(tempfile.mkdtemp())
app_dir = root / "Downloads"                       # nothing but the two app files
app_dir.mkdir()
shutil.copy(FW / "badge_setup.py", app_dir)
shutil.copy(FW / "tools" / "badge_render.py", app_dir)

badge = root / "badge"                             # the badge's filesystem, as deploy + Send leave it
for d in ("fonts", "icons", "img"):
    (badge / d).mkdir(parents=True)
for f in (FW / "device" / "fonts").glob("*.fnt"):
    shutil.copy(f, badge / "fonts")
for f in (FW / "device" / "img").glob("icon-*.bit"):
    shutil.copy(f, badge / "icons")
src = FW / "badge_sets" / "placeholder"
cfg = json.loads((src / "config.json").read_text()); cfg.pop("_setup")
(root / "first_name.txt").write_text(cfg["badges"][0]["name"])
(badge / "config.json").write_text(json.dumps(cfg))
for b in cfg["badges"]:
    for p in [b.get("image"), b.get("icon")] + list(b.get("footer_icons") or []):
        if p:
            shutil.copy(src / "img" / Path(p).name, badge / "img")

driver = r'''
import json, os, shutil, sys, time
from pathlib import Path
sys.path.insert(0, os.getcwd())
import badge_setup as bs
assert not (bs.HERE / "device").exists() and not (bs.HERE / "tools").exists()
badge, home, shot = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
NAME = (home.parent / "first_name.txt").read_text()
bs.DEFAULT_WS = home / "Documents" / "TrellisBadge"
connected = []
bs.find_badges = lambda: list(connected)

def fake_mp(self, *args, check=True):
    if args[0] == "exec":
        if "listdir(d)" in args[1]:
            return "\n".join("%s:%s" % (d, " ".join(sorted(os.listdir(badge / d))))
                             for d in ("fonts", "icons", "img") if (badge / d).exists())
        return ""
    i = 0
    while i < len(args):
        if args[i] == "cp":
            f = badge / args[i + 1].lstrip(":")
            if f.exists():
                shutil.copy(f, args[i + 2])
            elif check:
                raise RuntimeError("missing " + args[i + 1])
            i += 3
        else:
            i += 1
    return ""
bs.App.mp = fake_mp

app = bs.App()
for _ in range(10): app.update(); time.sleep(0.02)
assert not bs.have_fonts()
assert "Plug in your badge" in app.preview.cget("text"), app.preview.cget("text")
print("before plug-in: preview asks for the badge")

connected.append(("COM7", "E665CC389F000001"))
t0 = time.time()
while (app.ws.name != NAME or app.busy) and time.time() - t0 < 15:
    app.update(); time.sleep(0.05)
for _ in range(20): app.update(); time.sleep(0.02)
assert app.ws.name == NAME, app.ws
assert bs.have_fonts() and len(list((bs.from_badge_dir() / "fonts").glob("*.fnt"))) >= 7
assert len(bs.library_icons()) >= 5, bs.library_icons()
assert (app.ws / "img" / "icon-trellis.bit").exists(), "icon library not in the set"
assert app.preview.cget("text") == "" and app._prev_tk is not None
assert app.cfg["badges"][0]["name"] == NAME
print("after plug-in: fonts %d, icons %d, nametags %d, preview drawn" % (
    len(list((bs.from_badge_dir() / "fonts").glob("*.fnt"))), len(bs.library_icons()), len(app.cfg["badges"])))

# a fresh nametag set made here gets the library icons too
app.badge_add(); assert app.save(quiet=True)
app.geometry("+20+20"); app.lift(); app.attributes("-topmost", True)
app.select_badge(0)
for _ in range(20): app.update(); time.sleep(0.05)
from PIL import ImageGrab
x, y = app.winfo_rootx(), app.winfo_rooty()
ImageGrab.grab((x, y, x + app.winfo_width(), y + app.winfo_height())).save(shot)
app.destroy()
print("stand-alone OK")
'''
(app_dir / "drive_test.py").write_text(driver)
r = subprocess.run([sys.executable, "drive_test.py", str(badge), str(root / "home"), sys.argv[1]],
                   cwd=app_dir, capture_output=True, text=True)
print(r.stdout + r.stderr[-3000:])
sys.exit(r.returncode)
