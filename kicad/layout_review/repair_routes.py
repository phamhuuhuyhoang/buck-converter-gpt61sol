"""Local obstacle-aware completion of actual KiCad unconnected-item pairs.
Uses all eight copper layers; geometric proposals require fresh nativeDRC, never a signoff.
"""
from pathlib import Path
from array import array
import pcbnew as p,json,math,heapq,itertools,sys
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));drc=json.loads((R/'drc.json').read_text())
S=.05;W=4001;H=2801;N=W*H;layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.In5_Cu,p.In6_Cu,p.B_Cu];occ=[array('h',[0])*N for _ in layers];vocc=array('h',[0])*N;clear=.23;tw=.15
nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()};items={};existingvia={}
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def pt(v):return p.ToMM(v.x),p.ToMM(v.y)
def grid(a):return round(a[0]/S),round(a[1]/S)
def world(g):return g[0]*S,g[1]*S
def stamp(A,i,n):
 old=A[i]
 if old==0 or old==n:A[i]=n
 else:A[i]=-1
def box(A,x1,y1,x2,y2,n):
 for y in range(max(0,math.ceil(y1/S)),min(H-1,math.floor(y2/S))+1):
  for x in range(max(0,math.ceil(x1/S)),min(W-1,math.floor(x2/S))+1):stamp(A,y*W+x,n)
def disk(A,a,r,n):
 x,y=a
 for gy in range(max(0,math.ceil((y-r)/S)),min(H-1,math.floor((y+r)/S))+1):
  dx=math.sqrt(max(0,r*r-(gy*S-y)**2));box(A,x-dx,gy*S-.00001,x+dx,gy*S+.00001,n)
def line(A,a,z,r,n):
 steps=max(1,math.ceil(math.dist(a,z)/(S*.8)))
 for i in range(steps+1):disk(A,(a[0]+(z[0]-a[0])*i/steps,a[1]+(z[1]-a[1])*i/steps),r,n)
for f in b.GetFootprints():
 for a in f.Pads():
  items[a.m_Uuid.AsString()]=a
  if not any(a.GetLayerSet().Contains(l)for l in layers):continue
  n=a.GetNetCode()or -1;bb=a.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=x1+p.ToMM(bb.GetWidth()),y1+p.ToMM(bb.GetHeight());c=pt(a.GetPosition());circle=a.GetShape()==p.PAD_SHAPE_CIRCLE
  for i,l in enumerate(layers):
   if not a.GetLayerSet().Contains(l):continue
   if circle:disk(occ[i],c,(x2-x1)/2+clear+tw/2,n)
   else:box(occ[i],x1-clear-tw/2,y1-clear-tw/2,x2+clear+tw/2,y2+clear+tw/2,n)
  if a.GetAttribute()==p.PAD_ATTRIB_SMD:box(vocc,x1-.5,y1-.5,x2+.5,y2+.5,-1)
  else:
   disk(vocc,c,max(x2-x1,y2-y1)/2+.5,n);dr=p.ToMM(a.GetDrillSize().x)/2
   if dr:disk(vocc,c,dr+.4,-1)
for t in b.GetTracks():
 items[t.m_Uuid.AsString()]=t;n=t.GetNetCode()or -1
 if isinstance(t,p.PCB_VIA):
  a=pt(t.GetPosition());r=p.ToMM(t.GetWidth(p.F_Cu))/2;existingvia[grid(a)]=(n,{i for i,l in enumerate(layers)if t.GetLayerSet().Contains(l)})
  for i,A in enumerate(occ):
   if t.GetLayerSet().Contains(layers[i]):disk(A,a,r+clear+tw/2,n)
  disk(vocc,a,r+.5,n);disk(vocc,a,p.ToMM(t.GetDrill())/2+.4,-1)
 elif isinstance(t,p.PCB_ARC):
  bb=t.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom());box(occ[layers.index(t.GetLayer())],x1-clear-tw/2,y1-clear-tw/2,x2+clear+tw/2,y2+clear+tw/2,n);box(vocc,x1-.5,y1-.5,x2+.5,y2+.5,n)
 else:
  a,z=pt(t.GetStart()),pt(t.GetEnd());r=p.ToMM(t.GetWidth())/2
  if t.GetLayer()in layers:line(occ[layers.index(t.GetLayer())],a,z,r+clear+tw/2,n)
  line(vocc,a,z,r+.5,n)
