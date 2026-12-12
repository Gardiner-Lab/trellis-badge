"""Convert /shots/*.bin framebuffers (296x128 MONO_VLSB, 1=white) to PNGs + one contact sheet.
    python tests/shots_to_png.py <dir with .bin files>"""
import glob, os, sys
from PIL import Image

W, H = 296, 128
d = sys.argv[1]
ims = []
for p in sorted(glob.glob(os.path.join(d, "*.bin"))):
    b = open(p, "rb").read()
    im = Image.new("L", (W, H))
    px = im.load()
    for y in range(H):
        for x in range(W):
            px[x, y] = 235 if b[(y >> 3) * W + x] >> (y & 7) & 1 else 25
    im.save(p[:-4] + ".png")
    ims.append((os.path.basename(p)[:-4], im))
cols = 2
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("L", (cols * (W * 2 + 20), rows * (H * 2 + 20)), 128)
for i, (n, im) in enumerate(ims):
    sheet.paste(im.resize((W * 2, H * 2), Image.NEAREST), ((i % cols) * (W * 2 + 20) + 10, (i // cols) * (H * 2 + 20) + 10))
sheet.save(os.path.join(d, "sheet.png"))
print(len(ims), "screens ->", os.path.join(d, "sheet.png"))
