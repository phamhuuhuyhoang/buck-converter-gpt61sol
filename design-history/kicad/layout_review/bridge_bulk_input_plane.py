"""Short wide B-side bulk feed into the main In2 input plane through a local via bank.
Selects sites with geometric all-layer clearance, then requires fresh native DRC.
"""
from pathlib import Path
import pcbnew as p,json,math
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'buck_integrated.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};a=next(a for a in fps['CIBULK1'].Pads()if a.GetNumber()=='1');net=a.GetNet();nc=net.GetNetCode();z=next(z for z in b.Zones()if z.GetNetCode()==nc and z.GetLayer()==p.In2_Cu);filled=z.GetFilledPolysList(p.In2_Cu);main=max(range(filled.OutlineCount()),key=lambda i:abs(filled.COutline(i).Area()));pads=[a for f in b.GetFootprints()for a in f.Pads()];tracks=list(b.GetTracks());source=(p.ToMM(a.GetPosition().x),p.ToMM(a.GetPosition().y))
def pt(q):return p.ToMM(q.x),p.ToMM(q.y)
def xy(q):return p.VECTOR2I(p.FromMM(q[0]),p.FromMM(q[1]))
def dist(c,a,z):
 dx,dy=z[0]-a[0],z[1]-a[1];d=dx*dx+dy*dy;t=max(0,min(1,((c[0]-a[0])*dx+(c[1]-a[1])*dy)/d))if d else 0
 return math.dist(c,(a[0]+t*dx,a[1]+t*dy))
def legal(c):
 if not all(filled.Contains(xy((c[0]+dx,c[1]+dy)),main)for dx,dy in [(0,0),(.32,0),(-.32,0),(0,.32),(0,-.32)]):return False
 for q in pads:
  center=pt(q.GetPosition());dr=max(p.ToMM(q.GetDrillSize().x),p.ToMM(q.GetDrillSize().y))/2
  if dr and math.dist(c,center)<dr+.15+.27:return False
  if q.GetNetCode()==nc or not any(q.GetLayerSet().Contains(l)for l in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.In5_Cu,p.In6_Cu,p.B_Cu]):continue
  bb=q.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=x1+p.ToMM(bb.GetWidth()),y1+p.ToMM(bb.GetHeight());dx=max(x1-c[0],0,c[0]-x2);dy=max(y1-c[1],0,c[1]-y2)
  if math.hypot(dx,dy)<.32+.17:return False
 for t in tracks:
  if isinstance(t,p.PCB_VIA):
   if math.dist(c,pt(t.GetPosition()))<p.ToMM(t.GetDrill())/2+.15+.27:return False
   if t.GetNetCode()!=nc and math.dist(c,pt(t.GetPosition()))<p.ToMM(t.GetWidth(p.F_Cu))/2+.32+.17:return False
  elif t.GetNetCode()!=nc:
   if isinstance(t,p.PCB_ARC):
    # Conservative arc bounding box; avoids placing a drill near any arc copper.
    bb=t.GetBoundingBox();dx=max(p.ToMM(bb.GetX())-c[0],0,c[0]-p.ToMM(bb.GetRight()));dy=max(p.ToMM(bb.GetY())-c[1],0,c[1]-p.ToMM(bb.GetBottom()))
    if math.hypot(dx,dy)<.49:return False
   elif dist(c,pt(t.GetStart()),pt(t.GetEnd()))<p.ToMM(t.GetWidth())/2+.49:return False
 return True
sites=[];candidates=sorted([(source[0]+dx*.5,source[1]+dy*.5)for dx in range(-14,15)for dy in range(-14,15)],key=lambda c:math.dist(c,source))
for c in candidates:
 if all(math.dist(c,q)>=.95 for q in sites)and legal(c):sites.append(c)
 if len(sites)==4:break
assert len(sites)==4,'No suitable local input via-bank sites'
poly=p.SHAPE_POLY_SET();retained=[]
for c in sites:
 t=p.PCB_TRACK(b);t.SetStart(xy(source));t.SetEnd(xy(c));t.SetWidth(p.FromMM(3.0));t.SetLayer(p.B_Cu);q=p.SHAPE_POLY_SET();t.TransformShapeToPolygon(q,p.B_Cu,0,p.FromMM(.01),p.ERROR_INSIDE,False);poly.BooleanAdd(q);retained.append(t)
 v=p.PCB_VIA(b);v.SetPosition(xy(c));v.SetWidth(p.FromMM(.65));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);v.SetIsFree(True);b.Add(v);retained.append(v)
z=p.ZONE(b);z.SetLayer(p.B_Cu);z.SetNet(net);z.SetZoneName('PWR_R1 bulk 1 local via-bank feed');z.SetAssignedPriority(5);z.SetLocalClearance(p.FromMM(.3));z.SetMinThickness(p.FromMM(.6));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetCornerSmoothingType(2);z.SetCornerRadius(p.FromMM(.4));z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS);z.Outline().BooleanAdd(poly);z.CacheBoundingBox();b.Add(z);
for zone in b.Zones():zone.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
(R.parents[2]/'design-history/07-power-copper/results/bulk_input_via_bank.json').write_text(json.dumps({'source':'CIBULK1:1','source_mm':source,'via_bank_mm':sites,'via_diameter_mm':.65,'drill_mm':.3,'route_outline_width_mm':3,'native_DRC_required':True,'qualification':'Short geometric plane bridge only; ripple-current/ESL/plating qualification remains open.'},indent=2)+'\n');print('Bulk input via bank',sites)
