"""Silkscreen art pass (idempotent): optional .bit icons on the front, board title on the back.

The front icons were removed in v1.2 (the name "Trellis Badge" / "v1.2" sits in the top strip
instead, see gen_board.py). To put icons back, list them in ICONS with their x centres.

.bit format: uint16 LE width, uint16 LE height, then 1-bpp rows (MSB first,
rows padded to whole bytes), bit set = dark pixel.

  python add_art.py <board.kicad_pcb>
"""
import os
import sys

import pcbnew

MM = pcbnew.FromMM
OX, OY = 100.0, 100.0
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "art")
ICONS = []                        # e.g. [("icon-name", 13.5)]: .bit files in ../art, x centre in mm
PX = 0.16                         # mm per pixel (JLC silkscreen min feature ~0.15 mm)
CENTER_Y = 3.75                   # strip between top edge and display window (y 0..7.5)
TITLE = "Trellis Badge v1.2"
OLD_TITLES = {TITLE, "hackstet badge v1.1", "hackstet badge v1.2"}


def read_bit(path):
    b = open(path, "rb").read()
    w, h = b[0] | b[1] << 8, b[2] | b[3] << 8
    st = (w + 7) // 8
    return w, h, [[bool(b[4 + y * st + (x >> 3)] & (0x80 >> (x & 7))) for x in range(w)] for y in range(h)]


def icon_poly(w, h, px, cx, cy):
    ps = pcbnew.SHAPE_POLY_SET()
    x0 = cx - w * PX / 2
    y0 = cy - h * PX / 2
    for y in range(h):
        x = 0
        while x < w:
            if px[y][x]:
                s = x
                while x < w and px[y][x]:
                    x += 1
                ps.NewOutline()
                for (ux, uy) in [(s, y), (x, y), (x, y + 1), (s, y + 1)]:
                    ps.Append(MM(OX + x0 + ux * PX), MM(OY + y0 + uy * PX))
            else:
                x += 1
    ps.Simplify()
    return ps


board = pcbnew.LoadBoard(sys.argv[1])
# remove previous art / titles so the script can be re-run
for d in list(board.GetDrawings()):
    if d.GetClass() == "PCB_SHAPE" and d.GetLayer() == pcbnew.F_SilkS and d.GetShape() == pcbnew.SHAPE_T_POLY:
        board.Remove(d)
    elif d.GetClass() == "PCB_TEXT" and d.GetText() in OLD_TITLES:
        board.Remove(d)

for name, cx in ICONS:
    w, h, px = read_bit(os.path.join(ART, name + ".bit"))
    ps = icon_poly(w, h, px, cx, CENTER_Y)
    for i in range(ps.OutlineCount()):
        one = pcbnew.SHAPE_POLY_SET()
        one.AddOutline(ps.Outline(i))
        for hidx in range(ps.HoleCount(i)):
            one.AddHole(ps.Hole(i, hidx))
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_POLY)
        s.SetPolyShape(one)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetLayer(pcbnew.F_SilkS)
        board.Add(s)
    print(f"{name}: {w}x{h}px -> {w*PX:.1f}x{h*PX:.1f} mm, {ps.OutlineCount()} polygons")

# board title on the back silkscreen
t = pcbnew.PCB_TEXT(board)
t.SetText(TITLE)
t.SetPosition(pcbnew.VECTOR2I(MM(OX + 20.0), MM(OY + 22.0)))
t.SetLayer(pcbnew.B_SilkS)
t.SetMirrored(True)
t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2)))
t.SetTextThickness(MM(0.18))
board.Add(t)

pcbnew.SaveBoard(sys.argv[1], board)
print("art pass done (%d icons)" % len(ICONS))
