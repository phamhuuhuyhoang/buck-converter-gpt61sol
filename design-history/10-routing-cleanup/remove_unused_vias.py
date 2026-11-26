"""Remove only native-DRC-identified redundant single-layer signal vias.
Power-collector vias, locked items and any via not explicitly reported are kept.
"""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parents[2];D=R/'design-history/kicad/layout_review';b=p.LoadBoard(str(D/'buck_integrated.kicad_pcb'));d=json.loads((D/'drc.json').read_text());ids={q['uuid'] for v in d['violations'] if v['type']=='via_dangling' for q in v['items']};rows=[];retained=[]
assert len(ids)<=2
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString() not in ids:continue
 assert isinstance(t,p.PCB_VIA) and not t.IsLocked() and t.GetNetname() in ['CLK_B','AUX5']
 rows.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname(),'position_mm':[p.ToMM(t.GetPosition().x),p.ToMM(t.GetPosition().y)],'reason':'Native DRC reports single-layer contact after redundant land-entry copper was removed.'});retained.append(t);b.Remove(t)
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(D/'buck_integrated.kicad_pcb'),b)
(R/'design-history/10-routing-cleanup/results/full/removed_unused_vias.json').write_text(json.dumps(rows,indent=2)+'\n');print('Removed redundant single-layer signal vias',len(rows))
