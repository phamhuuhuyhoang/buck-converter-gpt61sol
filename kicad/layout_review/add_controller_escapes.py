"""Review-only filled/cappedB-toIn6 microvia escape proposal. Requires HDI vendor approval."""
from pathlib import Path
import pcbnew as p,json,math,re
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));drc=json.loads((R/'drc.json').read_text());items={a.m_Uuid.AsString():a for f in b.GetFootprints()for a in f.Pads()};req={}
for v in drc['unconnected_items']:
 for q in v['items']:
  a=items.get(q['uuid'])
  if a and a.GetParentFootprint().GetReference()in ['U1','U2','U3']:req[q['uuid']]=a
def pt(v):return p.ToMM(v.x),p.ToMM(v.y)
def distance(c,a,z):
 vx,vy=z[0]-a[0],z[1]-a[1];t=max(0,min(1,((c[0]-a[0])*vx+(c[1]-a[1])*vy)/(vx*vx+vy*vy)))if vx or vy else 0
 return math.dist(c,(a[0]+t*vx,a[1]+t*vy))
def conflicts(c,n):
 count=0
 for f in b.GetFootprints():
  for a in f.Pads():
   if a.GetNetCode()==n or not any(a.GetLayerSet().Contains(l)for l in [p.B_Cu,p.In6_Cu]):continue
   bb=a.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=x1+p.ToMM(bb.GetWidth()),y1+p.ToMM(bb.GetHeight());dx=max(x1-c[0],0,c[0]-x2);dy=max(y1-c[1],0,c[1]-y2)
   if math.hypot(dx,dy)<.305:count+=1
 for t in b.GetTracks():
  if t.GetNetCode()==n:continue
  if isinstance(t,p.PCB_VIA):
   if any(t.GetLayerSet().Contains(l)for l in [p.B_Cu,p.In6_Cu])and math.dist(c,pt(t.GetPosition()))<p.ToMM(t.GetWidth(p.B_Cu))/2+.305:count+=1
  elif t.GetLayer()in [p.B_Cu,p.In6_Cu]and distance(c,pt(t.GetStart()),pt(t.GetEnd()))<p.ToMM(t.GetWidth())/2+.305:count+=1
 return count
rows=[]
for uid,a in req.items():
 f=a.GetParentFootprint();c=pt(a.GetPosition());
 if any(isinstance(t,p.PCB_VIA)and t.GetNetCode()==a.GetNetCode()and math.dist(c,pt(t.GetPosition()))<.001 for t in b.GetTracks()):continue
 fc=pt(f.GetPosition());dx,dy=c[0]-fc[0],c[1]-fc[1];axis=(1 if dx>0 else -1,0)if abs(dx)>abs(dy)else(0,1 if dy>0 else -1);chosen=None
 for offset in [0,.1,-.1,.2,-.2,.3]:
  q=(c[0]+offset*axis[0],c[1]+offset*axis[1])
  if conflicts(q,a.GetNetCode())==0:chosen=q;break
 if chosen is None:rows.append({'ref':f.GetReference(),'pin':a.GetNumber(),'added':False,'reason':'No clearB/In6 microvia candidate'});continue
 v=p.PCB_VIA(b);v.SetViaType(p.VIATYPE_MICROVIA);v.SetLayerPair(p.In6_Cu,p.B_Cu);v.SetWidth(p.FromMM(.30));v.SetDrill(p.FromMM(.10));v.SetPosition(p.VECTOR2I(p.FromMM(chosen[0]),p.FromMM(chosen[1])));v.SetNet(a.GetNet());b.Add(v)
 if math.dist(c,chosen)>1e-7:
  t=p.PCB_TRACK(b);t.SetStart(a.GetPosition());t.SetEnd(v.GetPosition());t.SetWidth(p.FromMM(.15));t.SetLayer(p.B_Cu);t.SetNet(a.GetNet());b.Add(t)
 rows.append({'ref':f.GetReference(),'pin':a.GetNumber(),'net':a.GetNetname(),'added':True,'x_mm':chosen[0],'y_mm':chosen[1]})
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
proj=R/'buck_integrated.kicad_pro';x=json.loads(proj.read_text());rules=x.setdefault('board',{}).setdefault('design_settings',{}).setdefault('rules',{});rules.update(min_microvia_diameter=.30,min_microvia_drill=.10);x['board']['design_settings']['rules']=rules;proj.write_text(json.dumps(x,indent=2)+'\n')
(R/'controller_escape_review.json').write_text(json.dumps({'process':'HDI proposal:B-toIn6 laser microvias0.30mm copper/0.10mm drill;filled/capped required; vendor stackup/qualification OPEN','rows':rows,'added':sum(q['added']for q in rows)},indent=2)+'\n');print('Microvia escapes added',sum(q['added']for q in rows),'of',len(rows))