# Native fill clears signal routing; power-island continuity must be verified afterward.
for z in b.Zones():
 if True:continue # Native zone fill handles signal clearances; collector continuity remains a qualification hold.
 n=z.GetNetCode();bb=z.GetBoundingBox();box(occ[0],p.ToMM(bb.GetX())-.3,p.ToMM(bb.GetY())-.3,p.ToMM(bb.GetRight())+.3,p.ToMM(bb.GetBottom())+.3,n)
def free(l,x,y,n):return 6<x<W-6 and 6<y<H-6 and occ[l][y*W+x]in [0,n]
def viaok(x,y,n):return 6<x<W-6 and 6<y<H-6 and ((existingvia.get((x,y))or(0,set()))[0]==n or vocc[y*W+x]in [0,n])
def objlayers(o):
 if isinstance(o,p.PAD):return[i for i,l in enumerate(layers)if o.GetLayerSet().Contains(l)]
 if isinstance(o,p.PCB_VIA):return[i for i,l in enumerate(layers)if o.GetLayerSet().Contains(l)]
 return[layers.index(o.GetLayer())]if o.GetLayer()in layers else[]
def seg(net,a,z,l):
 if math.dist(a,z)<1e-6:return
 t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(p.FromMM(tw));t.SetLayer(layers[l]);t.SetNet(net);b.Add(t);line(occ[l],a,z,tw/2+clear,net.GetNetCode());line(vocc,a,z,tw/2+.5,net.GetNetCode())
def via(net,a):
 g=grid(a);n=net.GetNetCode()
 if (existingvia.get(g)or(0,set()))[0]==n:return
 v=p.PCB_VIA(b);v.SetPosition(xy(*a));v.SetWidth(p.FromMM(.6));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v);existingvia[g]=(n,set(range(len(layers))))
 for A in occ:disk(A,a,.3+clear+tw/2,n)
 disk(vocc,a,.8,n);disk(vocc,a,.55,-1)
counter=itertools.count()
def route(a,aa,z,zz,n):
 start=grid(a);target=grid(z);q=[];ds={};prev={};closed=set()
 if not any(free(l,*target,n)for l in zz):raise RuntimeError('Target blocked in conservative raster')
 def heur(x,y,l):
  dx=abs(x-target[0]);dy=abs(y-target[1]);return max(dx,dy)+.414214*min(dx,dy)+(0 if l in zz else 24)
 for l in aa:
  if not free(l,*start,n):continue
  u=(*start,l);ds[u]=0;heapq.heappush(q,(heur(*u),next(counter),u))
 while q:
  _,_,u=heapq.heappop(q)
  if u in closed:continue
  closed.add(u)
  if u[:2]==target and u[2]in zz and free(u[2],*target,n):
   out=[u]
   while u in prev:u=prev[u];out.append(u)
   return list(reversed(out))
  if len(closed)>1000000:raise RuntimeError('Search limit reached')
  x,y,l=u
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
   xx,yy=x+dx,y+dy
   if not free(l,xx,yy,n):continue
   if dx and dy and(not free(l,x+dx,y,n)or not free(l,x,y+dy,n)):continue
   v=(xx,yy,l);cost=ds[u]+(1.414214 if dx and dy else 1)
   if cost<ds.get(v,1e30):ds[v]=cost;prev[v]=u;heapq.heappush(q,(cost+1.5*heur(*v),next(counter),v))
  if x%2==0 and y%2==0 and viaok(x,y,n):
   for nl in range(len(layers)):
    if nl==l or not free(nl,x,y,n):continue
    known=existingvia.get((x,y))
    if known and(known[0]!=n or l not in known[1]or nl not in known[1]):continue
    v=(x,y,nl);cost=ds[u]+30
    if cost<ds.get(v,1e30):ds[v]=cost;prev[v]=u;heapq.heappush(q,(cost+1.5*heur(*v),next(counter),v))
 raise RuntimeError('No geometric path')
b.BuildConnectivity();connectivity=b.GetConnectivity()
def component_escape(o,point,ls):
 seen=set();queue=[o];choices=[]
 while queue and len(seen)<4000:
  item=queue.pop();uid=item.m_Uuid.AsString()
  if uid in seen:continue
  seen.add(uid)
  for t in connectivity.GetConnectedTracks(item):
   if t.GetNetCode()!=o.GetNetCode():continue
   queue.append(t)
   if isinstance(t,p.PCB_VIA):
    q=pt(t.GetPosition());allowed=[l for l in objlayers(t)if free(l,*grid(q),o.GetNetCode())]
    if allowed:choices.append((len(allowed),-math.dist(q,point),q,allowed))
  for pad in connectivity.GetConnectedPads(item):
   if pad.GetNetCode()==o.GetNetCode():queue.append(pad)
 if choices:
  best=max(choices,key=lambda q:q[:2]);return best[2],best[3]
 return point,ls
