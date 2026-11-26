"""Center unlocked straight-track endpoints already inside same-net solder/via lands.
No via or pad moves. Reject any candidate violating existing copper clearances.
Run native DRC, pad/net parity, protected-tail and power-plane audits afterward.
"""
from pathlib import Path
import sys,json,math
import pcbnew as p
board=Path(sys.argv[1]);out=Path(sys.argv[2]);b=p.LoadBoard(str(board));objects=list(b.GetTracks())+[a for f in b.GetFootprints() for a in f.Pads()];lands=[o for o in objects if isinstance(o,(p.PAD,p.PCB_VIA))];rows=[];retained=[]
def xy(q):return [p.ToMM(q.x),p.ToMM(q.y)]
for t in list(b.GetTracks()):
 if isinstance(t,(p.PCB_VIA,p.PCB_ARC)) or t.IsLocked():continue
 l=t.GetLayer();ends=[t.GetStart(),t.GetEnd()];new=[]
 for v in ends:
  options=[o for o in lands if o.GetNetCode()==t.GetNetCode() and o.IsOnLayer(l) and o.GetEffectiveShape(l).Collide(v,0)]
  new.append(min(options,key=lambda o:math.hypot(o.GetPosition().x-v.x,o.GetPosition().y-v.y)).GetPosition() if options else v)
 if all(a==z for a,z in zip(ends,new)):continue
 # Zero-length copper inside a land is redundant. Retain its UUID by converting
 # to a point only temporarily; remove it after normalizing the other entries.
 if new[0]==new[1]:
  rows.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'old':list(map(xy,ends)),'new':list(map(xy,new)),'removed_inside_land':True});retained.append(t);b.Remove(t);continue
 candidate=p.PCB_TRACK(b);candidate.SetStart(new[0]);candidate.SetEnd(new[1]);candidate.SetLayer(l);candidate.SetWidth(t.GetWidth());candidate.SetNetCode(t.GetNetCode());s=candidate.GetEffectiveShape(l);bad=False
 bb=candidate.GetBoundingBox();bb.Inflate(p.FromMM(.26))
 for o in objects:
  if o.GetNetCode()==t.GetNetCode() or not o.IsOnLayer(l) or not bb.Intersects(o.GetBoundingBox()):continue
  clearance=.250001 if isinstance(o,p.PAD) and o.GetAttribute()==p.PAD_ATTRIB_NPTH else .150001
  if s.Collide(o.GetEffectiveShape(l),p.FromMM(clearance)):bad=True;break
 if bad:continue
 rows.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'old':list(map(xy,ends)),'new':list(map(xy,new)),'removed_inside_land':False});t.SetStart(new[0]);t.SetEnd(new[1])
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(board),b)
out.write_text(json.dumps({'changes':rows,'removed_inside_land':len(retained),'normalized_tracks':len(rows)-len(retained),'native_DRC_required':True},indent=2)+'\n');print('Normalized land entries',len(rows),'redundant inside-land tracks',len(retained))
