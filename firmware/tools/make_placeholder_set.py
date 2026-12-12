"""Builds the placeholder badge set (badge_sets/placeholder/) for badges that don't have an owner yet.
    python tools/make_placeholder_set.py badge_sets/placeholder/source/chimera-plant-plate.jpg <preview.png>

Picture: the botanical plate "Taraxacum x Petunia x Arabidopsis" (dandelion, petunia and
Arabidopsis - the lab's three study plants), cropped to the plant."""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps

FW = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FW))
import badge_setup as bs
br = bs.br

OUT = FW / "badge_sets" / "placeholder"
IMG = OUT / "img"
if IMG.exists():
    shutil.rmtree(IMG)                  # generated pictures only; source/ is kept
IMG.mkdir(parents=True)

src = Image.open(sys.argv[1]).convert("L")
sx = src.size[0] / 1728                                   # coordinates below are for the 1728 x 2304 original
cx, cy, ch = 870 * sx, 965 * sx, 1480 * sx
cw = ch * 104 / 128
g = src.resize((104, 128), Image.LANCZOS, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
g = ImageEnhance.Contrast(ImageOps.autocontrast(g, cutoff=1)).enhance(1.8)
br.save_bit(bs.to_mask(g, "Floyd-Steinberg (photos)"), IMG / "chimera-plant.bit")

for f in ("icon-trellis.bit", "icon-dandelion-32.bit", "icon-ppp-32.bit", "icon-trellis-32.bit"):
    shutil.copy(FW / "device" / "img" / f, IMG / f)
for f in ("icon-tpb.bit", "icon-tpb-32.bit"):                 # Translational Plant Biology group icon
    shutil.copy(FW / "device" / "img" / f, IMG / f)

badges = [
    {"company": "Translational Plant Biology", "name": "New Group Member", "image": "/img/chimera-plant.bit",
     "icon": "/img/icon-tpb.bit", "details": ["This badge needs an owner", "Plug in: see pc/PC_SETUP.txt"]},
    {"company": "Translational Plant Biology", "name": "Your Name Here", "image": "/img/chimera-plant.bit",
     "icon": "/img/icon-tpb.bit",
     "footer_icons": ["/img/icon-dandelion-32.bit", "/img/icon-tpb-32.bit", "/img/icon-ppp-32.bit"]},
]
cfg = json.loads(json.dumps(bs.TEMPLATE))
cfg["badges"] = badges
cfg["_setup"] = {"wear": 0, "status": "(no status)"}
(OUT / "config.json").write_text(json.dumps(cfg, indent=2))

tiles = []
for b in badges:
    im, warns = br.draw_badge(b, "", str(OUT))
    print("%-14s %s" % (b["company"], "; ".join(warns) or "ok"))
    tiles.append(bs.screen_to_display(im, 2))
sheet = Image.new("RGB", (600, 2 * 266), (90, 90, 90))
for i, t in enumerate(tiles):
    sheet.paste(t, (4, i * 266 + 5))
sheet.save(sys.argv[2])
print("set ->", OUT)
