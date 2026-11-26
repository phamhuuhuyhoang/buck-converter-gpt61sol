"""Remove audited acute filled-copper tips with local circular relief cutouts.
Only material is removed; track/pad geometry and clearance rules are unchanged.
Run audit_power_copper.py first, then fresh native DRC and a new copper audit afterward.
"""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;A=R.parents[2]/'design-history/09-controller-cell-rework/results';audit=json.loads((A/'copper_audit_cell.json').read_text());b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));zones=list(b.Zones());applied=[];retained=[]
for feature in audit['acute_copper_tips']:
 matching=[z for z in zones if z.GetNetname()==feature['net']and b.GetLayerName(z.GetLayer())==feature['layer']and z.GetZoneName()==feature['zone']];assert len(matching)==1,feature
 z=matching[0];x,y=feature['position_mm'];radius=.2 if feature['net']=='AGND'else .35;circle=p.SHAPE_POLY_SET();circle.NewOutline()
 for k in range(48):
  a=2*math.pi*k/48;circle.Append(p.FromMM(x+radius*math.cos(a)),p.FromMM(y+radius*math.sin(a)))
 z.Outline().BooleanSubtract(circle);z.CacheBoundingBox();applied.append(dict(feature,radius_mm=radius))
for z in zones:z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
pth=A/'cell_sliver_relief.json';history=json.loads(pth.read_text())if pth.exists()else[];history.append({'cutouts':applied,'native_DRC_required':True});pth.write_text(json.dumps(history,indent=2)+'\n');print('Rounded relief cutouts:',len(applied))
