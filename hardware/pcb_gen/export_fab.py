"""Export JLCPCB fab + assembly files and preview renders."""
import collections
import csv
import os
import shutil
import subprocess
import sys
import zipfile

import pcbnew

from gen_board import LCSC_BY_VALUE

brd = os.path.abspath(sys.argv[1])
out = os.path.dirname(brd)
cli = os.path.join(os.path.dirname(sys.executable), "kicad-cli.exe")
g = os.path.join(out, "gerbers")
shutil.rmtree(g, ignore_errors=True)
os.makedirs(g)


def run(*a):
    subprocess.run([cli, *a], check=True, stdout=subprocess.DEVNULL)


run("pcb", "export", "gerbers", "--layers",
    "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts",
    "--subtract-soldermask", "--no-x2", "-o", g + os.sep, brd)
run("pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm",
    "--excellon-zeros-format", "decimal", "--drill-origin", "absolute",
    "--excellon-separate-th", "-o", g + os.sep, brd)
zp = os.path.join(out, "hackstet_badge_gerbers_jlcpcb.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(g)):
        z.write(os.path.join(g, f), f)

# CPL + BOM straight from the board
board = pcbnew.LoadBoard(brd)
groups = collections.OrderedDict()
for fp in sorted(board.GetFootprints(), key=lambda m: m.GetReference()):
    ref = fp.GetReference()
    if not ref.startswith(("H", "TP")):
        groups.setdefault((fp.GetValue(), fp.GetFPID().GetLibItemName().wx_str()), []).append(ref)
raw = os.path.join(out, "pos_raw.csv")
run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", raw, brd)
with open(raw) as fi, open(os.path.join(out, "hackstet_badge_cpl_jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in csv.DictReader(fi):
        if r["Ref"].startswith(("H", "TP")):
            continue
        w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm",
                    "Top" if r["Side"] == "top" else "Bottom", r["Rot"]])
os.remove(raw)
missing = []
# one BOM line per LCSC part (JLC warns when several lines map to the same part)
merged = collections.OrderedDict()
for (val, fpn), refs in groups.items():
    lcsc = LCSC_BY_VALUE.get((val, fpn), "")
    if not lcsc:
        missing.append(f"{val} ({fpn}): {','.join(refs)}")
    key = lcsc or (val, fpn)
    m = merged.setdefault(key, {"vals": [], "fpn": fpn, "refs": [], "lcsc": lcsc})
    if val not in m["vals"]:
        m["vals"].append(val)
    m["refs"] += refs
with open(os.path.join(out, "hackstet_badge_bom_jlcpcb.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
    for m in merged.values():
        w.writerow(["/".join(m["vals"]), ",".join(m["refs"]), m["fpn"], m["lcsc"]])
print("BOM lines without LCSC#:", *missing, sep="\n  ")

# preview renders
for side in ("top", "bottom"):
    try:
        run("pcb", "render", "--side", side, "--width", "1600", "--height", "1100",
            "--quality", "high", "-o", os.path.join(out, f"render_{side}.png"), brd)
    except subprocess.CalledProcessError as e:
        print("render failed", side, e)
print("done:", zp)
