import sys, pcbnew
MM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
gnd = b.FindNet("GND")
def fragments():
    vias = [t.GetPosition() for t in b.GetTracks() if t.GetClass()=="PCB_VIA" and t.GetNetname()=="GND"]
    out = []
    for z in b.Zones():
        if z.GetNetname()!="GND" or z.GetLayer() not in (pcbnew.F_Cu, pcbnew.B_Cu): continue
        polys = z.GetFilledPolysList(z.GetLayer())
        for i in range(polys.OutlineCount()):
            ol = polys.Outline(i)
            if not any(ol.PointInside(v) for v in vias):
                out.append((z.GetLayer(), ol))
    return out
obst = [p for fp in b.GetFootprints() for p in fp.Pads()] + list(b.GetTracks())
def ok(pt, r):
    for o in obst:
        same = o.GetNetCode() == gnd.GetNetCode()
        need = r + (0.0 if same and o.GetClass()!="PCB_VIA" else 0.2)
        if o.GetClass()=="PAD" and o.HasHole(): need = r + 0.4
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if o.GetLayerSet().Contains(L):
                if o.GetEffectiveShape(L).Collide(pcbnew.SHAPE_CIRCLE(pt, MM(need))): return False
                break
    return True
added = 0
for L, ol in fragments():
    bb = ol.BBox(); done = False
    for dia, drill in ((0.6, 0.3), (0.5, 0.25), (0.45, 0.2)):
        r = dia/2
        y = bb.GetTop()
        while y <= bb.GetBottom() and not done:
            x = bb.GetLeft()
            while x <= bb.GetRight() and not done:
                pt = pcbnew.VECTOR2I(int(x), int(y))
                circ = pcbnew.SHAPE_CIRCLE(pt, MM(r))
                inside = ol.PointInside(pt) and all(ol.PointInside(pcbnew.VECTOR2I(int(x+dx*MM(r)), int(y+dy*MM(r)))) for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)))
                if inside and ok(pt, r):
                    v = pcbnew.PCB_VIA(b); v.SetPosition(pt); v.SetWidth(MM(dia)); v.SetDrill(MM(drill)); v.SetNet(gnd)
                    b.Add(v); obst.append(v); added += 1; done = True
                    print("via %.2f,%.2f d%.2f" % (x/1e6-100, y/1e6-100, dia))
                x += MM(0.05)
            y += MM(0.05)
        if done: break
    if not done: print("NO SPOT for fragment", bb.GetLeft()/1e6-100, bb.GetTop()/1e6-100)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[1], b)
print("added", added)
