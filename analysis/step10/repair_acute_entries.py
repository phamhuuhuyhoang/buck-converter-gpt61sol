"""Replace acute, unlocked two-leg backtracks with a clearance-checked chord.
Preserve direct land contacts; native DRC must validate external branch continuity.
"""
import runpy,sys,json
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent
ns=runpy.run_path(str(R/'routing_quality.py'));b=ns['b'];a=ns['args'];byid=ns['byid'];make=ns['make'];pt=ns['pt'];uid=ns['uid'];changes=[];held=[];retained=[]
for q in ns['out']['acute_junctions_outside_lands']:
 ts=[byid[x] for x in q['tracks']];target=tuple(round(x*1e6) for x in q['position_mm']);v=min([pt(t.GetStart()) for t in ts]+[pt(t.GetEnd()) for t in ts],key=lambda x:ns['length'](x,target));ends=[pt(t.GetEnd()) if pt(t.GetStart())==v else pt(t.GetStart()) for t in ts]
 if any(t.IsLocked() for t in ts):held.append(dict(q,reason='locked'));continue
 t=make(*ends,ts[0]);excluded={uid(x) for x in ts};blocked=ns['blockers'](t,excluded)
 old={x for x in ns['contacts'](ts,excluded) if isinstance(byid[x],(p.PAD,p.PCB_VIA))};new={x for x in ns['contacts']([t],excluded) if isinstance(byid[x],(p.PAD,p.PCB_VIA))}
 if blocked or old!=new:held.append(dict(q,foreign_obstacles=blocked,lost_lands=sorted(old-new),new_lands=sorted(new-old)));continue
 # Identical overlapping legs still provide a branch connection: keep one.
 to_remove=ts[1:] if ends[0]==ends[1] else ts
 for o in to_remove:retained.append(o);b.Remove(o);ns['removed'].add(uid(o))
 if ends[0]!=ends[1]:b.Add(t);ns['insert'](t)
 changes.append(dict(q,new_start_mm=ns['mm'](ends[0]),new_end_mm=ns['mm'](ends[1])))
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.board),b)
(a.output/'acute_repairs.json').write_text(json.dumps({'repaired':changes,'held':held,'native_DRC_and_power_audit_required':True},indent=2)+'\n');print('Acute repairs',len(changes),'held',len(held))
