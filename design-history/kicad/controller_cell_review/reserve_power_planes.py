"""Move complete inner-layer signal chains onto In3/In4/In6 and cleared B.Cu corridors, reserving In1/In5 ground and In2 VIN.
All vias are through; chain continuity is retained. Exact segment clearance graph, then native DRC.
No routing geometry is shrunk and no DRC exclusion is introduced.
"""
from pathlib import Path
import pcbnew as p,math,json,collections
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));targets=[p.In3_Cu,p.In4_Cu,p.In6_Cu,p.B_Cu];inner=[p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.In5_Cu,p.In6_Cu];tracks=[t for t in b.GetTracks()if not isinstance(t,p.PCB_VIA)and t.GetLayer()in inner and t.GetNetname()not in ['PGND','VIN_PROTECTED']]
def pt(v):return(p.ToMM(v.x),p.ToMM(v.y))
def pointseg(q,a,z):
 dx,dy=z[0]-a[0],z[1]-a[1];den=dx*dx+dy*dy;t=max(0,min(1,((q[0]-a[0])*dx+(q[1]-a[1])*dy)/den))if den else 0;return math.hypot(q[0]-a[0]-t*dx,q[1]-a[1]-t*dy)
def cross(a,z,q):return(z[0]-a[0])*(q[1]-a[1])-(z[1]-a[1])*(q[0]-a[0])
def dist(a,z,c,e):
 if cross(a,z,c)*cross(a,z,e)<=0 and cross(c,e,a)*cross(c,e,z)<=0 and max(min(a[0],z[0]),min(c[0],e[0]))<=min(max(a[0],z[0]),max(c[0],e[0]))+1e-9 and max(min(a[1],z[1]),min(c[1],e[1]))<=min(max(a[1],z[1]),max(c[1],e[1]))+1e-9:return 0
 return min(pointseg(a,c,e),pointseg(z,c,e),pointseg(c,a,z),pointseg(e,a,z))
geom=[(pt(t.GetStart()),pt(t.GetEnd()),p.ToMM(t.GetWidth()))for t in tracks];parent=list(range(len(tracks)))
def root(i):
 while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
 return i
for i,t in enumerate(tracks):
 for j in range(i):
  q=tracks[j]
  if t.GetNetCode()!=q.GetNetCode()or t.GetLayer()!=q.GetLayer():continue
  a,z,w=geom[i];c,e,v=geom[j]
  if dist(a,z,c,e)<=(w+v)/2+1e-6:parent[root(i)]=root(j)
groups=collections.defaultdict(list)
for i in range(len(tracks)):groups[root(i)].append(i)
groups=list(groups.values());adj={i:set()for i in range(len(groups))}
for i,gg in enumerate(groups):
 for j,hh in enumerate(groups[:i]):
  if tracks[gg[0]].GetNetCode()==tracks[hh[0]].GetNetCode():continue
  conflict=False
  for u in gg:
   a,z,w=geom[u]
   for v in hh:
    c,e,ww=geom[v]
    if dist(a,z,c,e)<(w+ww)/2+.150001:conflict=True;break
   if conflict:break
  if conflict:adj[i].add(j);adj[j].add(i)
# A chain may also use B.Cu when it clears every existing back-side pad and trace.
backpads=[a for f in b.GetFootprints()for a in f.Pads()if a.GetNumber()and a.GetLayerSet().Contains(p.B_Cu)]
backtracks=[t for t in b.GetTracks()if not isinstance(t,p.PCB_VIA)and t.GetLayer()==p.B_Cu]
canback={}
for g,gg in enumerate(groups):
 net=tracks[gg[0]].GetNetCode();ok=True
 for u in gg:
  a,z,w=geom[u]
  for t in backtracks:
   if t.GetNetCode()!=net and dist(a,z,pt(t.GetStart()),pt(t.GetEnd()))<(w+p.ToMM(t.GetWidth()))/2+.150001:ok=False;break
  if not ok:break
  for pad in backpads:
   if pad.GetNetCode()==net:continue
   bb=pad.GetBoundingBox();x1,x2=p.ToMM(bb.GetX()),p.ToMM(bb.GetRight());y1,y2=p.ToMM(bb.GetY()),p.ToMM(bb.GetBottom());corners=[(x1,y1),(x2,y1),(x2,y2),(x1,y2)]
   inside=any(x1<=q[0]<=x2 and y1<=q[1]<=y2 for q in [a,z]);dd=0 if inside else min(dist(a,z,c,e)for c,e in zip(corners,corners[1:]+corners[:1]))
   if dd<w/2+.150001:ok=False;break
  if not ok:break
 canback[g]=ok
colors={}
def color():
 if len(colors)==len(groups):return True
 v=max((i for i in adj if i not in colors),key=lambda i:(len({colors[j]for j in adj[i]if j in colors}),len(adj[i])))
 forbidden={colors[j]for j in adj[v]if j in colors}
 for c in range(4):
  if c==3 and not canback[v]:continue
  if c in forbidden:continue
  colors[v]=c
  if color():return True
  del colors[v]
 return False
assert color(),'No legal reserved-plane assignment; reroute required. Board was not modified.'
changes=[]
for g,indices in enumerate(groups):
 for i in indices:
  t=tracks[i];old=t.GetLayer();new=targets[colors[g]]
  if old==new:continue
  changes.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'from':b.GetLayerName(old),'to':b.GetLayerName(new),'chain':g});t.SetLayer(new)
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA):continue
 assert not(t.GetLayer()in[p.In1_Cu,p.In5_Cu]and t.GetNetname()!='PGND')
 assert not(t.GetLayer()==p.In2_Cu and t.GetNetname()!='VIN_PROTECTED')
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
(R.parents[2]/'design-history/09-controller-cell-rework/results/plane_reservation.json').write_text(json.dumps({'signal_chains':len(groups),'conflict_edges':sum(map(len,adj.values()))//2,'signal_layers':['In3.Cu','In4.Cu','In6.Cu','B.Cu where pad/track clearance permits'],'reserved_planes':['In1.Cu PGND','In2.Cu VIN_PROTECTED','In5.Cu PGND'],'changes':changes,'native_DRC_required':True},indent=2)+'\n');print('Reserved power planes; reassigned',len(changes),'segments in',len(groups),'continuous signal chains')
