"""Remove native-DRC reported orphan stubs; preserve microvia escape sites for unfinished nets.
Split tracks at junctions before use: a dangling end does not make a whole T-connected track dispensable. Prefer prune_leaf_chains.py for chains; rerun native DRC and revert any removal that creates gaps. No DRC exclusions are added.
"""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));d=json.loads((R/'drc.json').read_text());ids={q['uuid'] for v in d['violations']if v['type']in ['track_dangling','via_dangling']for q in v['items']};removed=[]; gap_nets={q['description'].split('[')[1].split(']')[0]for v in d['unconnected_items']for q in v['items']if '['in q['description']}
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString()not in ids:continue
 if isinstance(t,p.PCB_VIA)and t.GetViaType()==p.VIATYPE_MICROVIA and t.GetNetname()in gap_nets:continue
 removed.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname()});b.Remove(t)
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R/'stub_cleanup.json').write_text(json.dumps({'removed':removed,'microvia_escape_sites_preserved':True},indent=2)+'\n');print('Removed orphan stubs',len(removed))
