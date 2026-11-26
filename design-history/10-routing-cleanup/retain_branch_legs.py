"""Retain one leg at two duplicate backtrack junctions after the initial trial.
The trial exposed why duplicate legs must be merged rather than both deleted.
"""
from pathlib import Path
import pcbnew as p,json
R=Path(__file__).resolve().parents[2];D=R/'design-history/kicad/layout_review';b=p.LoadBoard(str(D/'buck_integrated.kicad_pcb'));rows=[]
for name,a,c in [('AGND',(39.45,62.849999),(40.,63.4)),('AUX5',(49.65,70.125),(49.,70.4))]:
 n=next(n for n in b.GetNetInfo().NetsByNetcode().values() if n.GetNetname()==name);t=p.PCB_TRACK(b);t.SetLayer(p.B_Cu);t.SetWidth(p.FromMM(.2));t.SetNet(n);t.SetStart(p.VECTOR2I(*(round(v*1e6) for v in a)));t.SetEnd(p.VECTOR2I(*(round(v*1e6) for v in c)));b.Add(t);rows.append({'net':name,'start_mm':a,'end_mm':c,'width_mm':.2,'layer':'B.Cu','reason':'Retain one physical branch leg after removing duplicate overlapping legs; native DRC required.'})
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(D/'buck_integrated.kicad_pcb'),b);(R/'design-history/10-routing-cleanup/results/full/branch_legs.json').write_text(json.dumps(rows,indent=2)+'\n')
