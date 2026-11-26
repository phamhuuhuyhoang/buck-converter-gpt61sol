"""Local obstacle-aware completion of actual KiCad unconnected-item pairs.
Uses all eight copper layers; geometric proposals require fresh nativeDRC, never a signoff.
"""
from pathlib import Path
from array import array
import pcbnew as p,json,math,heapq,itertools,sys
R=Path(__file__).resolve().parent;b=p.LoadBoard(str(R/'controller_cell.kicad_pcb'));drc=json.loads((R/'drc.json').read_text())
S=.025;W=3201;H=2401;N=W*H;layers=[p.F_Cu,p.In1_Cu,p.In2_Cu,p.In3_Cu,p.In4_Cu,p.In5_Cu,p.In6_Cu,p.B_Cu];occ=[array('h',[0])*N for _ in layers];vocc=array('h',[0])*N;clear=.19;tw=.65
nets={n.GetNetname():n for n in b.GetNetInfo().NetsByNetcode().values()if n.GetNetname()};items={};existingvia={}
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def pt(v):return p.ToMM(v.x),p.ToMM(v.y)
def grid(a):return round(a[0]/S),round(a[1]/S)
def world(g):return g[0]*S,g[1]*S
def stamp(A,i,n):
 old=A[i]
 if old==0 or old==n:A[i]=n
 else:A[i]=-1
def box(A,x1,y1,x2,y2,n):
 for y in range(max(0,math.ceil(y1/S)),min(H-1,math.floor(y2/S))+1):
  for x in range(max(0,math.ceil(x1/S)),min(W-1,math.floor(x2/S))+1):stamp(A,y*W+x,n)
def disk(A,a,r,n):
 x,y=a
 for gy in range(max(0,math.ceil((y-r)/S)),min(H-1,math.floor((y+r)/S))+1):
  dx=math.sqrt(max(0,r*r-(gy*S-y)**2));box(A,x-dx,gy*S-.00001,x+dx,gy*S+.00001,n)
def line(A,a,z,r,n):
 steps=max(1,math.ceil(math.dist(a,z)/(S*.8)))
 for i in range(steps+1):disk(A,(a[0]+(z[0]-a[0])*i/steps,a[1]+(z[1]-a[1])*i/steps),r,n)
for f in b.GetFootprints():
 for a in f.Pads():
  items[a.m_Uuid.AsString()]=a
  if not any(a.GetLayerSet().Contains(l)for l in layers):continue
  n=a.GetNetCode()or -1;bb=a.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=x1+p.ToMM(bb.GetWidth()),y1+p.ToMM(bb.GetHeight());c=pt(a.GetPosition());circle=a.GetShape()==p.PAD_SHAPE_CIRCLE
  for i,l in enumerate(layers):
   if not a.GetLayerSet().Contains(l):continue
   if circle:disk(occ[i],c,(x2-x1)/2+clear+tw/2,n)
   else:box(occ[i],x1-clear-tw/2,y1-clear-tw/2,x2+clear+tw/2,y2+clear+tw/2,n)
  if a.GetAttribute()==p.PAD_ATTRIB_SMD:box(vocc,x1-.65,y1-.65,x2+.65,y2+.65,-1)
  else:
   disk(vocc,c,max(x2-x1,y2-y1)/2+.65,n);dr=p.ToMM(a.GetDrillSize().x)/2
   if dr:disk(vocc,c,dr+.4,-1)
for t in b.GetTracks():
 items[t.m_Uuid.AsString()]=t;n=t.GetNetCode()or -1
 if isinstance(t,p.PCB_VIA):
  a=pt(t.GetPosition());r=p.ToMM(t.GetWidth(p.F_Cu))/2;existingvia[grid(a)]=(n,{i for i,l in enumerate(layers)if t.GetLayerSet().Contains(l)})
  for i,A in enumerate(occ):
   if t.GetLayerSet().Contains(layers[i]):disk(A,a,r+clear+tw/2,n)
  disk(vocc,a,r+.65,n);disk(vocc,a,p.ToMM(t.GetDrill())/2+.4,-1)
 elif isinstance(t,p.PCB_ARC):
  bb=t.GetBoundingBox();x1,y1=p.ToMM(bb.GetX()),p.ToMM(bb.GetY());x2,y2=p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom());box(occ[layers.index(t.GetLayer())],x1-clear-tw/2,y1-clear-tw/2,x2+clear+tw/2,y2+clear+tw/2,n);box(vocc,x1-.65,y1-.65,x2+.65,y2+.65,n)
 else:
  a,z=pt(t.GetStart()),pt(t.GetEnd());r=p.ToMM(t.GetWidth())/2
  if t.GetLayer()in layers:line(occ[layers.index(t.GetLayer())],a,z,r+clear+tw/2,n)
  line(vocc,a,z,r+.65,n)
# Native fill clears signal routing; power-island continuity must be verified afterward.
for z in b.Zones():
 if True:continue # Native zone fill handles signal clearances; collector continuity remains a qualification hold.
 n=z.GetNetCode();bb=z.GetBoundingBox();box(occ[0],p.ToMM(bb.GetX())-.3,p.ToMM(bb.GetY())-.3,p.ToMM(bb.GetRight())+.3,p.ToMM(bb.GetBottom())+.3,n)
def free(l,x,y,n):return 6<x<W-6 and 6<y<H-6 and occ[l][y*W+x]in [0,n]
def viaok(x,y,n):return 6<x<W-6 and 6<y<H-6 and ((existingvia.get((x,y))or(0,set()))[0]==n or vocc[y*W+x]in [0,n])
def objlayers(o):
 if isinstance(o,p.PAD):return[i for i,l in enumerate(layers)if o.GetLayerSet().Contains(l)]
 if isinstance(o,p.PCB_VIA):return[i for i,l in enumerate(layers)if o.GetLayerSet().Contains(l)]
 return[layers.index(o.GetLayer())]if o.GetLayer()in layers else[]
def seg(net,a,z,l):
 if math.dist(a,z)<1e-6:return
 t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(p.FromMM(tw));t.SetLayer(layers[l]);t.SetNet(net);b.Add(t);line(occ[l],a,z,tw+clear,net.GetNetCode());line(vocc,a,z,tw/2+.65,net.GetNetCode())
def via(net,a):
 g=grid(a);n=net.GetNetCode()
 if (existingvia.get(g)or(0,set()))[0]==n:return
 v=p.PCB_VIA(b);v.SetPosition(xy(*a));v.SetWidth(p.FromMM(.8));v.SetDrill(p.FromMM(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(net);v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v);existingvia[g]=(n,set(range(len(layers))))
 for A in occ:disk(A,a,.4+clear+tw/2,n)
 disk(vocc,a,1.0,n);disk(vocc,a,.55,-1)
