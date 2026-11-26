"""Open small empty gaps by deleting electrically redundant copper loop legs.
Preserve every neighboring pad/via/track connection; native DRC is mandatory.
"""
import pcbnew as p,json,collections,sys
from pathlib import Path
board=Path(sys.argv[1]);out=Path(sys.argv[2]);b=p.LoadBoard(str(board));d=json.loads((out/'geometry_drc.json').read_text());b.BuildConnectivity();cn=b.GetConnectivity();objects={o.m_Uuid.AsString():o for o in list(b.GetTracks())+[a for f in b.GetFootprints() for a in f.Pads()]};edges={k:set() for k in objects};retained=[];rows=[];held=[]
for k,o in objects.items():
 for v in list(cn.GetConnectedTracks(o))+list(cn.GetConnectedPads(o)):
  j=v.m_Uuid.AsString()
  if j in objects and j!=k and objects[j].GetNetCode()==o.GetNetCode():edges[k].add(j);edges[j].add(k)
def safe(k):
 ns=edges[k]
 if len(ns)<2:return False
 reached={next(iter(ns))};queue=list(reached)
 while queue:
  v=queue.pop()
  for w in edges[v]:
   if w!=k and w not in reached:reached.add(w);queue.append(w)
 return ns<=reached
for gap in d['small_enclosed_gaps']:
 candidates=[objects[q['uuid']] for q in gap['boundary_items'] if q['kind']=='track' and q['uuid'] in objects and not q['locked'] and edges[q['uuid']]];done=False
 for t in sorted(candidates,key=lambda t:t.GetLength()):
  k=t.m_Uuid.AsString()
  if not safe(k):continue
  for n in list(edges[k]):edges[n].discard(k)
  edges[k].clear();retained.append(t);b.Remove(t);rows.append({'net':t.GetNetname(),'uuid':k,'layer':b.GetLayerName(t.GetLayer()),'length_mm':p.ToMM(t.GetLength()),'gap_area_mm2':gap['area_mm2'],'gap_bbox_mm':gap['bbox_mm'],'all_neighbor_connections_preserved':True});done=True;break
 if not done:held.append(gap)
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(board),b);(out/'gap_loop_repairs.json').write_text(json.dumps({'removed_redundant_tracks':rows,'held':held},indent=2)+'\n');print('Removed loop legs',len(rows),'held',len(held))
