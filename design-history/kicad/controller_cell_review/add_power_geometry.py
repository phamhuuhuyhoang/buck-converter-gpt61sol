"""Local copper envelopes and shielding for the isolated trial; not ampacity qualified."""
from pathlib import Path
import pcbnew as p
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));fps={f.GetReference():f for f in b.GetFootprints()};nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()}
def mm(x):return p.FromMM(x)
def zone(net,points,layer,priority=0):
 z=p.ZONE(b);z.SetZoneName('CELL '+net+' '+b.GetLayerName(layer)+' '+str(len(list(b.Zones()))));z.SetNet(nets[net]);z.SetLayer(layer);z.SetAssignedPriority(priority);z.SetLocalClearance(mm(.25));z.SetMinThickness(mm(.2));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetIslandRemovalMode(p.ISLAND_REMOVAL_MODE_ALWAYS);z.SetCornerSmoothingType(2);z.SetCornerRadius(mm(.35));o=z.Outline();o.NewOutline()
 for x,y in points:o.Append(mm(x),mm(y))
 b.Add(z)
def envelope(net,refs):
 pts=[]
 for ref in refs:
  for a in fps[ref].Pads():
   if a.GetNetname()!=net or not a.GetLayerSet().Contains(p.F_Cu):continue
   bb=a.GetBoundingBox();x1,x2=p.ToMM(bb.GetX())-.4,p.ToMM(bb.GetRight())+.4;y1,y2=p.ToMM(bb.GetY())-.4,p.ToMM(bb.GetBottom())+.4;pts.extend([(x1,y1),(x1,y2),(x2,y1),(x2,y2)])
 points=sorted(set(pts))
 def cross(a,z,c):return(z[0]-a[0])*(c[1]-a[1])-(z[1]-a[1])*(c[0]-a[0])
 lo=[];hi=[]
 for q in points:
  while len(lo)>=2 and cross(lo[-2],lo[-1],q)<=0:lo.pop()
  lo.append(q)
 for q in reversed(points):
  while len(hi)>=2 and cross(hi[-2],hi[-1],q)<=0:hi.pop()
  hi.append(q)
 return lo[:-1]+hi[:-1]
for n in [1,2]:
 refs=['QH'+str(n),'QLA'+str(n),'QLB'+str(n)]
 zone('SW'+str(n),envelope('SW'+str(n),refs),p.F_Cu,20)
 cin=['CIN'+str(n)]+['CIN'+str(100+(n-1)*3+j)for j in [1,2,3]]
 zone('VIN_PROTECTED',envelope('VIN_PROTECTED',['QH'+str(n)]+cin),p.F_Cu,10)
 zone('PGND',envelope('PGND',['QLA'+str(n),'QLB'+str(n)]),p.F_Cu,5)
for l in [p.In1_Cu,p.In5_Cu]:zone('PGND',[(.75,.75),(79.25,.75),(79.25,59.25),(.75,59.25)],l)
zone('VIN_PROTECTED',[(.75,.75),(79.25,.75),(79.25,59.25),(.75,59.25)],p.In2_Cu)
zone('AGND',[(33,9),(47,9),(47,24.4),(33,24.4)],p.F_Cu,5)
for z in b.Zones():z.UnFill()
b.BuildConnectivity();p.ZONE_FILLER(b).Fill(b.Zones());p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b);print('Local power envelopes and return/shield planes added')
