"""Join actual copper components, rather than one arbitrary pair of endpoints.
Connectivity proposals only: fresh native DRC is mandatory after every pass.
"""
from pathlib import Path
# Reuse the audited geometry/raster and native insertion primitives, not its point search.
exec(compile((Path(__file__).parent/'precision_geometry.py').read_text().split('counter=itertools.count()')[0],str(Path(__file__).parent/'precision_geometry.py'),'exec'))
from collections import deque
b.BuildConnectivity();cn=b.GetConnectivity();counter=itertools.count()
def component(o):
 if isinstance(o,p.ZONE):return{o.m_Uuid.AsString():o}
 out={};queue=[o]
 while queue:
  t=queue.pop();uid=t.m_Uuid.AsString()
  if uid in out:continue
  t=items.get(uid,t);out[uid]=t
  queue.extend(q for q in cn.GetConnectedTracks(t)if q.GetNetCode()==o.GetNetCode())
  queue.extend(q for q in cn.GetConnectedPads(t)if q.GetNetCode()==o.GetNetCode())
 return out

def nodes(comp,n):
 out=set()
 for o in comp.values():
  if isinstance(o,p.ZONE):
   layer=o.GetLayer();l=layers.index(layer);polys=o.GetFilledPolysList(layer)
   bb=o.GetBoundingBox();x1,y1=pt(bb.GetPosition());x2,y2=p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())
   for yy in range(math.ceil(y1),math.floor(y2)+1):
    for xx in range(math.ceil(x1),math.floor(x2)+1):
     if polys.Contains(xy(xx,yy)) and free(l,*grid((xx,yy)),n):out.add((*grid((xx,yy)),l))
   continue
  ls=objlayers(o)
  if isinstance(o,p.PAD):
   bb=o.GetBoundingBox();points=[pt(o.GetPosition())]
   for yy in range(math.ceil(p.ToMM(bb.GetY())/S),math.floor(p.ToMM(bb.GetBottom())/S)+1):
    for xx in range(math.ceil(p.ToMM(bb.GetX())/S),math.floor(p.ToMM(bb.GetRight())/S)+1):
     v=xy(xx*S,yy*S)
     if o.HitTest(v):points.append((xx*S,yy*S))
  elif isinstance(o,p.PCB_VIA):points=[pt(o.GetPosition())]
  elif isinstance(o,p.PCB_ARC):points=[pt(o.GetStart()),pt(o.GetEnd())]
  else:
   a,z=pt(o.GetStart()),pt(o.GetEnd());steps=max(1,math.ceil(math.dist(a,z)/S));points=[(a[0]+(z[0]-a[0])*j/steps,a[1]+(z[1]-a[1])*j/steps)for j in range(steps+1)]
  for q in points:
   x,y=grid(q)
   for l in ls:
    if free(l,x,y,n):out.add((x,y,l))
 return out

def search(starts,goals,n):
 assert starts and goals,'No accessible component copper'
 # Search outward from the smaller component; goals represent its complete physical peer.
 if len(starts)>len(goals):starts,goals=goals,starts
 xmin=min(q[0]for q in goals);xmax=max(q[0]for q in goals);ymin=min(q[1]for q in goals);ymax=max(q[1]for q in goals);gl={q[2]for q in goals}
 def h(u):
  dx=max(xmin-u[0],0,u[0]-xmax);dy=max(ymin-u[1],0,u[1]-ymax)
  return max(dx,dy)+.414214*min(dx,dy)+(0 if u[2]in gl else 24)
 q=[];ds={u:0 for u in starts};prev={};closed=set()
 for u in starts:heapq.heappush(q,(h(u),next(counter),u))
 while q:
  _,_,u=heapq.heappop(q)
  if u in closed:continue
  closed.add(u)
  if u in goals:
   out=[u]
   while u in prev:u=prev[u];out.append(u)
   return list(reversed(out)),len(closed)
  if len(closed)>800000:raise RuntimeError('Component search limit reached')
  x,y,l=u;neighbors=[]
  for dx,dy in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
   xx,yy=x+dx,y+dy
   if not free(l,xx,yy,n):continue
   if dx and dy and(not free(l,x+dx,y,n)or not free(l,x,y+dy,n)):continue
   neighbors.append(((xx,yy,l),1.414214 if dx and dy else 1))
  known=existingvia.get((x,y))
  if known and known[0]==n and l in known[1]:
   for nl in known[1]:
    if nl!=l and free(nl,x,y,n):neighbors.append(((x,y,nl),1))
  elif x%2==0 and y%2==0 and viaok(x,y,n)and all(free(k,x,y,n)for k in range(8)):
   for nl in range(8):
    if nl!=l:neighbors.append(((x,y,nl),30))
  for v,cost in neighbors:
   cost+=ds[u]
   if cost<ds.get(v,1e30):ds[v]=cost;prev[v]=u;heapq.heappush(q,(cost+1.3*h(v),next(counter),v))
 raise RuntimeError('No component path; local copper revision required')
results=[]
items.update({z.m_Uuid.AsString():z for z in b.Zones()})
priority=['GH1','GH2','GL1A','GL1B','GL2A','GL2B','HOL1','HOL2','TG1','TG2','BG1','BG2','LOL1','LOL2','BOOST1','BOOST2']
for rec in sorted(drc['unconnected_items'],key=lambda q:next((i for i,n in enumerate(priority)if '['+n+']'in q['items'][0]['description']),99)):
 a,z=[items[q['uuid']]for q in rec['items'][:2]];net=a.GetNet();n=net.GetNetCode()
 if not __import__('re').fullmatch(r'(TG|GH|HOL|BG|LOL|GL|BOOST)[12][AB]?',net.GetNetname()):continue
 try:
  ca,cz=component(a),component(z)
  if set(ca)&set(cz):continue
  path,visited=search(nodes(ca,n),nodes(cz,n),n);start=last=path[0];direction=None
  for v in path[1:]:
   d=(v[0]-last[0],v[1]-last[1],v[2]-last[2])
   if v[2]!=last[2]:seg(net,world(start),world(last),last[2]);via(net,world(last));start=v;direction=None
   elif d!=direction:seg(net,world(start),world(last),last[2]);start=last;direction=d
   last=v
  seg(net,world(start),world(last),last[2]);results.append({'net':net.GetNetname(),'proposed':True,'visited':visited});print('PROPOSED',net.GetNetname(),visited,flush=True)
 except Exception as ex:results.append({'net':net.GetNetname(),'proposed':False,'error':str(ex)});print('OPEN',net.GetNetname(),str(ex),flush=True)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
(R/'precision_gate_proposals.json').write_text(json.dumps({'native_DRC_required':True,'rows':results},indent=2)+'\n')
