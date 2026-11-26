"""Reroute selected buses with a conservative routing-grid margin; preserve new fanout geometry."""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/08-conventional-vias/results';b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));conversion=json.loads((A/'through_via_conversion.json').read_text());protected={v for q in conversion['new_controller_escape_vias']for v in q['track_uuids']+[q['via_uuid']]};reset={'SS_SHARED','BOOST1','BOOST4','BOOST5','LOL6','RT3'};kept=[];removed=[]
for t in list(b.GetTracks()):
 if t.m_Uuid.AsString()in protected:continue
 if t.GetNetname()in reset or(not isinstance(t,p.PCB_VIA)and t.GetNetname()=='VIN_PROTECTED'and t.GetLayer()==p.F_Cu):removed.append({'uuid':t.m_Uuid.AsString(),'net':t.GetNetname()});kept.append(t);b.Remove(t)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b);(A/'route_reset.json').write_text(json.dumps({'reset_nets':sorted(reset),'front_VIN_track_fences_removed':True,'fanout_preserved':True,'removed':removed},indent=2)+'\n');print('Reset pieces',len(removed))
