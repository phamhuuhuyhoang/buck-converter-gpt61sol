"""Remove native single-layer redundant vias; retain thermal vias for explicit plane tie."""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));d=json.loads((R/'drc.json').read_text());ids={q['uuid']for v in d['violations']if v['type']=='via_dangling'for q in v['items']};removed=[];kept=[]
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString()in ids and t.GetNetname()!='PGND':removed.append(t);b.Remove(t)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b);print('Removed redundant single-layer vias',len(removed))
