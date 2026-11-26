"""Conventional controller fanout: no HDI, no via lands in component pads.
Baseline 36e80a4. New vias use 0.60/0.30 mm through construction, tented and unfilled.
Native DRC and routing completion are required after applying this placement/rip-up step.
"""
from pathlib import Path
import pcbnew as p,json,math,re,collections
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/08-conventional-vias/results';A.mkdir(parents=True,exist_ok=True);b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()};retained=[];moved=[];removed=[];created=[]
assert any(isinstance(t,p.PCB_VIA)and t.GetViaType()==p.VIATYPE_MICROVIA for t in b.GetTracks()),'Conversion already applied or wrong baseline'
def mm(v):return p.FromMM(v)
def xy(q):return p.VECTOR2I(mm(q[0]),mm(q[1]))
def pt(q):return[p.ToMM(q.x),p.ToMM(q.y)]
def finish(v):
 v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);v.SetFrontPluggingMode(p.PLUGGING_MODE_NOT_PLUGGED);v.SetBackPluggingMode(p.PLUGGING_MODE_NOT_PLUGGED);v.SetFrontCoveringMode(p.COVERING_MODE_NOT_COVERED);v.SetBackCoveringMode(p.COVERING_MODE_NOT_COVERED);v.SetIsFree(True)
for n in range(1,7):
 dy=-2 if n%2 else 2
 for prefix in ['QH','RGH','RGOFFH','RHPD','CBOOT','DBOOT']:
  f=fps[prefix+str(n)];old=pt(f.GetPosition());new=[old[0]+((1.8 if n%2 else-1.8)if prefix=='RGH'else 0),old[1]+dy];f.SetPosition(xy(new));moved.append({'reference':f.GetReference(),'before_mm':old,'after_mm':new})
for n in range(1,7):
 for prefix,dx,dy in [('CBOOT',2,1.6),('DBOOT',2,.4),('RHPD',1,1.3)]:
  f=fps[prefix+str(n)];v=pt(f.GetPosition());new=[v[0]+(dx if n%2 else-dx),v[1]+(dy if n%2 else-dy)];f.SetPosition(xy(new));row=next(q for q in moved if q['reference']==f.GetReference());row['after_mm']=new
for n in range(1,4):
 for prefix,dy in [('CVCCA',-1.5),('CVCCB',1.5)]:
  f=fps[prefix+str(n)];old=pt(f.GetPosition());new=[old[0],old[1]+dy];f.SetPosition(xy(new));moved.append({'reference':f.GetReference(),'before_mm':old,'after_mm':new})
centers=[pt(fps['U'+str(n)].GetPosition())for n in range(1,4)];planned=[]
for k,(cx,cy)in enumerate(centers,1):
 f=fps['U'+str(k)]
 for a in f.Pads():
  if not a.GetNumber()or a.GetNumber()=='41'or a.GetNetname().startswith('unconnected-'):continue
  c=pt(a.GetPosition());dx,dy=c[0]-cx,c[1]-cy;target=[cx+math.copysign(5.0,dx),cy+dy*1.6]if abs(dx)>abs(dy)else[cx+dx*1.6,cy+math.copysign(5.0,dy)];neck=[cx+math.copysign(3.55,dx),c[1]]if abs(dx)>abs(dy)else[c[0],cy+math.copysign(3.55,dy)];planned.append({'reference':f.GetReference(),'pin':a.GetNumber(),'net':a.GetNetname(),'start':c,'neck':neck,'target':target,'width':.15})
 for dx in [-1.95,1.95]:
  for dy in [-1.95,1.95]:planned.append({'reference':f.GetReference(),'pin':'41','net':'PGND','start':[cx+math.copysign(1.35,dx),cy+math.copysign(1.35,dy)],'target':[cx+dx,cy+dy],'width':.6})
pads=[a for f in b.GetFootprints()for a in f.Pads()if a.GetNumber()];moved_refs={r['reference']for r in moved};moved_pads=[a for a in pads if a.GetParentFootprint().GetReference()in moved_refs];tracks=list(b.GetTracks())
def pad_gap(c,r,a):
 bb=a.GetBoundingBox();dx=max(p.ToMM(bb.GetX())-c[0],0,c[0]-p.ToMM(bb.GetRight()));dy=max(p.ToMM(bb.GetY())-c[1],0,c[1]-p.ToMM(bb.GetBottom()));return math.hypot(dx,dy)-r
