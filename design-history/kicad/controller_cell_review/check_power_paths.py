"""Verify the proposed phase plates directly contact their power terminals.
Signal tracks cannot satisfy these polygon overlap assertions; this is not ampacity proof.
"""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/09-controller-cell-rework/results';b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};rows=[]
def test(net,terms,title):
 pads=[a for ref,num in terms for a in fps[ref].Pads()if a.GetNumber()==str(num)];best=None
 for z in b.Zones():
  if z.GetNetname()!=net or z.GetLayer()!=p.F_Cu:continue
  fill=z.GetFilledPolysList(p.F_Cu)
  for k in range(fill.OutlineCount()):
   island=p.SHAPE_POLY_SET();island.AddPolygon(fill.CPolygon(k));contacts=[]
   for a in pads:
    shape=p.SHAPE_POLY_SET();a.TransformShapeToPolygon(shape,p.F_Cu,0,p.FromMM(.005),p.ERROR_INSIDE,False);shape.BooleanIntersection(island);contacts.append(shape.Area()/1e12)
   if all(q>.005 for q in contacts):best=contacts;break
 rows.append({'path':title,'net':net,'terminals':[ref+':'+str(num)for ref,num in terms],'one_direct_filled_island':best is not None,'contact_areas_mm2':best})
for n in [1,2]:
 test('SW'+str(n),[('QH'+str(n),q)for q in [1,2,3]]+[('QLA'+str(n),5),('QLB'+str(n),5)],'phase'+str(n)+' switch plate')
 cin=['CIN'+str(n)]+['CIN'+str(100+(n-1)*3+j)for j in [1,2,3]]
 test('VIN_PROTECTED',[('QH'+str(n),q)for q in [5,6,7,8]]+[(ref,1)for ref in cin],'phase'+str(n)+' local input plate')
 for k in ['A','B']:test('PGND',[('QL'+k+str(n),q)for q in [1,2,3]],'phase'+str(n)+' low-side '+k+' source plate')
# A single collector island must contact the local input feeds / high-current ground stitches.
for net,layer,label in [('VIN_PROTECTED',p.In2_Cu,'input collector'),('PGND',p.In1_Cu,'high-current ground collector')]:
 vias=[v for v in b.GetTracks()if isinstance(v,p.PCB_VIA)and v.GetNetname()==net and (net=='VIN_PROTECTED' or v.GetWidth(p.F_Cu)>=p.FromMM(.8))]
 best=None
 for z in b.Zones():
  if z.GetNetname()!=net or z.GetLayer()!=layer:continue
  fill=z.GetFilledPolysList(layer)
  for k in range(fill.OutlineCount()):
   island=p.SHAPE_POLY_SET();island.AddPolygon(fill.CPolygon(k));contacts=[]
   for v in vias:
    shape=p.SHAPE_POLY_SET();v.TransformShapeToPolygon(shape,layer,0,p.FromMM(.005),p.ERROR_INSIDE,False);shape.BooleanIntersection(island);contacts.append(shape.Area()/1e12)
   if vias and all(q>.005 for q in contacts):best=contacts;break
 rows.append({'path':label,'net':net,'layer':b.GetLayerName(layer),'terminals':[v.m_Uuid.AsString()for v in vias],'one_direct_filled_island':best is not None,'contact_areas_mm2':best})
fail=[q for q in rows if not q['one_direct_filled_island']];(A/'cell_power_paths.json').write_text(json.dumps({'paths':rows,'failed_paths':fail,'qualification':'Direct filled-island continuity only; no conductor/contact/via current rating or extracted parasitic acceptance.'},indent=2)+'\n');print('Direct phase plates',len(rows)-len(fail),'/',len(rows));print('Failures',[q['path']for q in fail]);assert not fail
