"""Preserve physical placements/via process and original Kelvin path endpoints.
The user-directed octilinear revision may reshape a locked path, but may not
change its endpoints, net, width, layer, or introduce branches in that path.
"""
import sys,runpy,json,collections,hashlib,tempfile
from pathlib import Path
R=Path(__file__).resolve().parent;board=Path(sys.argv[1]);out=Path(sys.argv[2]);label=sys.argv[3];ref=json.loads((R/'fixed_geometry_reference.json').read_text())[label]
with tempfile.TemporaryDirectory(prefix='buck-fixed-') as d:
 sys.argv=[str(R.parent/'10-routing-cleanup/snapshot_fixed_geometry.py'),str(board),str(Path(d)/'state.json')];g=runpy.run_path(sys.argv[0])
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
assert len(g['fps'])==ref['footprints_count'] and digest(g['fps'])==ref['footprints_sha256'],'Footprint placement/pad geometry or nets changed'
assert len(g['vias'])==ref['vias_count'] and digest(g['vias'])==ref['vias_sha256'],'Via positions, geometry or process changed'
locked=g['locked'];adj=collections.defaultdict(list);oldadj=collections.defaultdict(list);matched=set();oldmatched=set();paths=[]
def key(q):return(q['net'],q['layer'],q['width'])
for k,q in locked.items():
 for v in [q['start'],q['end']]:adj[(key(q),tuple(v))].append(k)
for oldid,old in ref['locked_tracks'].items():
 for v in [old['start'],old['end']]:oldadj[(key(old),tuple(v))].append(oldid)
for oldid,old in ref['locked_tracks'].items():
 if oldid in oldmatched:continue
 start=tuple(old['start']);k=key(old);oldqueue=[start];oldseen={start};oldedges=set()
 while oldqueue:
  v=oldqueue.pop()
  for e in oldadj[(k,v)]:
   oldedges.add(e);q=ref['locked_tracks'][e];w=tuple(q['end']) if tuple(q['start'])==v else tuple(q['start'])
   if w not in oldseen:oldseen.add(w);oldqueue.append(w)
 oldterminals={v for v in oldseen if len(oldadj[(k,v)])==1};assert len(oldterminals)==2,'Baseline is not an unbranched measurement path'
 oldmatched.update(oldedges);queue=[start];seen={start};edges=set()
 while queue:
  v=queue.pop();neighbors=adj[(k,v)];assert len(neighbors)<=2,'A protected sense path acquired a branch'
  for e in neighbors:
   edges.add(e);q=locked[e];w=tuple(q['end']) if tuple(q['start'])==v else tuple(q['start'])
   if w not in seen:seen.add(w);queue.append(w)
 terminals={v for v in seen if len(adj[(k,v)])==1}
 assert oldterminals==terminals and oldseen<=seen,'Protected path endpoint or original anchor changed'
 assert not(edges & matched),'Protected paths merged'
 matched.update(edges);paths.append({'original_uuids':sorted(oldedges),'net':old['net'],'layer':old['layer'],'width_nm':old['width'],'terminal_endpoints_nm':sorted(oldterminals),'original_anchors_preserved':True,'current_locked_segment_uuids':sorted(edges),'unbranched_path_preserved':True})
assert matched==set(locked),'Unexpected/unmatched locked copper'
result={'board_sha256':hashlib.sha256(board.read_bytes()).hexdigest(),'footprints_unchanged':len(g['fps']),'via_geometry_and_process_unchanged':len(g['vias']),'protected_path_components_preserved':len(paths),'original_locked_segments_accounted_for':len(ref['locked_tracks']),'current_locked_segments':len(locked),'paths':paths,'qualification':'Endpoint/placement/process invariants; the separate filled-copper audit must also show no power-pour bypass of any sense leg.'}
(out/'fixed_geometry_checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='paths'},indent=2))
