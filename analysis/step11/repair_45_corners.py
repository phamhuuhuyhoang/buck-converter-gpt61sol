"""Remove acute two-track folds using clearance-checked octilinear alternatives."""
import sys,runpy,json
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;board=Path(sys.argv[1]);out=Path(sys.argv[2]);sys.argv=[str(R/'route_45.py'),str(board),str(out),'--helpers-only'];g=runpy.run_path(str(R/'route_45.py'));b=g['b'];byid=g['byid'];uid=g['uid'];pt=g['pt'];removed=g['removed'];retained=[];rows=[];held=[]
d=json.loads((out/'routing_quality.json').read_text())
def lands(ts):
 result=set()
 for t in ts:
  for o in g['objects']:
   if not isinstance(o,(p.PAD,p.PCB_VIA)) or o.GetNetCode()!=t.GetNetCode() or not o.IsOnLayer(t.GetLayer()) or not o.GetBoundingBox().Intersects(t.GetBoundingBox()):continue
   if t.GetEffectiveShape(t.GetLayer()).Collide(o.GetEffectiveShape(t.GetLayer()),0):result.add(uid(o))
 return result
for q in d['acute_junctions_outside_lands']:
 if any(k in removed for k in q['tracks']):continue
 ts=[byid[k] for k in q['tracks']];target=tuple(round(v*1e6) for v in q['position_mm']);v=min([pt(t.GetStart()) for t in ts]+[pt(t.GetEnd()) for t in ts],key=lambda v:g['distance'](v,target));ends=[pt(t.GetEnd()) if pt(t.GetStart())==v else pt(t.GetStart()) for t in ts]
 if any(t.IsLocked() for t in ts):held.append(dict(q,reason='locked'));continue
 if ends[0]==ends[1]:
  retained.append(ts[1]);b.Remove(ts[1]);removed.add(uid(ts[1]));rows.append(dict(q,repair='duplicate leg removed, one retained'));continue
 options=sorted(g['basic'](*ends),key=lambda path:(sum(g['distance'](x,y) for x,y in zip(path,path[1:])),len(path)));new=None;oldlands=lands(ts)
 for path in options:
  if not g['valid'](path,ts[0]):continue
  candidates=[]
  for x,y in zip(path,path[1:]):
   t=p.PCB_TRACK(b);t.SetStart(g['vxy'](x));t.SetEnd(g['vxy'](y));t.SetLayer(ts[0].GetLayer());t.SetWidth(ts[0].GetWidth());t.SetNetCode(ts[0].GetNetCode());candidates.append(t)
  if lands(candidates)==oldlands:new=(path,candidates);break
 if new is None:held.append(dict(q,reason='Clearance or direct land contact prevents local replacement'));continue
 path,candidates=new
 for t in ts:retained.append(t);b.Remove(t);removed.add(uid(t))
 for t in candidates:b.Add(t);g['insert'](t)
 rows.append(dict(q,polyline_mm=[g['mm'](v) for v in path]))
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(board),b)
(out/'corner_repairs.json').write_text(json.dumps({'repairs':rows,'held':held,'native_DRC_required':True},indent=2)+'\n');print('Corners repaired',len(rows),'held',len(held))
