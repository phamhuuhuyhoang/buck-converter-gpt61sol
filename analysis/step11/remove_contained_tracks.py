"""Remove unlocked straight-track capsules wholly covered by another same-net track.
A two-nanometre containment tolerance also removes serialization-scale stubs.
Capsule containment avoids connectivity
ambiguities from overlapping duplicate segment objects. Native DRC follows.
"""
import pcbnew as p,json,sys,math
from pathlib import Path
board=Path(sys.argv[1]);out=Path(sys.argv[2]);b=p.LoadBoard(str(board));tracks=[t for t in b.GetTracks() if not isinstance(t,(p.PCB_VIA,p.PCB_ARC))];removed=set();keep=[];rows=[]
def pt(q):return q.x,q.y
def distance(q,v,w):
 dx,dy=w[0]-v[0],w[1]-v[1];den=dx*dx+dy*dy;u=max(0,min(1,((q[0]-v[0])*dx+(q[1]-v[1])*dy)/den)) if den else 0;return math.hypot(q[0]-v[0]-u*dx,q[1]-v[1]-u*dy)
for t in sorted(tracks,key=lambda t:t.GetLength()):
 if t.IsLocked():continue
 uid=t.m_Uuid.AsString()
 for o in tracks:
  other=o.m_Uuid.AsString()
  if other==uid or other in removed or o.GetLayer()!=t.GetLayer() or o.GetNetCode()!=t.GetNetCode() or o.GetWidth()<t.GetWidth():continue
  radius=(o.GetWidth()-t.GetWidth())/2
  if all(distance(pt(v),pt(o.GetStart()),pt(o.GetEnd()))<=radius+2 for v in [t.GetStart(),t.GetEnd()]):
   removed.add(uid);keep.append(t);b.Remove(t);rows.append({'removed_uuid':uid,'covered_by_uuid':other,'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer())});break
b.BuildConnectivity();p.SaveBoard(str(board),b);(out/'contained_track_cleanup.json').write_text(json.dumps(rows,indent=2)+'\n');print('Removed physically redundant contained tracks',len(rows))
