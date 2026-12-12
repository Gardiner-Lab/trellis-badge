"""Copy the Trellis Badge firmware (device/) onto a badge running stock MicroPython.

    python tools/deploy.py            # auto-detect the badge
    python tools/deploy.py COM12      # or name the port
    python tools/deploy.py --config   # ALSO install device/config.json and all device/img pictures
                                      # (only if you keep your own set there; overwrites the badge's)

Without --config only the firmware, fonts and the generic icon-*.bit images are copied; a badge
without a config gets the generic template (tools/config_template.json). Personal nametags and
photos go on with badge_setup.py. state.json (chosen badge, status, counts) is never touched.
"""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEV = os.path.normpath(os.path.join(HERE, "..", "device"))

args = [a for a in sys.argv[1:] if not a.startswith("--")]
port = args[0] if args else "auto"
with_cfg = "--config" in sys.argv
if with_cfg and not os.path.exists(os.path.join(DEV, "config.json")):
    sys.exit("--config: there is no device/config.json. Use badge_setup.py to make and send nametags.")
mp = [sys.executable, "-m", "mpremote", "connect", port]


def run(*a, check=True):
    print("$ mpremote", " ".join(a)[:120])
    return subprocess.run(mp + list(a), cwd=DEV, check=check, capture_output=not check)


# interrupt main.py, make folders (ignore "exists")
run("exec", "import os\nfor d in ('apps','fonts','img','icons','pc'):\n try: os.mkdir(d)\n except OSError: pass")
files = sorted(f for f in os.listdir(DEV) if f.endswith(".py"))
has_cfg = run("exec", "open('/config.json').close()", check=False).returncode == 0
cmd = ["cp"] + files + [":"]
if with_cfg:
    cmd += ["+", "cp", "config.json", ":config.json"]
elif not has_cfg:
    print("no config.json on the badge: installing the generic template")
    cmd += ["+", "cp", os.path.join(HERE, "config_template.json"), ":config.json"]
else:
    print("keeping the config.json already on the badge")
for d in ("apps", "fonts", "img"):
    for f in sorted(os.listdir(os.path.join(DEV, d))):
        if f.startswith("__"):
            continue
        if d == "img" and not with_cfg and not f.startswith("icon-"):
            continue                       # personal pictures only with --config
        cmd += ["+", "cp", "%s/%s" % (d, f), ":%s/%s" % (d, f)]
# icon library (/icons, never cleaned up by Send) and the setup app (/pc), so a computer without
# this folder can get everything from the badge: see PC_SETUP.txt
for f in sorted(os.listdir(os.path.join(DEV, "img"))):
    if f.startswith("icon-"):
        cmd += ["+", "cp", "img/" + f, ":icons/" + f]
for src, dst in (("../badge_setup.py", "pc/badge_setup.py"), ("../tools/badge_render.py", "pc/badge_render.py"),
                 ("../PC_SETUP.txt", "pc/PC_SETUP.txt")):
    cmd += ["+", "cp", src, ":" + dst]
run(*cmd)
run("reset")
print("done - the badge restarts into the nametag")
