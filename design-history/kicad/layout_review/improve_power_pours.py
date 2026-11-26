"""Replace routed high-current necks with native solid polygon copper.
Apply to the 2f24ead routed checkpoint only. No footprints, pins, net assignments or
Kelvin taps are changed. The resulting board requires native DRC and current-path review.
"""
from pathlib import Path
import pcbnew as p,json,math,re,collections
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));result=R.parents[2]/'design-history/07-power-copper/results';result.mkdir(parents=True,exist_ok=True)
assert not any(z.GetZoneName().startswith('PWR_R1')for z in b.Zones()),'Revision already applied; restore the baseline before regenerating'
nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()};fps={f.GetReference():f for f in b.GetFootprints()};removed=[];created=[];retained_native=[]
def mm(v):return p.FromMM(v)
def xy(a):return p.VECTOR2I(mm(a[0]),mm(a[1]))
def pt(r,k):
 a=next(a for a in fps[r].Pads()if a.GetNumber()==str(k));v=a.GetPosition();return p.ToMM(v.x),p.ToMM(v.y)
def rect(poly,x1,y1,x2,y2):
 poly.NewOutline()
 for q in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]:poly.Append(*[mm(v)for v in q])
def add_rect(poly,x1,y1,x2,y2):
 other=p.SHAPE_POLY_SET();rect(other,x1,y1,x2,y2);poly.BooleanAdd(other)
def capsule(poly,a,z,width):
 # KiCad uses a native rounded-ended track shape to construct this copper outline.
 t=p.PCB_TRACK(b);t.SetStart(xy(a));t.SetEnd(xy(z));t.SetWidth(mm(width));t.SetLayer(p.F_Cu);q=p.SHAPE_POLY_SET();t.TransformShapeToPolygon(q,p.F_Cu,0,mm(.015),p.ERROR_INSIDE,False);poly.BooleanAdd(q)
def add_zone(net,poly,layer,name,priority=0,radius=.75,minimum=.6):
 z=p.ZONE(b);z.SetNet(nets[net]);z.SetLayer(layer);z.SetZoneName('PWR_R1 '+name);z.SetAssignedPriority(priority);z.SetLocalClearance(mm(.3));z.SetMinThickness(mm(minimum));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetCornerSmoothingType(2);z.SetCornerRadius(mm(radius));z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS);z.Outline().BooleanAdd(poly);z.CacheBoundingBox();b.Add(z);created.append({'name':z.GetZoneName(),'net':net,'layer':b.GetLayerName(layer),'radius_mm':radius,'minimum_copper_mm':minimum});return z
# Smooth existing collectors/planes; retain their net, layer, boundary and quiet-ground topology.
for z in b.Zones():
 if re.fullmatch(r'SW[1-6]',z.GetNetname())and z.GetLayer()==p.F_Cu:continue
 z.SetCornerSmoothingType(2);z.SetCornerRadius(mm(1.0 if z.GetLayer()==p.F_Cu else .75));z.SetMinThickness(mm(.6 if z.GetNetname()!='AGND'else .2));z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS)
# Replace the six undersized switch islands and locked current-path tracks.
for z in list(b.Zones()):
 if re.fullmatch(r'SW[1-6]',z.GetNetname())and z.GetLayer()==p.F_Cu:retained_native.append(z);b.Remove(z)
for t in list(b.GetTracks()):
 if isinstance(t,p.PCB_VIA)or t.GetLayer()!=p.F_Cu:continue
 n=t.GetNetname();w=p.ToMM(t.GetWidth());high=w>=2.5 and(re.fullmatch(r'(SW[1-6]|CS[1-6]_KELVIN|Net-\(RSA[1-6]-Pad2\))',n)or n=='VOUT')
 feeder=t.IsLocked()and n in ['PGND','VIN_PROTECTED']and .59<=w<=.81
 if high or feeder:retained_native.append(t);removed.append({'uuid':t.m_Uuid.AsString(),'net':n,'width_mm':w});b.Remove(t)