for q in planned:
 assert all(pad_gap(q['target'],.3,a)>=.1-1e-5 for a in pads if any(a.GetLayerSet().Contains(l)for l in[p.F_Cu,p.B_Cu])),('Via overlaps solder land',q)
def controller_box(c):return any(abs(c[0]-x)<5.65 and abs(c[1]-y)<5.65 for x,y in centers)
def reset_net(n):return bool(re.fullmatch(r'(GH|TG|HOL|BOOST|SW)[1-6]',n))
# Clip old B-side escape routes at the fanout-box boundary, retaining distant routed copper.
def box_interval(a,z,cx,cy,hx=5.65,hy=5.65):
 lo,hi=0.,1.;dx,dy=z[0]-a[0],z[1]-a[1]
 for v,d,mn,mx in [(a[0],dx,cx-hx,cx+hx),(a[1],dy,cy-hy,cy+hy)]:
  if abs(d)<1e-12:
   if v<mn or v>mx:return None
  else:
   u,w=(mn-v)/d,(mx-v)/d
   if u>w:u,w=w,u
   lo,hi=max(lo,u),min(hi,w)
   if lo>hi:return None
 return(max(0,lo),min(1,hi))
def circle_interval(a,z,c,r):
 dx,dy=z[0]-a[0],z[1]-a[1];vx,vy=a[0]-c[0],a[1]-c[1];aa=dx*dx+dy*dy
 if aa<1e-12:return(0,1)if math.hypot(vx,vy)<r else None
 bb=2*(vx*dx+vy*dy);cc=vx*vx+vy*vy-r*r;disc=bb*bb-4*aa*cc
 if disc<0:return None
 lo,hi=(-bb-math.sqrt(disc))/(2*aa),(-bb+math.sqrt(disc))/(2*aa)
 if hi<0 or lo>1:return None
 return max(0,lo),min(1,hi)
