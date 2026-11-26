"""Confirm specified power terminals share a contiguous filled polygon on the intended layer.
Contact areas are geometric overlap only; they do not establish ampacity or thermal limits.
"""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};rows=[]
def pad(r,n):return next(a for a in fps[r].Pads()if a.GetNumber()==str(n))
def test(net,layer,terminals,title):
 pads=[pad(r,n)for r,n in terminals];polygons=[]
 for z in b.Zones():
  if z.GetNetname()!=net or z.GetLayer()!=layer:continue
  filled=z.GetFilledPolysList(layer)
  for i in range(filled.OutlineCount()):q=p.SHAPE_POLY_SET();q.AddPolygon(filled.CPolygon(i));polygons.append(q)
 best=None
 for q in polygons:
  contacts=[]
  for a in pads:
   shape=p.SHAPE_POLY_SET();a.TransformShapeToPolygon(shape,layer,0,p.FromMM(.005),p.ERROR_INSIDE,False);intersection=p.SHAPE_POLY_SET();intersection.BooleanIntersection(q,shape);contacts.append(max(0,intersection.Area()/1e12))
  if all(v>.005 for v in contacts):best=contacts;break
 rows.append({'path':title,'net':net,'layer':b.GetLayerName(layer),'terminals':[r+':'+str(n)for r,n in terminals],'one_filled_island':best is not None,'contact_overlap_mm2':best})
for n in range(1,7):
 test('SW'+str(n),p.F_Cu,[('L'+str(n),1),('QH'+str(n),1),('QH'+str(n),2),('QH'+str(n),3),('QLA'+str(n),5),('QLB'+str(n),5)],f'phase {n} switch plate')
 test('CS'+str(n)+'_KELVIN',p.F_Cu,[('L'+str(n),2),('RSA'+str(n),1)],f'phase {n} inductor output to shunt')
 test(f'Net-(RSA{n}-Pad2)',p.F_Cu,[('RSA'+str(n),2),('RSB'+str(n),1)],f'phase {n} series shunt bridge')
 test('VOUT',p.F_Cu,[('RSB'+str(n),2),('JOUTP1'if n%2 else'JOUTP2',1)],f'phase {n} post-shunt collector')
 for kind in ['A','B']:test('PGND',p.F_Cu,[('QL'+kind+str(n),k)for k in [1,2,3]],f'phase {n} low-side {kind} return')

test('PGND',p.B_Cu,[('JIN2',1),('JOUTN1',1),('JOUTN2',1)]+[('COUT'+str(n),2)for n in range(1,49)],'back return collector')
# Input collection is multilayer: prohibit thin tracks from serving as the only power link.
islands=[]
for z in b.Zones():
 if z.GetNetname()!='VIN_PROTECTED':continue
 layer=z.GetLayer();filled=z.GetFilledPolysList(layer)
 for i in range(filled.OutlineCount()):q=p.SHAPE_POLY_SET();q.AddPolygon(filled.CPolygon(i));islands.append((layer,q))
ports=[a for f in b.GetFootprints()for a in f.Pads()if a.GetNetname()=='VIN_PROTECTED'];ports.extend(t for t in b.GetTracks()if isinstance(t,p.PCB_VIA)and t.GetNetname()=='VIN_PROTECTED');edges={i:set()for i in range(len(islands)+len(ports))}
for j,a in enumerate(ports):
 node=len(islands)+j
 for i,(layer,q)in enumerate(islands):
  if not a.GetLayerSet().Contains(layer):continue
  shape=p.SHAPE_POLY_SET();a.TransformShapeToPolygon(shape,layer,0,p.FromMM(.005),p.ERROR_INSIDE,False);shape.BooleanIntersection(q)
  if shape.Area()/1e12>1e-5:edges[i].add(node);edges[node].add(i)
required=[pad('JIN1',1)]+[pad('QH'+str(n),5)for n in range(1,7)]+[pad('CIBULK'+str(n),1)for n in range(1,7)]+[pad(r,1)for r in fps if r.startswith('CIN')]
ids={a.m_Uuid.AsString():len(islands)+j for j,a in enumerate(ports)};start=ids[required[0].m_Uuid.AsString()];reached={start};queue=[start]
while queue:
 for i in edges[queue.pop()]:
  if i not in reached:reached.add(i);queue.append(i)
missing=[a.GetParentFootprint().GetReference()+':'+a.GetNumber()for a in required if ids[a.m_Uuid.AsString()]not in reached]
rows.append({'path':'multilayer input collection without track-only links','net':'VIN_PROTECTED','layer':'F.Cu + In2.Cu + B.Cu through pads/vias','terminals_checked':len(required),'one_filled_island':not missing,'missing_terminals':missing,'narrow_tracks_excluded_from_graph':True})
bank=json.loads((R.parents[2]/'design-history/07-power-copper/results/bulk_input_via_bank.json').read_text());sites=bank['via_bank_mm'];checked=0
for t in b.GetTracks():
 if isinstance(t,p.PCB_VIA)and any(abs(p.ToMM(t.GetPosition().x)-x)<.001 and abs(p.ToMM(t.GetPosition().y)-y)<.001 for x,y in sites):assert t.GetNetname()=='VIN_PROTECTED','Stitching-via net changed';checked+=1
assert checked==4,'Input stitching-via count changed'
failed=[r for r in rows if not r['one_filled_island']];(R.parents[2]/'design-history/08-conventional-vias/results/power_island_checks.json').write_text(json.dumps({'paths':rows,'failed_paths':failed,'input_stitching_vias_verified':checked,'qualification':'Geometric filled-island continuity only; pad/via and current/thermal ratings remain unqualified.'},indent=2)+'\n');print('Direct filled-island paths',len(rows)-len(failed),'/',len(rows));print('Failures',failed);assert not failed
