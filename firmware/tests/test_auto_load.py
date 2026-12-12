"""Setup app: a badge that gets plugged in is loaded into its own folder automatically.
Simulates the badge (USB port + its files) with badge_sets/placeholder, so no hardware is needed.
    python tests/test_auto_load.py"""
import json, shutil, sys, tempfile, time
from pathlib import Path

FW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FW))
import badge_setup as bs

ws = Path(tempfile.mkdtemp()) / "TrellisBadge"
bs.DEFAULT_WS = ws

# --- the fake badge: its filesystem is a folder; mp("cp", ":x", dst) copies from it -----------
badge_fs = Path(tempfile.mkdtemp())
src = FW / "badge_sets" / "placeholder"
cfg = json.loads((src / "config.json").read_text())
cfg.pop("_setup")
cfg.pop("status_templates", None)                     # like a badge set up before templates existed
(badge_fs / "img").mkdir()
(badge_fs / "config.json").write_text(json.dumps(cfg))
(badge_fs / "state.json").write_text(json.dumps({"badge": 1, "status": 5, "drift_best": 12}))
NAME = cfg["badges"][0]["name"]
PHOTO = Path(cfg["badges"][0]["image"]).name
for b in cfg["badges"]:
    for p in [b.get("image"), b.get("icon")] + list(b.get("footer_icons") or []):
        if p:
            shutil.copy(src / "img" / Path(p).name, badge_fs / "img")

connected = []
bs.find_badges = lambda: list(connected)
calls = []


def fake_mp(self, *args, check=True):
    calls.append(args)
    i = 0
    while i < len(args):
        if args[i] == "cp":
            s, d = args[i + 1], args[i + 2]
            f = badge_fs / s.lstrip(":")
            if not f.exists():
                if check:
                    raise RuntimeError("no such file " + s)
            else:
                shutil.copy(f, d)
            i += 3
        else:
            i += 1
    return ""


bs.App.mp = fake_mp
answers = []


def askyesno(title, msg):
    assert answers, "unexpected question: " + msg
    return answers.pop(0)


bs.messagebox.askyesno = askyesno


def pump(until, secs=8):
    t0 = time.time()
    while not until() and time.time() - t0 < secs:
        app.update(); time.sleep(0.05)
    for _ in range(10):
        app.update(); time.sleep(0.02)
    assert until(), "timed out"


def unplug():
    connected.clear()
    pump(lambda: True, 0.1)
    for k in app.last_seen:
        app.last_seen[k] = 0                        # pretend it's been gone for a while


def plug():
    calls.clear()
    connected.append(("COM99", "E665CC389FABCDEF"))


app = bs.App()
home = app.ws
assert home == ws

# 1. plug in -> loads into Documents/TrellisBadge/badges/<first name>, wears badge 2, status 5
plug()
pump(lambda: app.ws != home)
folder = ws / "badges" / NAME
assert app.ws == folder, app.ws
assert [b["name"] for b in app.cfg["badges"]] == [b["name"] for b in cfg["badges"]]
assert app.wear == 1 and app.status_choice.get() == cfg["statuses"][4], (app.wear, app.status_choice.get())
assert (folder / "img" / PHOTO).exists() and (folder / "img" / "icon-trellis.bit").exists()
assert bs.badge_map()["E665CC389FABCDEF"] == str(folder)
assert app.cfg["status_templates"], "defaults not filled in"
print("1 plug in: loaded into", folder.relative_to(ws))

# 2. replug with nothing changed -> loads again without asking
app.save(quiet=True)
unplug(); plug()
pump(lambda: calls and not app.busy)
assert not answers
print("2 replug, unchanged: no question")

# 3. unsent edit on the PC, replug -> asks; "No" keeps the edit
app.cfg["badges"][0]["company"] = "Edited on the PC"
app.save(quiet=True)
unplug(); answers[:] = [False]; plug()
pump(lambda: calls and not app.busy and not answers)
assert app.cfg["badges"][0]["company"] == "Edited on the PC"
print("3 unsent edit, keep: edit kept")

# 4. same, "Yes" -> badge's version
unplug(); answers[:] = [True]; plug()
pump(lambda: calls and not app.busy and not answers and app.cfg["badges"][0]["company"] != "Edited on the PC")
assert app.cfg["badges"][0]["company"] == cfg["badges"][0]["company"]
print("4 unsent edit, load badge: badge version loaded")

# 5. an empty badge (no config) -> stays on the open set
app.open_workspace(home)
(badge_fs / "config.json").unlink()
unplug(); plug()
pump(lambda: calls and not app.busy)
assert app.ws == home
assert "no nametags yet" in app.logbox.get("1.0", "end")
print("5 empty badge: stays on the open set")

# 6. while it stays plugged in, it isn't loaded again
n = len(calls)
pump(lambda: True, 3)
assert len(calls) == n
print("6 stays plugged in: loaded once")
app.destroy()
print("all auto-load tests passed")
