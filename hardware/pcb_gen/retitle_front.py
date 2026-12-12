"""Replace the old front title with "Trellis Badge" / "v1.2" without regenerating the board
(copper, zones and drills stay exactly as they are). Run add_art.py afterwards for the icons
and back title.

  python retitle_front.py <board.kicad_pcb>
"""
import sys

import pcbnew

MM = pcbnew.FromMM
OX, OY = 100.0, 100.0
OLD = {"hackstet badge v1.1", "hackstet badge v1.2", "Trellis Badge", "v1.2"}

board = pcbnew.LoadBoard(sys.argv[1])
for d in list(board.GetDrawings()):
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS and d.GetText() in OLD:
        board.Remove(d)
# same text and positions as gen_board.py: either side of the badge-clip slot (x 36.5..49.5)
for s, x in (("Trellis Badge", 22.5), ("v1.2", 64.0)):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + 3.75)))
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.6), MM(1.6)))
    t.SetTextThickness(MM(0.24))
    board.Add(t)
pcbnew.SaveBoard(sys.argv[1], board)
print("front title set")