results=[]
for j,record in enumerate(drc.get('unconnected_items',[])):
 try:
  one,two=record['items'][:2];a,z=items[one['uuid']],items[two['uuid']];net=a.GetNet();assert net.GetNetCode()==z.GetNetCode();aa,zz=objlayers(a),objlayers(z);assert aa and zz
  ap=(one['pos']['x'],one['pos']['y']);zp=(two['pos']['x'],two['pos']['y'])
  # Start on a physically touching same-net escape via, rather than trapping
  # a fine-pitch SMD pad in the conservative track-clearance raster.
  def escape(o,point,ls):
   if isinstance(o,p.PCB_TRACK)and not isinstance(o,p.PCB_VIA):
    a0,z0=pt(o.GetStart()),pt(o.GetEnd())
    for f in b.GetFootprints():
     if f.GetReference()not in ['U1','U2','U3']:continue
     for pad in f.Pads():
      if pad.GetNetCode()!=o.GetNetCode()or not(pad.HitTest(o.GetStart())or pad.HitTest(o.GetEnd())):continue
      for t in b.GetTracks():
       if isinstance(t,p.PCB_VIA)and t.GetNetCode()==o.GetNetCode()and pad.HitTest(t.GetPosition())and any(free(l,*grid(pt(t.GetPosition())),o.GetNetCode())for l in objlayers(t)):return pt(t.GetPosition()),objlayers(t)
    for t in b.GetTracks():
     if not isinstance(t,p.PCB_VIA)or t.GetNetCode()!=o.GetNetCode():continue
     q=pt(t.GetPosition());vx,vy=z0[0]-a0[0],z0[1]-a0[1];den=vx*vx+vy*vy;k=max(0,min(1,((q[0]-a0[0])*vx+(q[1]-a0[1])*vy)/den))if den else 0
     if math.dist(q,(a0[0]+k*vx,a0[1]+k*vy))<p.ToMM(o.GetWidth())/2+p.ToMM(t.GetWidth(p.F_Cu))/2 and any(free(l,*grid(q),o.GetNetCode())for l in objlayers(t)):return q,objlayers(t)
    steps=max(1,math.ceil(math.dist(a0,z0)/S));options=[]
    for j in range(steps+1):
     q=(a0[0]+(z0[0]-a0[0])*j/steps,a0[1]+(z0[1]-a0[1])*j/steps)
     if free(ls[0],*grid(q),o.GetNetCode()):options.append(q)
    if options:return min(options,key=lambda q:math.dist(q,point)),ls
   if not isinstance(o,p.PAD):return point,ls
   for t in b.GetTracks():
    if isinstance(t,p.PCB_VIA)and t.GetNetCode()==o.GetNetCode()and o.HitTest(t.GetPosition()):return pt(t.GetPosition()),objlayers(t)
   return point,ls
  ap,aa=escape(a,ap,aa);zp,zz=escape(z,zp,zz)
  ap,aa=component_escape(a,ap,aa);zp,zz=component_escape(z,zp,zz)
  path=route(ap,aa,zp,zz,net.GetNetCode())
  seg(net,ap,world(path[0]),path[0][2]);start=last=path[0];direction=None
  for v in path[1:]:
   d=(v[0]-last[0],v[1]-last[1],v[2]-last[2])
   if v[2]!=last[2]:seg(net,world(start),world(last),last[2]);via(net,world(last));start=v;direction=None
   elif d!=direction:seg(net,world(start),world(last),last[2]);start=last;direction=d
   last=v
  seg(net,world(start),world(last),last[2]);seg(net,world(last),zp,last[2]);results.append({'net':net.GetNetname(),'routed':True})
  print('Completed',j+1,net.GetNetname(),flush=True)
 except Exception as ex:results.append({'routed':False,'error':str(ex),'items':[q['description']for q in record['items']]});print('Needs review',j+1,str(ex),flush=True)
 if j%5==4:p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R/'repair_routes_latest.json').write_text(json.dumps({'scope':'Obstacle-aware proposals; nativeDRC required','count':len(results),'completed':sum(q['routed']for q in results),'rows':results},indent=2)+'\n')
print('Repair pass completed',sum(q['routed']for q in results),'of',len(results),flush=True)
