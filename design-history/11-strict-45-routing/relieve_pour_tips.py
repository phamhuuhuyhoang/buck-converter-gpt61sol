"""Remove audited acute filled-pour tips with local circular material reliefs.
Track centerlines remain strict 45-degree. Native DRC and power audits required.
"""
from pathlib import Path
import pcbnew as p,json,math,sys
board=Path(sys.argv[1]);out=Path(sys.argv[2]);label=sys.argv[3];d=json.loads((out/('copper_audit_'+label+'.json')).read_text());b=p.LoadBoard(str(board));zones=list(b.Zones());rows=[]
for q in d['acute_outline_features']:
 matches=[z for z in zones if z.GetNetname()==q['net'] and b.GetLayerName(z.GetLayer())==q['layer'] and z.GetZoneName()==q['zone']];assert len(matches)==1
 z=matches[0];x,y=q['position_mm'];r=.2 if q['net']=='AGND' else .35;circle=p.SHAPE_POLY_SET();circle.NewOutline()
 for i in range(48):ang=2*math.pi*i/48;circle.Append(round((x+r*math.cos(ang))*1e6),round((y+r*math.sin(ang))*1e6))
 z.Outline().BooleanSubtract(circle);z.CacheBoundingBox();rows.append(dict(q,radius_mm=r))
for z in zones:z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(board),b);(out/'pour_reliefs.json').write_text(json.dumps(rows,indent=2)+'\n');print('Pour reliefs',len(rows))
