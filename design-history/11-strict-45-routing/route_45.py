"""Clearance-checked octilinear rerouting, preserving pads, vias and tap anchors.
All output track segments are horizontal/vertical/diagonal. Native DRC and
Kelvin/power checks are required; this script cannot issue an electrical release.
"""
import pcbnew as p
import argparse,collections,heapq,itertools,json,math,hashlib
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('board',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--search',action='store_true');ap.add_argument('--helpers-only',action='store_true');a=ap.parse_args();b=p.LoadBoard(str(a.board));a.output.mkdir(parents=True,exist_ok=True)
def uid(t):return t.m_Uuid.AsString()
def pt(v):return (v.x,v.y)
def vxy(v):return p.VECTOR2I(*v)
def mm(v):return [p.ToMM(x) for x in v]
def distance(a,c):return math.hypot(a[0]-c[0],a[1]-c[1])
def octile(a,c):
 x,y=abs(a[0]-c[0]),abs(a[1]-c[1]);return max(x,y)+(math.sqrt(2)-1)*min(x,y)
def off(t):
 if isinstance(t,p.PCB_ARC):return True
 x,y=abs(t.GetStart().x-t.GetEnd().x),abs(t.GetStart().y-t.GetEnd().y);return min(x,y)>0 and abs(x-y)>0
tracks=list(b.GetTracks());pads=[v for f in b.GetFootprints() for v in f.Pads()];objects=tracks+pads;grid=collections.defaultdict(set);byid={};removed=set();retained=[];shapes={};cell=1000000
def cells(o,extra=0):
 bb=o.GetBoundingBox();return [(x,y) for x in range((bb.GetX()-extra)//cell,(bb.GetRight()+extra)//cell+1) for y in range((bb.GetY()-extra)//cell,(bb.GetBottom()+extra)//cell+1)]
def insert(o):
 k=uid(o);byid[k]=o
 for q in cells(o):grid[q].add(k)
for o in objects:insert(o)
scratch=p.PCB_TRACK(b)
def nearby(o):
 ids=set()
 for c in cells(o,260000):ids.update(grid[c])
 return [byid[k] for k in ids if k not in removed]
def free_segment(v,w,example):
 if v==w:return True
 scratch.SetStart(vxy(v));scratch.SetEnd(vxy(w));scratch.SetWidth(example.GetWidth());scratch.SetLayer(example.GetLayer());l=example.GetLayer();shape=scratch.GetEffectiveShape(l)
 for o in nearby(scratch):
  if o.GetNetCode()==example.GetNetCode() or not o.IsOnLayer(l):continue
  k=(uid(o),l)
  if k not in shapes:shapes[k]=o.GetEffectiveShape(l)
  clearance=249999 if isinstance(o,p.PAD) and o.GetAttribute()==p.PAD_ATTRIB_NPTH else 149999
  if shape.Collide(shapes[k],clearance):return False
 return True
def clean(path):
 out=[]
 for v in path:
  if out and v==out[-1]:continue
  if len(out)>1:
   u,z=out[-2:];dx,dy=z[0]-u[0],z[1]-u[1];ex,ey=v[0]-z[0],v[1]-z[1]
   if dx*ey==dy*ex and dx*ex+dy*ey>0:out.pop()
  out.append(v)
 return out
def basic(v,w):
 dx,dy=w[0]-v[0],w[1]-v[1];sx=1 if dx>=0 else -1;sy=1 if dy>=0 else -1;xx,yy=abs(dx),abs(dy);d=min(xx,yy)
 yield clean([v,(v[0]+sx*d,v[1]+sy*d),w]);yield clean([v,(w[0]-sx*d,w[1]-sy*d),w])
 for f in [.25,.5,.75]:
  r=round(d*f)
  yield clean([v,(v[0]+sx*r,v[1]+sy*r),(w[0]-sx*(d-r),w[1]-sy*(d-r)),w])
  z=round(abs(xx-yy)*f)
  if xx>=yy:yield clean([v,(v[0]+sx*z,v[1]),(w[0]-sx*(xx-yy-z),w[1]),w])
  else:yield clean([v,(v[0],v[1]+sy*z),(w[0],w[1]-sy*(yy-xx-z)),w])
 # Orthogonal alternatives remain octilinear, useful at tight pad escapes.
 yield clean([v,(v[0],w[1]),w]);yield clean([v,(w[0],v[1]),w])
def valid(path,t):return all(free_segment(v,w,t) for v,w in zip(path,path[1:]))
def direct(v,w,t):
 paths=sorted(basic(v,w),key=lambda q:(sum(distance(x,y) for x,y in zip(q,q[1:])),len(q)))
 return next((q for q in paths if valid(q,t)),None)
def astar(v,w,t,step,margin,limit=35000):
 # Global lattice plus exact octilinear endpoint links; no off-angle snap stubs.
 lo=(min(v[0],w[0])-margin,min(v[1],w[1])-margin);hi=(max(v[0],w[0])+margin,max(v[1],w[1])+margin)
 def anchor(q):
  gx,gy=round(q[0]/step),round(q[1]/step)
  for x in range(gx-2,gx+3):
   for y in range(gy-2,gy+3):
    z=(x*step,y*step);r=direct(q,z,t)
    if r:yield z,r
 starts=list(anchor(v));goals={q:route[::-1] for q,route in anchor(w)}
 if not starts or not goals:return None
 best={};prev={};roots={};heap=[];count=itertools.count();cache={}
 for q,path in starts:
  cost=sum(distance(x,y) for x,y in zip(path,path[1:]));best[q]=cost;roots[q]=path;heapq.heappush(heap,(cost+octile(q,w),next(count),cost,q))
 dirs=[(x,y) for x in [-1,0,1] for y in [-1,0,1] if x or y];expanded=0
 while heap and expanded<limit:
  _,_,cost,q=heapq.heappop(heap)
  if cost!=best.get(q):continue
  expanded+=1
  if q in goals:
   seq=[q];cur=q
   while cur in prev:cur=prev[cur];seq.append(cur)
   seq.reverse();return clean(roots[cur][:-1]+seq+goals[q][1:])
  for dx,dy in dirs:
   z=(q[0]+dx*step,q[1]+dy*step)
   if not(lo[0]<=z[0]<=hi[0] and lo[1]<=z[1]<=hi[1]):continue
   nc=cost+step*math.hypot(dx,dy)
   if nc>=best.get(z,math.inf):continue
   key=tuple(sorted([q,z]))
   if key not in cache:cache[key]=free_segment(q,z,t)
   if not cache[key]:continue
   best[z]=nc;prev[z]=q;heapq.heappush(heap,(nc+octile(z,w),next(count),nc,z))
 return None

if not a.helpers_only:
 # Preserve physically contacted intermediate pads/vias and track taps before edits.
 b.BuildConnectivity();cn=b.GetConnectivity();work=[t for t in tracks if not isinstance(t,p.PCB_VIA) and off(t)];anchors={}
 for t in work:
  v,w=pt(t.GetStart()),pt(t.GetEnd());dx,dy=w[0]-v[0],w[1]-v[1];den=dx*dx+dy*dy;vals=[]
  if den and not isinstance(t,p.PCB_ARC):
   for o in list(cn.GetConnectedTracks(t))+list(cn.GetConnectedPads(t)):
    if uid(o)==uid(t):continue
    candidates=[pt(o.GetPosition())] if isinstance(o,(p.PAD,p.PCB_VIA)) else [pt(o.GetStart()),pt(o.GetEnd())] if o.GetLayer()==t.GetLayer() else []
    for q in candidates:
     u=((q[0]-v[0])*dx+(q[1]-v[1])*dy)/den;proj=(v[0]+u*dx,v[1]+u*dy)
     if .001<u<.999 and min(distance(q,v),distance(q,w))>150000 and distance(q,proj)<=t.GetWidth()/2+2:vals.append((u,q))
  anchors[uid(t)]=[v]+[q for _,q in sorted(set(vals))]+[w]

 changes=[];failed=[]
 for index,t in enumerate(sorted(work,key=lambda x:(not x.IsLocked(),-x.GetLength()))):
  points=anchors[uid(t)];route=[];bad=False
  for v,w in zip(points,points[1:]):
   path=direct(v,w,t)
   if path is None and a.search:
    for step,margin in [(50000,500000),(25000,500000),(50000,1500000),(25000,1500000),(100000,3000000)]:
     path=astar(v,w,t,step,margin)
     if path is not None:break
   if path is None:bad=True;break
   route.extend(path if not route else path[1:])
  if bad:
   failed.append({'uuid':uid(t),'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer()),'start_mm':mm(pt(t.GetStart())),'end_mm':mm(pt(t.GetEnd())),'width_mm':p.ToMM(t.GetWidth()),'locked':t.IsLocked()});continue
  # Keep all intermediate tap anchors; merge only inside each routed span.
  old={'uuid':uid(t),'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer()),'start_mm':mm(pt(t.GetStart())),'end_mm':mm(pt(t.GetEnd())),'width_mm':p.ToMM(t.GetWidth()),'locked':t.IsLocked(),'was_arc':isinstance(t,p.PCB_ARC)};new=[]
  for v,w in zip(route,route[1:]):
   if v==w:continue
   n=p.PCB_TRACK(b);n.SetStart(vxy(v));n.SetEnd(vxy(w));n.SetLayer(t.GetLayer());n.SetWidth(t.GetWidth());n.SetNetCode(t.GetNetCode());n.SetLocked(t.IsLocked());b.Add(n);insert(n);new.append(uid(n))
  retained.append(t);removed.add(uid(t));b.Remove(t);changes.append({'old':old,'new_uuids':new,'polyline_mm':[mm(v) for v in route]})
  if (index+1)%100==0:print('Processed',index+1,'/',len(work),'failed',len(failed),flush=True)
 for z in b.Zones():z.CacheBoundingBox();z.UnFill()
 b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(a.board),b)
 out={'board':str(a.board),'board_sha256':hashlib.sha256(a.board.read_bytes()).hexdigest(),'rerouted_tracks':len(changes),'failed_tracks':failed,'changes':changes,'locked_measurement_endpoints_preserved':True,'native_DRC_Kelvin_and_power_validation_required':True}
 (a.output/'route_45.json').write_text(json.dumps(out,indent=2)+'\n');print('Rerouted',len(changes),'failed',len(failed))
