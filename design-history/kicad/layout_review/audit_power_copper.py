"""Independent filled-copper and protected Kelvin-tail geometry audit.
Run each board in a separate pcbnew process; compare the saved baseline and result.
"""
from pathlib import Path
import pcbnew as p,json,math,sys,re,collections
R=Path(__file__).resolve().parent;board=Path(sys.argv[1])if len(sys.argv)>1 else R/'buck_integrated.kicad_pcb';label=sys.argv[2]if len(sys.argv)>2 else'after';b=p.LoadBoard(str(board));out=Path(sys.argv[3])if len(sys.argv)>3 else R.parents[2]/'design-history/07-power-copper/results';out.mkdir(parents=True,exist_ok=True);fps={f.GetReference():f for f in b.GetFootprints()};zones=list(b.Zones());area={};features=[];tails=[];violations=[]
def pad(ref,num):return next(a for a in fps[ref].Pads()if a.GetNumber()==str(num))
def point(q):return[p.ToMM(q.x),p.ToMM(q.y)]
def xy(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
for z in zones:
 layer=z.GetLayer();key=z.GetNetname()+' / '+b.GetLayerName(layer);filled=z.GetFilledPolysList(layer)
 if filled is None:continue
 if key not in area:area[key]=p.SHAPE_POLY_SET()
 area[key].BooleanAdd(filled)
 # Flag substantial acute outline corners, including clearance-generated features.
 for j in range(filled.OutlineCount()):
  contours=[filled.COutline(j)]+[filled.CHole(j,k)for k in range(filled.HoleCount(j))]
  for ci,c in enumerate(contours):
   n=c.PointCount();vs=[point(c.CPoint(k))for k in range(n)];signed=sum(vs[k][0]*vs[(k+1)%n][1]-vs[(k+1)%n][0]*vs[k][1]for k in range(n));orientation=1 if signed>0 else -1
   for i in range(n):
    a,v,e=[point(c.CPoint(k%n))for k in [i-1,i,i+1]];la,le=math.dist(a,v),math.dist(e,v)
    if min(la,le)<.05:continue
    angle=math.degrees(math.acos(max(-1,min(1,((a[0]-v[0])*(e[0]-v[0])+(a[1]-v[1])*(e[1]-v[1]))/(la*le)))))
    turn=(v[0]-a[0])*(e[1]-v[1])-(v[1]-a[1])*(e[0]-v[0]);convex=(turn*orientation>0)if ci==0 else(turn*orientation<0)
    if angle<=45.01:features.append({'zone':z.GetZoneName(),'net':z.GetNetname(),'layer':b.GetLayerName(layer),'position_mm':v,'geometric_angle_deg':angle,'adjacent_lengths_mm':[la,le],'hole_boundary':ci>0,'copper_convex':convex,'copper_interior_angle_deg':angle if convex else 360-angle})
for t in b.GetTracks():
 if isinstance(t,(p.PCB_VIA,p.PCB_ARC))or not t.IsLocked()or p.ToMM(t.GetWidth())>.3:continue
 net=t.GetNetname();measure=None
 m=re.fullmatch(r'CS([1-6])_KELVIN',net)
 if m:measure=pad('RSA'+m[1],1)
 elif net=='VOUT'and t.GetLayer()==p.F_Cu:
  def distance_to_tap(n):
   q=point(pad('RVS'+str(n),1).GetPosition());return min(math.dist(point(t.GetStart()),q),math.dist(point(t.GetEnd()),q))
  closest=min(range(1,7),key=distance_to_tap);measure=pad('RSB'+str(closest),2)
 elif net=='VOUT'and t.GetLayer()==p.B_Cu:measure=pad('JOUTP1',1)
 elif net=='PGND'and t.GetLayer()==p.B_Cu:measure=pad('JOUTN1',1)
 if measure is None:continue
 tail=p.SHAPE_POLY_SET();t.TransformShapeToPolygon(tail,t.GetLayer(),0,p.FromMM(.005),p.ERROR_INSIDE,False);terminal=p.SHAPE_POLY_SET();measure.TransformShapeToPolygon(terminal,t.GetLayer(),0,p.FromMM(.005),p.ERROR_OUTSIDE,False);combined=p.SHAPE_POLY_SET()
 for z in zones:
  if z.GetLayer()==t.GetLayer()and z.GetNetCode()==t.GetNetCode():combined.BooleanAdd(z.GetFilledPolysList(z.GetLayer()))
 combined.BooleanIntersection(tail);combined.BooleanSubtract(terminal);overlap=max(0,combined.Area()/1e12)
 tails.append({'uuid':t.m_Uuid.AsString(),'net':net,'layer':b.GetLayerName(t.GetLayer()),'start_mm':point(t.GetStart()),'end_mm':point(t.GetEnd()),'width_mm':p.ToMM(t.GetWidth()),'measurement_pad':measure.GetParentFootprint().GetReference()+':'+measure.GetNumber(),'pour_overlap_outside_measurement_pad_mm2':overlap})
 if overlap>1e-5:violations.append(tails[-1])
x={'board':str(board),'zones':len(zones),'filleted_zone_count':sum(z.GetCornerSmoothingType()==2 for z in zones),'solid_zone_count':sum(z.GetPadConnection()==p.ZONE_CONNECTION_FULL for z in zones),'filled_zone_area_mm2':{k:v.Area()/1e12 for k,v in area.items()},'minimum_audited_edge_length_mm':.05,'acute_outline_features':features,'acute_copper_tips':[q for q in features if q['copper_convex']],'protected_kelvin_tails':tails,'kelvin_pour_boundary_violations':violations,'qualification':'Geometry audit only. Minimum zone thickness settings do not qualify current capacity or thermal behavior.'}
(out/('copper_audit_'+label+'.json')).write_text(json.dumps(x,indent=2)+'\n');print(json.dumps({'label':label,'zones':len(zones),'filleted':x['filleted_zone_count'],'acute_features':len(features),'protected_tails':len(tails),'kelvin_boundary_violations':len(violations),'areas':x['filled_zone_area_mm2']},indent=2))
if label=='after':
 base=json.loads((R.parents[2]/'design-history/07-power-copper/results/copper_audit_before.json').read_text());key=lambda q:(q['uuid'],q['net'],q['layer'],tuple(q['start_mm']),tuple(q['end_mm']),q['width_mm']);assert{key(q)for q in tails}=={key(q)for q in base['protected_kelvin_tails']},'Protected Kelvin routes changed';assert not violations,'New power pour overlaps a Kelvin tail outside its measuring terminal'
