import sys, math, pcbnew
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet("GND")
OX, OY, W, H = 100, 100, 86, 56
obst = []  # (shape, net) for non-GND copper + all holes
for fp in b.GetFootprints():
    for p in fp.Pads():
        obst.append(p)
for t in b.GetTracks():
    obst.append(t)
VR, CL = 0.3, 0.25
def free(x, y):
    pt = pcbnew.VECTOR2I(MM(x), MM(y))
    for o in obst:
        same = o.GetNetCode() == gnd.GetNetCode()
        need = VR + (0.25 if same else CL + 0.05)
        if o.GetClass() == "PAD" and o.HasHole():
            need = max(need, VR + 0.5)
        lset = o.GetLayerSet()
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if lset.Contains(L):
                sh = o.GetEffectiveShape(L)
                if sh.Collide(pcbnew.SHAPE_CIRCLE(pt, MM(need))):
                    return False
                break
    return True
# lanyard hole keepouts
holes = [(107, 103.6), (179, 103.6)]
n = 0
y = OY + 2.5
while y < OY + H - 2:
    x = OX + 2.5
    while x < OX + W - 2:
        ok = all(math.hypot(x - hx, y - hy) > 3.0 for hx, hy in holes)
        # badge-clip slot (13 x 3 mm at 43,4.3) + 1 mm margin
        if abs(x - (OX + 43.0)) < 6.5 + 1.0 and abs(y - (OY + 4.3)) < 1.5 + 1.0:
            ok = False
        # stay out of the rounded corners
        for cx, cy in [(OX+3, OY+3), (OX+W-3, OY+3), (OX+3, OY+H-3), (OX+W-3, OY+H-3)]:
            if abs(x-cx) < 3 and abs(y-cy) < 3 and math.hypot(x-cx, y-cy) > 1.5 and ((x-cx)*(cx-(OX+W/2)) > 0) and ((y-cy)*(cy-(OY+H/2)) > 0):
                ok = False
        if ok and free(x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
            v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3)); v.SetNet(gnd); b.Add(v); n += 1
            obst.append(v)
        x += 3.0
    y += 3.0
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("stitch vias", n)
