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
for n in range(1,7):
 cx,cy=pt(fps['U'+str((n+1)//2)].GetPosition());top=n%2==1
 for ref,dx in [('RGH',-1.2 if top else 1.2),('RGOFFH',1.2 if top else -1.2)]:
  a=pad(ref+str(n),2);plans.append({'net':'GH'+str(n),'source':ref+str(n)+':2','start':pt(a.GetPosition()),'end':[cx+dx,cy+(-2.125 if top else 2.125)],'layer':p.F_Cu})
for ref,net,end,layer in [('CBOOT2','BOOST2',[35,71.9],p.F_Cu),('DBOOT2','BOOST2',[29,72.6],p.F_Cu)]:plans.append({'net':net,'source':ref+':1','start':pt(pad(ref,1).GetPosition()),'end':end,'layer':layer})
for q in plans:
 for a in pads:
  bb=a.GetBoundingBox();dx=max(p.ToMM(bb.GetX())-q['end'][0],0,q['end'][0]-p.ToMM(bb.GetRight()));dy=max(p.ToMM(bb.GetY())-q['end'][1],0,q['end'][1]-p.ToMM(bb.GetBottom()));gap=math.hypot(dx,dy)-.3
  assert gap>=(.1 if a.GetNetname()==q['net']else .15)-1e-5,('New gate escape overlaps pad',q,a.GetParentFootprint().GetReference(),a.GetNumber(),gap)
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
# Thermal corner straps clear the neighboring conventional signal escapes.
for t in b.GetTracks():
 if not isinstance(t,p.PCB_VIA) and t.m_Uuid.AsString() in protected and t.GetNetname()=='PGND':t.SetWidth(p.FromMM(.25))
for t in list(b.GetTracks()):
 n=t.GetNetname();uid=t.m_Uuid.AsString()
 if isinstance(t,p.PCB_VIA):
  if any(n!=q['net']and math.dist(pt(t.GetPosition()),q['end'])<p.ToMM(t.GetWidth(p.F_Cu))/2+.3+.152 for q in plans):
   assert uid not in protected,'Manual escape conflicts with fixed fanout';removed.append({'uuid':uid,'net':n});retained.append(t);b.Remove(t)
  continue
 a,z=pt(t.GetStart()),pt(t.GetEnd());cuts=[]
 for q in plans:
  if q['net']==n:continue
  if c:=circle(a,z,q['end'],.3+p.ToMM(t.GetWidth())/2+.20):cuts.append(c)
  if t.GetLayer()==q['layer']:cuts.extend(capsule_cuts(a,z,q,.075+p.ToMM(t.GetWidth())/2+.20))
 if not cuts:continue
 assert uid not in protected,('Manual escape conflicts with fixed controller fanout',n,pt(t.GetStart()),pt(t.GetEnd()),cuts)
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
 v=p.PCB_VIA(b);v.SetPosition(xy(q['end']));v.SetWidth(p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(nets[q['net']]);v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v)
 t=p.PCB_TRACK(b);t.SetStart(xy(q['start']));t.SetEnd(xy(q['end']));t.SetWidth(p.FromMM(.15));t.SetLayer(q['layer']);t.SetNet(nets[q['net']]);b.Add(t);q.update(via_uuid=v.m_Uuid.AsString(),track_uuid=t.m_Uuid.AsString(),layer_name=b.GetLayerName(q['layer']))
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b);(A/'conventional_output_escapes.json').write_text(json.dumps({'escapes':plans,'clipped_routing':removed,'no_fill_or_cap':True,'native_DRC_required':True},indent=2)+'\n');print('Added conventional local escapes',len(plans),'clipped routes',len(removed))
