"""Conservative, clearance-aware chain simplification and routing-quality audit.

Run with KiCad's bundled Python. All dimensions are mm. This is an engineering
review policy, not a fabricator rule or electrical/parasitic qualification.
Native DRC and filled-plane continuity checks MUST follow --apply.
"""
import argparse, collections, hashlib, json, math,sys
from pathlib import Path
import pcbnew as p

ap=argparse.ArgumentParser();ap.add_argument('board',type=Path);ap.add_argument('output',type=Path)
ap.add_argument('--apply',action='store_true');ap.add_argument('--deviation',type=float,default=.5)
ap.add_argument('--check',action='store_true',help='Fail on a legal shortcut or acute two-track junction outside a same-net land')
args=ap.parse_args();b=p.LoadBoard(str(args.board));args.output.mkdir(parents=True,exist_ok=True)
def uid(t):return t.m_Uuid.AsString()
def pt(v):return (v.x,v.y)
def mm(v):return [p.ToMM(x) for x in v]
def length(a,c):return math.hypot(c[0]-a[0],c[1]-a[1])
def dist(v,a,c):
 d=(c[0]-a[0],c[1]-a[1]);ll=d[0]**2+d[1]**2
 u=max(0,min(1,((v[0]-a[0])*d[0]+(v[1]-a[1])*d[1])/ll)) if ll else 0
 return length(v,(a[0]+u*d[0],a[1]+u*d[1]))