# Front protected-input collector, broad enough to feed all three opposing phase pairs.
q=p.SHAPE_POLY_SET();rect(q,2,60,181,80);add_zone('VIN_PROTECTED',q,p.F_Cu,'protected input collector',10,1.5,.8)
# Back return ring, keeping the center clear for controls and the terminal Kelvin-return tail.
q=p.SHAPE_POLY_SET();rect(q,.75,.75,199.25,139.25);q.NewHole()
for a in [(14.5,26),(190,26),(190,114),(14.5,114)]:q.Append(*[mm(v)for v in a],0,0)
add_zone('PGND',q,p.B_Cu,'output and input return collector',0,1.5,.8)
for n in range(1,7):
 x=44+55*((n-1)//2);bot=n%2==0
 def transform(poly):
  # A 180-degree rotation maps the opposing power cell without changing pad numbering.
  if bot:poly.Rotate(p.EDA_ANGLE(180,p.DEGREES_T),xy((0,70)))
  poly.Move(xy((x,0)));return poly
 # Local compact switch plate and a broad path to the staggered inductor input tab.
 q=p.SHAPE_POLY_SET();rect(q,-10,53.8,-1.4,65.1);capsule(q,(-7.75,36.6),(-6,49.5),8);add_rect(q,-10,49.5,-2,56);add_zone('SW'+str(n),transform(q),p.F_Cu,f'phase {n} switch plate',30,.6,.6)
 # Raw inductor output enters the first shunt only; no copper bypasses either shunt.
 q=p.SHAPE_POLY_SET();rect(q,3,47.05,22.85,58.5);capsule(q,(7.75,47.4),(7.75,49),9);add_zone('CS'+str(n)+'_KELVIN',transform(q),p.F_Cu,f'phase {n} inductor to shunt',40,.8,.8)
 q=p.SHAPE_POLY_SET();rect(q,17,35.05,25,46.95);add_zone(f'Net-(RSA{n}-Pad2)',transform(q),p.F_Cu,f'phase {n} series shunt bridge',40,.7,.6)
 q=p.SHAPE_POLY_SET();rect(q,16,21,22.85,35.05);add_zone('VOUT',transform(q),p.F_Cu,f'phase {n} output collector tab',0,.8,.8)
 for label,y1,y2 in [('A',59.5,65.1),('B',51.5,57.6)]:
  q=p.SHAPE_POLY_SET();rect(q,-14.5,y1,-10.9,y2);add_zone('PGND',transform(q),p.F_Cu,f'phase {n} low-side {label} source return',20,.5,.5)
 q=p.SHAPE_POLY_SET();rect(q,8.8,60.5,23.2,63.7);add_zone('PGND',transform(q),p.F_Cu,f'phase {n} input MLCC return',20,.6,.5)
 # Bulk-capacitor feeds connect directly to the existing internal input collector.
 a=pt('CIBULK'+str(n),1);near=51 if a[1]<70 else 89;q=p.SHAPE_POLY_SET();capsule(q,a,(a[0],near+(1 if near==51 else -1)*2),5);
 if n==1:add_rect(q,65,40,83,54)
 add_zone('VIN_PROTECTED',q,p.In2_Cu,f'input bulk {n} plane extension',0,.6,.6)
# A native zone has one outer contour: merge only touching members of each collector.
for net,layer,half,title in [('VOUT',p.F_Cu,'top','upper output collector with shunt tabs'),('VOUT',p.F_Cu,'bottom','lower output collector with shunt tabs'),('VIN_PROTECTED',p.In2_Cu,'all','input plane with bulk extensions')]:
 group=[z for z in b.Zones()if z.GetNetname()==net and z.GetLayer()==layer and(half=='all'or(p.ToMM(z.GetBoundingBox().GetCenter().y)<70)==(half=='top'))];q=p.SHAPE_POLY_SET()
 for z in group:q.BooleanAdd(z.Outline())
 assert q.OutlineCount()==1,(title,q.OutlineCount())
 add_zone(net,q,layer,title,0,1.0,.8 if net=='VOUT'else .6)
 for z in group:retained_native.append(z);b.Remove(z)
for z in b.Zones():z.CacheBoundingBox();z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(result/'power_pour_changes.json').write_text(json.dumps({'baseline':'2f24ead','removed_tracks':removed,'created_zones':created,'native_zones_after_primary_generator':len(list(b.Zones())),'full_pad_connections':True,'floating_islands_removed':True,'corners':'native fillet smoothing; 0.5 to 1.5 mm radii','native_DRC_required':True,'current_and_thermal_qualification':'OPEN'},indent=2)+'\n');print('Removed current-path tracks',len(removed),'created zones',len(created),'total zones',len(list(b.Zones())))
