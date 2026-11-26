"""Short through-via escapes for front gate/boot components, outside all solder lands.
The controller lead-to-EP gap permits 0.60/0.30 through vias with 0.175 mm land
clearance; these sit under the package body, outside both EP and signal solder pads.
"""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/08-conventional-vias/results';b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()};pads=[a for f in b.GetFootprints()for a in f.Pads()if a.GetNumber()];conversion=json.loads((A/'through_via_conversion.json').read_text());protected={v for q in conversion['new_controller_escape_vias']for v in q['track_uuids']+[q['via_uuid']]};plans=[];retained=[];removed=[]
def pt(q):return[p.ToMM(q.x),p.ToMM(q.y)]
def xy(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def pad(ref,num):return next(a for a in fps[ref].Pads()if a.GetNumber()==str(num))
gate=json.loads((A/'conventional_gate_escapes.json').read_text())['escapes']
for q in gate:
 if q['net'] not in ['TG1','TG4','TG5']:continue
 top=int(q['net'][2:])%2==1;y=69.0 if top else 71.0
 points=[q['start'],[q['start'][0],y],[q['end'][0],y],q['end']]
 for a,z in zip(points,points[1:]):plans.append({'net':q['net'],'start':a,'end':z,'layer':p.F_Cu})
def circle(a,z,c,r):
 dx,dy=z[0]-a[0],z[1]-a[1];vx,vy=a[0]-c[0],a[1]-c[1];aa=dx*dx+dy*dy
 if aa<1e-12:return(0,1)if math.hypot(vx,vy)<r else None
 bb=2*(vx*dx+vy*dy);disc=bb*bb-4*aa*(vx*vx+vy*vy-r*r)
 if disc<0:return None
 lo,hi=(-bb-math.sqrt(disc))/(2*aa),(-bb+math.sqrt(disc))/(2*aa)
 if hi<0 or lo>1:return None
 return max(0,lo),min(1,hi)
def rect(a,z,cx,cy,hx,hy):
 lo,hi=0.,1.
 for v,d,mn,mx in[(a[0],z[0]-a[0],cx-hx,cx+hx),(a[1],z[1]-a[1],cy-hy,cy+hy)]:
  if abs(d)<1e-12:
   if v<mn or v>mx:return None
  else:
   u,w=sorted([(mn-v)/d,(mx-v)/d]);lo,hi=max(lo,u),min(hi,w)
   if lo>hi:return None
 return max(0,lo),min(1,hi)
def capsule_cuts(a,z,q,r):
 c,e=q['start'],q['end'];length=math.dist(c,e);ux,uy=(e[0]-c[0])/length,(e[1]-c[1])/length
 def coords(v):return[(v[0]-c[0])*ux+(v[1]-c[1])*uy,-(v[0]-c[0])*uy+(v[1]-c[1])*ux]
 vals=[circle(a,z,c,r),circle(a,z,e,r),rect(coords(a),coords(z),length/2,0,length/2,r)];return[v for v in vals if v is not None]
for t in list(b.GetTracks()):
 n=t.GetNetname();uid=t.m_Uuid.AsString()
 if isinstance(t,p.PCB_VIA):
  if any(n!=q['net'] and capsule_cuts(pt(t.GetPosition()),pt(t.GetPosition()),q,p.ToMM(t.GetWidth(p.F_Cu))/2+.075+.16) for q in plans):
   assert uid not in protected,'Manual escape conflicts with fixed fanout';removed.append({'uuid':uid,'net':n});retained.append(t);b.Remove(t)
  continue
 a,z=pt(t.GetStart()),pt(t.GetEnd());cuts=[]
 for q in plans:
  if q['net']==n:continue
  pass
  if t.GetLayer()==q['layer']:cuts.extend(capsule_cuts(a,z,q,.075+p.ToMM(t.GetWidth())/2+.20))
 if not cuts:continue
 assert uid not in protected,'Manual escape conflicts with fixed controller fanout'
 if isinstance(t,p.PCB_ARC):retained.append(t);removed.append({'uuid':uid,'net':n});b.Remove(t);continue
 merged=[]
 for lo,hi in sorted(cuts):
  if merged and lo<=merged[-1][1]+1e-8:merged[-1][1]=max(hi,merged[-1][1])
  else:merged.append([lo,hi])
 last=0;keep=[]
 for lo,hi in merged:
  if lo>last:keep.append((last,lo))
  last=max(last,hi)
 if last<1:keep.append((last,1))
 for lo,hi in keep:
  if(hi-lo)*math.dist(a,z)<.03:continue
  new=p.PCB_TRACK(b);new.SetStart(xy([a[0]+lo*(z[0]-a[0]),a[1]+lo*(z[1]-a[1])]));new.SetEnd(xy([a[0]+hi*(z[0]-a[0]),a[1]+hi*(z[1]-a[1])]));new.SetWidth(t.GetWidth());new.SetLayer(t.GetLayer());new.SetNetCode(t.GetNetCode());new.SetLocked(t.IsLocked());b.Add(new)
 removed.append({'uuid':uid,'net':n});retained.append(t);b.Remove(t)
for q in plans:
 t=p.PCB_TRACK(b);t.SetStart(xy(q['start']));t.SetEnd(xy(q['end']));t.SetWidth(p.FromMM(.15));t.SetLayer(q['layer']);t.SetNet(nets[q['net']]);b.Add(t)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b);(A/'gate_doglegs.json').write_text(json.dumps({'escapes':plans,'clipped_routing':removed,'no_fill_or_cap':True,'native_DRC_required':True},indent=2)+'\n');print('Added conventional local escapes',len(plans),'clipped routes',len(removed))