for t in tracks:
 n=t.GetNetname();reason=None
 if isinstance(t,p.PCB_VIA):
  c=pt(t.GetPosition());r=p.ToMM(t.GetWidth(p.F_Cu))/2
  if t.GetViaType()!=p.VIATYPE_THROUGH:reason='HDI via removed'
  elif controller_box(c):reason='old controller escape/thermal via removed'
  elif reset_net(n):reason='high-side local routing reset'
  elif any(pad_gap(c,r,a)<(.1 if t.GetNetCode()==a.GetNetCode()else .15)-1e-5 for a in pads if any(a.GetLayerSet().Contains(l)for l in[p.F_Cu,p.B_Cu])):reason='via overlaps or approaches solder land'
  elif any(math.dist(c,q['target'])<r+.3+.18 for q in planned):reason='via conflicts with new fanout'
  if reason:removed.append({'uuid':t.m_Uuid.AsString(),'net':n,'reason':reason});retained.append(t);b.Remove(t)
  else:finish(t)
  continue
 if reset_net(n):reason='high-side/bootstrap/driver return routing reset'
 a,z=pt(t.GetStart()),pt(t.GetEnd());intervals=[]
 if not reason:
  if isinstance(t,p.PCB_ARC):
   bb=t.GetBoundingBox()
   if(t.GetLayer()==p.B_Cu and any(not(p.ToMM(bb.GetRight())<x-5.65 or p.ToMM(bb.GetX())>x+5.65 or p.ToMM(bb.GetBottom())<y-5.65 or p.ToMM(bb.GetY())>y+5.65)for x,y in centers))or any(n!=q['net']and circle_interval(a,z,q['target'],.3+p.ToMM(t.GetWidth())/2+.2)for q in planned):reason='arc conflicts with fanout area'
   for pad in moved_pads:
    if pad.GetNetCode()==t.GetNetCode()or not pad.GetLayerSet().Contains(t.GetLayer()):continue
    pb=pad.GetBoundingBox();gap=.2+p.ToMM(t.GetWidth())/2
    if not(p.ToMM(bb.GetRight())<p.ToMM(pb.GetX())-gap or p.ToMM(bb.GetX())>p.ToMM(pb.GetRight())+gap or p.ToMM(bb.GetBottom())<p.ToMM(pb.GetY())-gap or p.ToMM(bb.GetY())>p.ToMM(pb.GetBottom())+gap):reason='arc conflicts with moved component'
  else:
   if t.GetLayer()==p.B_Cu:
    intervals.extend(v for x,y in centers if(v:=box_interval(a,z,x,y))is not None)
   intervals.extend(v for q in planned if n!=q['net']and(v:=circle_interval(a,z,q['target'],.3+p.ToMM(t.GetWidth())/2+.2))is not None)
   for pad in moved_pads:
    if pad.GetNetCode()==t.GetNetCode()or not pad.GetLayerSet().Contains(t.GetLayer()):continue
    bb=pad.GetBoundingBox();cx=p.ToMM(bb.GetCenter().x);cy=p.ToMM(bb.GetCenter().y);extra=.2+p.ToMM(t.GetWidth())/2;hx=p.ToMM(bb.GetWidth())/2+extra;hy=p.ToMM(bb.GetHeight())/2+extra;cut=box_interval(a,z,cx,cy,hx,hy)
    if cut:intervals.append(cut)

 if reason or intervals:
  removed.append({'uuid':t.m_Uuid.AsString(),'net':n,'reason':reason or'clipped for conventional fanout'})
  if not reason:
   merged=[]
   for lo,hi in sorted(intervals):
    if merged and lo<=merged[-1][1]+1e-8:merged[-1][1]=max(hi,merged[-1][1])
    else:merged.append([lo,hi])
   keep=[];last=0
   for lo,hi in merged:
    if lo>last:keep.append((last,lo))
    last=max(last,hi)
   if last<1:keep.append((last,1))
   for lo,hi in keep:
    if(hi-lo)*math.dist(a,z)<.03:continue
    q=p.PCB_TRACK(b);q.SetStart(xy([a[0]+lo*(z[0]-a[0]),a[1]+lo*(z[1]-a[1])]));q.SetEnd(xy([a[0]+hi*(z[0]-a[0]),a[1]+hi*(z[1]-a[1])]));q.SetWidth(t.GetWidth());q.SetLayer(t.GetLayer());q.SetNetCode(t.GetNetCode());q.SetLocked(t.IsLocked());b.Add(q)
  retained.append(t);b.Remove(t)
for q in planned:
 v=p.PCB_VIA(b);v.SetPosition(xy(q['target']));v.SetWidth(mm(.6));v.SetDrill(mm(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(nets[q['net']]);finish(v);b.Add(v)
 points=[q['start']]+([q['neck']]if'neck'in q else[])+[q['target']];track_ids=[]
 for start,end in zip(points,points[1:]):
  t=p.PCB_TRACK(b);t.SetStart(xy(start));t.SetEnd(xy(end));t.SetWidth(mm(q['width']));t.SetLayer(p.B_Cu);t.SetNet(nets[q['net']]);b.Add(t);track_ids.append(t.m_Uuid.AsString())
 created.append(dict(q,via_uuid=v.m_Uuid.AsString(),track_uuids=track_ids))
s=b.GetDesignSettings();s.m_FillVias=False;s.m_CapVias=False;s.m_PlugViasFront=False;s.m_PlugViasBack=False;s.m_CoverViasFront=False;s.m_CoverViasBack=False;s.m_TentViasFront=True;s.m_TentViasBack=True
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(A/'through_via_conversion.json').write_text(json.dumps({'baseline_commit':'36e80a4','moved_footprints':moved,'removed_routing':removed,'new_controller_escape_vias':created,'policy':'Only through vias; no copper-land overlap with component pads; tented, no fill/cap/plug/cover','native_DRC_and_rerouting_required':True},indent=2)+'\n')
manifest=json.loads((R/'placement_manifest.json').read_text())
for row in manifest:
 f=fps[row['ref']];row['x_mm'],row['y_mm']=pt(f.GetPosition());row['rotation_deg']=f.GetOrientationDegrees()
(R/'placement_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Moved footprints',len(moved),'removed routing',len(removed),'new standard fanout vias',len(created))
