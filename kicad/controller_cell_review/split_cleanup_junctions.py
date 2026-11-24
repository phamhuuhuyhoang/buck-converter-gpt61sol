"""Split DRC-flagged tracks at their real same-net junctions before removing orphan tails.
Removing an entire T-connected track can open a circuit; fresh native DRC remains mandatory.
"""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));d=json.loads((R/'drc.json').read_text());ids={q['uuid']for v in d['violations']if v['type']=='track_dangling'for q in v['items']};tracks=list(b.GetTracks());pads=[a for f in b.GetFootprints()for a in f.Pads()];changes=[]
def xy(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def pt(q):return p.ToMM(q.x),p.ToMM(q.y)
def cross(a,z):return a[0]*z[1]-a[1]*z[0]
for t in tracks:
 if t.m_Uuid.AsString()not in ids or isinstance(t,(p.PCB_VIA,p.PCB_ARC)) or t.IsLocked():continue
 a,z=pt(t.GetStart()),pt(t.GetEnd());r=(z[0]-a[0],z[1]-a[1]);den=r[0]*r[0]+r[1]*r[1]
 if den<1e-10:continue
 cuts={0.,1.};n=t.GetNetCode();layer=t.GetLayer()
 def project(q,maxdist):
  u=((q[0]-a[0])*r[0]+(q[1]-a[1])*r[1])/den;c=(a[0]+u*r[0],a[1]+u*r[1])
  if 1e-6<u<1-1e-6 and math.dist(q,c)<=maxdist+1e-7:cuts.add(u)
 for other in tracks:
  if other is t or other.GetNetCode()!=n:continue
  if isinstance(other,p.PCB_VIA):
   if other.GetLayerSet().Contains(layer):project(pt(other.GetPosition()),p.ToMM(t.GetWidth())/2+p.ToMM(other.GetWidth(layer))/2)
   continue
  if other.GetLayer()!=layer:continue
  c,e=pt(other.GetStart()),pt(other.GetEnd());s=(e[0]-c[0],e[1]-c[1]);delta=(c[0]-a[0],c[1]-a[1]);det=cross(r,s)
  if abs(det)>1e-10:
   u,v=cross(delta,s)/det,cross(delta,r)/det
   if 1e-6<u<1-1e-6 and -1e-6<=v<=1+1e-6:cuts.add(u)
  project(c,(p.ToMM(t.GetWidth())+p.ToMM(other.GetWidth()))/2);project(e,(p.ToMM(t.GetWidth())+p.ToMM(other.GetWidth()))/2)
 for pad in pads:
  if pad.GetNetCode()!=n or not pad.GetLayerSet().Contains(layer):continue
  c=pt(pad.GetPosition());u=((c[0]-a[0])*r[0]+(c[1]-a[1])*r[1])/den;q=(a[0]+u*r[0],a[1]+u*r[1])
  if 1e-6<u<1-1e-6 and pad.HitTest(xy(q)):cuts.add(u)
 values=[]
 for u in sorted(cuts):
  if not values or (u-values[-1])*math.sqrt(den)>.00001:values.append(u)
 if len(values)<3:continue
 for u,v in zip(values,values[1:]):
  q=p.PCB_TRACK(b);q.SetStart(xy((a[0]+u*r[0],a[1]+u*r[1])));q.SetEnd(xy((a[0]+v*r[0],a[1]+v*r[1])));q.SetWidth(t.GetWidth());q.SetLayer(layer);q.SetNetCode(n);q.SetLocked(t.IsLocked());b.Add(q)
 changes.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'pieces':len(values)-1});b.Remove(t)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
(R/'cleanup_junction_splits.json').write_text(json.dumps({'splits':changes,'native_DRC_required':True},indent=2)+'\n');print(changes)
