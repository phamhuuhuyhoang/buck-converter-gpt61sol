"""Remove DRC-identified dangling chains while preserving neighboring copper connectivity.
Native DRC with zero additional gaps is mandatory after use; split T junctions first.
"""
from pathlib import Path
import pcbnew as p,json,collections,math
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));d=json.loads((R/'drc.json').read_text());seeds={q['uuid']for v in d['violations']if v['type']=='track_dangling'for q in v['items']};b.BuildConnectivity();cn=b.GetConnectivity();objects={t.m_Uuid.AsString():t for t in b.GetTracks()};objects.update({a.m_Uuid.AsString():a for f in b.GetFootprints()for a in f.Pads()});nets={objects[uid].GetNetCode()for uid in seeds};edges={uid:set()for uid,t in objects.items()if t.GetNetCode()in nets}
for uid in edges:
 t=objects[uid]
 for q in list(cn.GetConnectedTracks(t))+list(cn.GetConnectedPads(t)):
  v=q.m_Uuid.AsString()
  if v!=uid and v in edges:edges[uid].add(v)
for uid in list(edges):
 for v in list(edges[uid]):edges[v].add(uid)
def endpoint_connected(uid,point):
 t=objects[uid];x,y=point.x,point.y
 for v in edges[uid]:
  q=objects[v]
  if isinstance(q,p.PAD):
   if q.GetLayerSet().Contains(t.GetLayer())and q.HitTest(point):return True
  elif isinstance(q,p.PCB_VIA):
   if q.GetLayerSet().Contains(t.GetLayer())and math.hypot(q.GetPosition().x-x,q.GetPosition().y-y)<=q.GetWidth(t.GetLayer())/2:return True
  elif q.GetLayer()==t.GetLayer():
   a,z=q.GetStart(),q.GetEnd();dx,dy=z.x-a.x,z.y-a.y;den=dx*dx+dy*dy;k=max(0,min(1,((x-a.x)*dx+(y-a.y)*dy)/den))if den else 0
   if math.hypot(x-a.x-k*dx,y-a.y-k*dy)<=2:return True
 return False

def preserves_connections(uid):
 ns=set(edges[uid])
 if len(ns)<2:return True
 reached={next(iter(ns))};queue=list(reached)
 while queue:
  v=queue.pop()
  for w in edges[v]:
   if w!=uid and w not in reached:reached.add(w);queue.append(w)
 return ns<=reached
queue=collections.deque(seeds);removed=[];seen=set()
while queue:
 uid=queue.popleft()
 if uid in seen:continue
 t=objects[uid]
 if isinstance(t,(p.PCB_VIA,p.PAD,p.PCB_ARC)) or t.IsLocked():continue
 if endpoint_connected(uid,t.GetStart())and endpoint_connected(uid,t.GetEnd()):continue
 if not preserves_connections(uid):continue
 seen.add(uid);removed.append({'uuid':uid,'net':t.GetNetname()})
 for v in list(edges[uid]):edges[v].discard(uid);queue.append(v)
 edges[uid].clear()
for r in removed:b.Remove(objects[r['uuid']])
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R/'leaf_chain_cleanup.json').write_text(json.dumps({'removed':removed,'preserved_neighbor_connectivity_and_pad_via_anchors':True,'native_DRC_required':True},indent=2)+'\n');print('Removed leaf segments',len(removed))
