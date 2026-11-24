"""Conventional HOL escapes on the driver side of the quiet-signal ring."""
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));u=next(f for f in b.GetFootprints()if f.GetReference()=='U1');retained=[]
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
for t in list(b.GetTracks()):
 if t.GetNetname()in ['HOL1','HOL2']:retained.append(t);b.Remove(t)
for n,num,x,y in [(1,23,43.7,28.9),(2,8,36.1,29.0)]:
 a=next(a for a in u.Pads()if a.GetNumber()==str(num));sx,sy=p.ToMM(a.GetPosition().x),p.ToMM(a.GetPosition().y);neck=(sx+(.55 if n==1 else-.55),sy)
 for z,e in [((sx,sy),neck),(neck,(x,y))]:
  t=p.PCB_TRACK(b);t.SetStart(xy(*z));t.SetEnd(xy(*e));t.SetWidth(p.FromMM(.2));t.SetLayer(p.F_Cu);t.SetNet(a.GetNet());b.Add(t)
 v=p.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(a.GetNet());v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
