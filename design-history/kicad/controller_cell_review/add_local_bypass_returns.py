"""Direct local PGND vias for controller/VCC bypass capacitors; no distant top-layer return chain."""
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};net=next(n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()=='PGND')
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def add(start,end,diam=.6,width=.65):
 t=p.PCB_TRACK(b);t.SetStart(xy(*start));t.SetEnd(xy(*end));t.SetWidth(p.FromMM(width));t.SetLayer(p.F_Cu);t.SetNet(net);b.Add(t)
 v=p.PCB_VIA(b);v.SetPosition(xy(*end));v.SetWidth(p.FromMM(diam));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v)
for ref,dy in [('CVCCA1',1.5),('CVCCB1',1.5),('CVCCX1',-1.5)]:
 a=next(a for a in fps[ref].Pads()if a.GetNumber()=='2');x,y=p.ToMM(a.GetPosition().x),p.ToMM(a.GetPosition().y);add((x,y),(x,y+dy))
for x in [38.8,41.2]:add((x,33.1),(x,34),.8,.2)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
