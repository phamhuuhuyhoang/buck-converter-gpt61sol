"""Reserve the MOSFET-side GH2 connection before its neighboring TG2 route."""
from pathlib import Path
import pcbnew as p,math
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};retained=[]
def pt(q):return(p.ToMM(q.x),p.ToMM(q.y))
def near(a,z):return math.dist(a,z)<1e-5
pg=[((38.8,33.1),(38.8,34)),((41.2,33.1),(41.2,34))]
fixed=(33.9,29.375);term=[]
for ref,num in [('QH2','4'),('RHPD2','1')]:term.append(pt(next(a.GetPosition()for a in fps[ref].Pads()if a.GetNumber()==num)))
for t in list(b.GetTracks()):
 if t.GetNetname()=='PGND'and not isinstance(t,p.PCB_VIA)and any((near(pt(t.GetStart()),a)and near(pt(t.GetEnd()),z))or(near(pt(t.GetEnd()),a)and near(pt(t.GetStart()),z))for a,z in pg):t.SetWidth(p.FromMM(.2))
 if t.GetNetname()not in ['GH2','TG2']:continue
 if isinstance(t,p.PCB_VIA):keep=t.GetNetname()=='GH2'and near(pt(t.GetPosition()),fixed)
 else:
  a,z=pt(t.GetStart()),pt(t.GetEnd());keep=t.GetWidth()<=p.FromMM(.2)or(t.GetNetname()=='GH2'and((near(a,fixed)and any(near(z,q)for q in term))or(near(z,fixed)and any(near(a,q)for q in term))))
 if not keep:retained.append(t);b.Remove(t)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b);print('Reset blocking GH2/TG2 routes',len(retained))