def shape(t,layer):return t.GetEffectiveShape(layer)
tracks=list(b.GetTracks());pads=[a for f in b.GetFootprints() for a in f.Pads()]
layers=list(b.GetEnabledLayers().CuStack());objects=tracks+pads
grid=collections.defaultdict(set);byid={uid(o):o for o in objects};removed=set();retained=[]
cell=p.FromMM(2)
def cells(o,extra=0):
 bb=o.GetBoundingBox();return [(x,y) for x in range((bb.GetX()-extra)//cell,(bb.GetRight()+extra)//cell+1) for y in range((bb.GetY()-extra)//cell,(bb.GetBottom()+extra)//cell+1)]
def insert(o):
 byid[uid(o)]=o
 for k in cells(o):grid[k].add(uid(o))
for o in objects:insert(o)
def nearby(t,extra=.26):
 ids=set()
 for k in cells(t,p.FromMM(extra)):ids.update(grid[k])
 return [byid[k] for k in ids if k not in removed]
def make(a,c,example):
 t=p.PCB_TRACK(b);t.SetStart(p.VECTOR2I(*a));t.SetEnd(p.VECTOR2I(*c));t.SetWidth(example.GetWidth());t.SetLayer(example.GetLayer());t.SetNetCode(example.GetNetCode());return t
def contacts(ts,exclude):
 out=set()
 for t in ts:
  l=t.GetLayer();s=shape(t,l)
  for o in nearby(t,0):
   if uid(o) in exclude or o.GetNetCode()!=t.GetNetCode() or not o.IsOnLayer(l):continue
   if s.Collide(shape(o,l),0):out.add(uid(o))
 return out
def blockers(t,exclude):
 l=t.GetLayer();s=shape(t,l);out=[]
 for o in nearby(t):
  if uid(o) in exclude or not o.IsOnLayer(l) or o.GetNetCode()==t.GetNetCode():continue
  clear=.250001 if isinstance(o,p.PAD) and o.GetAttribute()==p.PAD_ATTRIB_NPTH else .150001
  if s.Collide(shape(o,l),p.FromMM(clear)):out.append(uid(o))
 return out
def record(t):
 return {'uuid':uid(t),'net':t.GetNetname(),'layer':b.GetLayerName(t.GetLayer()),'start_mm':mm(pt(t.GetStart())),'end_mm':mm(pt(t.GetEnd())),'width_mm':p.ToMM(t.GetWidth())}
locked=[record(t) for t in tracks if t.IsLocked() and not isinstance(t,p.PCB_VIA)]
vias=[(uid(t),t.GetNetCode(),pt(t.GetPosition()),t.GetWidth(p.F_Cu),t.GetDrill(),t.GetViaType()) for t in tracks if isinstance(t,p.PCB_VIA)]

# Exact endpoint graph. A chain ends at a branch, width transition, arc, locked
# segment, or the nearest connected vertex to a pad/via. No copper land moves.
straight=[t for t in tracks if not isinstance(t,(p.PCB_VIA,p.PCB_ARC))]
graph=collections.defaultdict(list)
for t in straight:
 for v in [t.GetStart(),t.GetEnd()]:graph[(t.GetNetCode(),t.GetLayer(),pt(v))].append(t)
anchors=set()
for k,ts in graph.items():
 if len(ts)!=2 or ts[0].GetWidth()!=ts[1].GetWidth() or any(t.IsLocked() for t in ts):anchors.add(k)
for o in pads+[t for t in tracks if isinstance(t,p.PCB_VIA)]:
 net=o.GetNetCode();center=pt(o.GetPosition())
 for l in layers:
  if not o.IsOnLayer(l):continue
  candidates=[]
  for x,y in cells(o,p.FromMM(1)):
   for key in grid[(x,y)]:
    t=byid[key]
    if not isinstance(t,p.PCB_TRACK) or isinstance(t,(p.PCB_VIA,p.PCB_ARC)) or t.GetNetCode()!=net or t.GetLayer()!=l:continue
    if shape(t,l).Collide(shape(o,l),0):
     candidates.extend((length(center,v),(net,l,v)) for v in [pt(t.GetStart()),pt(t.GetEnd())])
  if candidates:anchors.add(min(candidates)[1])
for t in tracks:
 if isinstance(t,p.PCB_ARC):
  for v in [t.GetStart(),t.GetEnd()]:anchors.add((t.GetNetCode(),t.GetLayer(),pt(v)))
visited=set();chains=[]
for t in straight:
 if uid(t) in visited or t.IsLocked():continue
 n,l=t.GetNetCode(),t.GetLayer();a,c=pt(t.GetStart()),pt(t.GetEnd());seed=(n,l,a)
 # Walk backwards to a chain end; cycles are kept unchanged.
 seen=set();cur=t
 while seed not in anchors and seed not in seen:
  seen.add(seed);nxt=next(x for x in graph[seed] if uid(x)!=uid(cur));a=pt(nxt.GetEnd()) if pt(nxt.GetStart())==seed[2] else pt(nxt.GetStart());cur=nxt;seed=(n,l,a)
 if seed not in anchors:visited.update(uid(x) for x in [t]);continue
 points=[seed[2]];ts=[];cur=graph[seed][0] if len(graph[seed])==1 else cur
 # At a branch the backwards walk's last track is the intended first edge.
 if uid(cur) in visited:continue
 while True:
  ts.append(cur);visited.add(uid(cur));v=pt(cur.GetEnd()) if pt(cur.GetStart())==points[-1] else pt(cur.GetStart());points.append(v);k=(n,l,v)
  if k in anchors:break
  cur=next(x for x in graph[k] if uid(x)!=uid(cur))
 chains.append((points,ts))

changes=[];residual=[];stats=collections.Counter()
for points,ts in chains:
 if len(ts)<2:continue
 exclude={uid(t) for t in ts};example=ts[0];shortcuts=[]
 def simplify(i,j):
  if j<=i+1:return [i,j]
  a,c=points[i],points[j];dists=[dist(points[k],a,c) for k in range(i+1,j)]
  k=i+1+max(range(len(dists)),key=lambda q:dists[q])
  if max(dists)<=p.FromMM(args.deviation) and length(a,c)>p.FromMM(.025):
   t=make(a,c,example);block=blockers(t,exclude)
   old=contacts(ts[i:j],exclude);new=contacts([t],exclude)
   if not block and old==new:
    shortcuts.append({'old_start_index':i,'old_end_index':j,'max_deviation_mm':p.ToMM(max(dists))});return [i,j]
   if j==i+2:residual.append({'net':example.GetNetname(),'layer':b.GetLayerName(example.GetLayer()),'corner_mm':mm(points[i+1]),'foreign_obstacles':block,'lost_contacts':sorted(old-new),'new_contacts':sorted(new-old)})
  elif max(dists)<1: k=(i+j)//2
  left=simplify(i,k);right=simplify(k,j);return left[:-1]+right
 keep=simplify(0,len(points)-1)
 if len(keep)==len(points):continue
 newts=[make(points[i],points[j],example) for i,j in zip(keep,keep[1:])]
 # Whole-chain contact equivalence catches cross-window pad/via/tap changes.
 if contacts(ts,exclude)!=contacts(newts,exclude):stats['rejected_whole_chain_contacts']+=1;continue
 changes.append({'net':example.GetNetname(),'layer':b.GetLayerName(example.GetLayer()),'width_mm':p.ToMM(example.GetWidth()),'old_tracks':[record(t) for t in ts],'new_polyline_mm':[mm(points[i]) for i in keep],'segments_removed':len(ts)-len(newts),'length_saved_mm':p.ToMM(sum(t.GetLength() for t in ts)-sum(t.GetLength() for t in newts)),'shortcuts':shortcuts})
 if args.apply:
  for t in ts:retained.append(t);removed.add(uid(t));b.Remove(t)
  for t in newts:b.Add(t);insert(t)

assert locked==[record(t) for t in tracks if t.IsLocked() and not isinstance(t,p.PCB_VIA)]
assert vias==[(uid(t),t.GetNetCode(),pt(t.GetPosition()),t.GetWidth(p.F_Cu),t.GetDrill(),t.GetViaType()) for t in b.GetTracks() if isinstance(t,p.PCB_VIA)]
before_sha=hashlib.sha256(args.board.read_bytes()).hexdigest()
if args.apply:
 for z in b.Zones():z.CacheBoundingBox();z.UnFill()
 b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(args.board),b)
allstraight=[t for t in b.GetTracks() if not isinstance(t,(p.PCB_VIA,p.PCB_ARC))]
short_review=[];angle_review=[];land_approaches=[]
for t in allstraight:
 if t.GetLength()>=p.FromMM(.25):continue
 near=[o for o in nearby(t,0) if isinstance(o,(p.PAD,p.PCB_VIA)) and o.GetNetCode()==t.GetNetCode() and o.IsOnLayer(t.GetLayer()) and shape(t,t.GetLayer()).Collide(shape(o,t.GetLayer()),0)]
 row=dict(record(t),length_mm=p.ToMM(t.GetLength()),locked=t.IsLocked(),land_contacts=[uid(o) for o in near],review_reason='locked sense geometry' if t.IsLocked() else 'pad/via escape or entry' if near else 'junction/obstacle constrained segment; see candidate details')
 short_review.append(row)
 if near:land_approaches.append(row)
for k,ts in graph.items():
 live=[t for t in ts if uid(t) not in removed]
 if len(live)!=2:continue
 a,c=live;v=k[2];u=pt(a.GetEnd()) if pt(a.GetStart())==v else pt(a.GetStart());w=pt(c.GetEnd()) if pt(c.GetStart())==v else pt(c.GetStart())
 den=length(u,v)*length(w,v)
 if not den:continue
 angle=math.degrees(math.acos(max(-1,min(1,((u[0]-v[0])*(w[0]-v[0])+(u[1]-v[1])*(w[1]-v[1]))/den))))
 if angle<89.99:
  land=[uid(o) for o in nearby(a,0) if isinstance(o,(p.PAD,p.PCB_VIA)) and o.GetNetCode()==a.GetNetCode() and o.IsOnLayer(a.GetLayer()) and shape(o,a.GetLayer()).Collide(p.VECTOR2I(*v),0)]
  angle_review.append({'position_mm':mm(v),'net':a.GetNetname(),'layer':b.GetLayerName(a.GetLayer()),'angle_deg':angle,'tracks':[uid(a),uid(c)],'junction_inside_same_net_land':land})
out={'board':str(args.board),'board_sha256':hashlib.sha256(args.board.read_bytes()).hexdigest(),'before_sha256':before_sha,'applied':args.apply,'policy':{'maximum_shortcut_deviation_mm':args.deviation,'foreign_copper_clearance_mm':.150001,'NPTH_clearance_mm':.250001,'preserve_all_external_same_net_contacts':True,'preserve_locked_tracks_vias_width_layer':True,'native_DRC_and_power_continuity_required':True},'chains_scanned':len(chains),'simplifiable_chains':len(changes),'removable_segments':sum(q['segments_removed'] for q in changes),'length_saved_mm':sum(q['length_saved_mm'] for q in changes),'remaining_straight_segments':len(allstraight),'short_segments_below_0p25mm':sum(t.GetLength()<p.FromMM(.25) for t in allstraight),'locked_segments_preserved':len(locked),'vias_preserved':len(vias),'rejected':dict(stats),'changes':changes,'constrained_local_candidates':residual,'limitations':'Local 0.15 mm corridor straightening, not global rerouting. Retained candidates have obstacle/contact constraints. Native angle/length warnings and visual review supplement this audit; no electrical or thermal qualification.'}
out.update(short_segment_review=short_review,short_pad_via_approaches=land_approaches,acute_two_track_junctions=angle_review)
out['acute_junctions_outside_lands']=[q for q in angle_review if not q['junction_inside_same_net_land']]
(args.output/('cleanup.json' if args.apply else 'routing_quality.json')).write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['changes','constrained_local_candidates','short_segment_review','short_pad_via_approaches','acute_two_track_junctions']},indent=2))
if args.check and (changes or out['acute_junctions_outside_lands']):sys.exit(1)
