"""Isolated two-phase layout trial. Original full schematic remains authoritative.
Build only this trial file; never overwrite the integrated board.
"""
from pathlib import Path
import pcbnew as p,xml.etree.ElementTree as E,json,math
R=Path(__file__).resolve().parent;S=R.parent/'layout_review';A=R.parents[2]/'design-history/09-controller-cell-rework/results';A.mkdir(parents=True,exist_ok=True)
b=p.BOARD();b.SetCopperLayerCount(8);b.GetDesignSettings().SetBoardThickness(p.FromMM(2))
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def mm(x):return p.FromMM(x)
e=E.parse(S/'buck_integrated.net').getroot();parts={c.attrib['ref']:c for c in e.findall('./components/comp')};pn={};nets={}
for n in e.findall('./nets/net'):
 name=n.attrib['name'];z=p.NETINFO_ITEM(b,name);b.Add(z);nets[name]=z
 for a in n.findall('node'):pn[(a.attrib['ref'],a.attrib['pin'])]=name
at={}
def put(r,x,y,ang=0,back=False):at[r]=(x,y,ang,back)
put('U1',40,28)
# Both channels on the same side of the controller, with short turn-on/turn-off fanouts.
for n,sgn in [(1,1),(2,-1)]:
 def place(ref,x,y,ang=0,back=False):put(ref+str(n),40+sgn*x,28+y,ang if sgn==1 else 180-ang,back)
 place('QH',10,0 if n==1 else 3.5)
 for k,y in [('A',8),('B',15.5)]:place('QL'+k,10,y+3)
 place('RGH',4.4,3.0,180,True);place('RGOFFH',8.5,-1.5,0,True);put('RHPD'+str(n),40+sgn*7.23,28+(0 if n==1 else 3.5)+(1.3 if n==1 else -1.3),90 if n==1 else 270,True)
 for k,y in [('A',11),('B',18.5)]:
  place('RGL'+k,4.5,y+3);place('RGOFFL'+k,3.5,y+5.6);put('RLPD'+k+str(n),40+sgn*7.23,28+y+(1.3 if n==1 else-1.3),90 if n==1 else 270,True)
 place('CBOOT',4.5,6.5,90,True);place('DBOOT',11,7,90,True)
 # Sense filter placeholders in the quiet upper region, not power-current terminations.
 place('RCS',12,-8);place('CCS',9,-8)
# Correct reference pattern for four ceramics per phase; all use existing exact footprint proposals.
for n,sgn in [(1,1),(2,-1)]:
 for j in range(4):
  ref='CIN'+str(n)if j==0 else'CIN'+str(100+(n-1)*3+j)
  put(ref,40+sgn*(16+4*j),28 if n==1 else 31.5,90)
for ref,x,y,a in [('CVCCA1',42.3,36,0),('CVCCB1',37.7,36,180),('CVCCX1',52,15,0),('CVIN1',52,17,0),('CVDDA1',38,18,90),('RRT1',35,22,90),('CRES1',43,18,90),('RFBT1',46,19,0),('RFBB1',46,16.5,0),('RCOMP1',49,10,0),('CCOMP1',55,10,0),('CHF1',46,13,0),('CSS1',32,14,0)]:put(ref,x,y,a)
put('RAG1',40,28,0,True)
fps={};manifest=[];LIB=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints')
for ref,(x,y,ang,back)in at.items():
 print('place',ref,flush=True)
 c=parts[ref];lib,name=c.findtext('footprint').split(':');f=p.FootprintLoad(str(S/'Review.pretty'if lib=='Review'else LIB/(lib+'.pretty')),name);b.Add(f);f.SetReference(ref);f.SetValue(c.findtext('value'));f.SetFPID(p.LIB_ID(lib,name));f.SetPosition(xy(x,y));f.SetOrientationDegrees(ang)
 if back:f.Flip(xy(x,y),p.FLIP_DIRECTION_LEFT_RIGHT)
 for a in f.Pads():
  if a.GetNumber():a.SetNet(nets[pn[(ref,a.GetNumber())]])
 if lib=='Review':
  model=p.FP_3DMODEL();model.m_Filename='${KIPRJMOD}/../layout_review/Review.3dshapes/'+name+'.wrl';f.Models().append(model)
 f.Reference().SetLayer(p.B_Fab if back else p.F_Fab);f.Reference().SetTextSize(xy(.8,.8));f.Reference().SetTextThickness(mm(.12));f.Reference().SetPosition(xy(x,y-1.5));f.Value().SetVisible(False);fps[ref]=f;manifest.append({'ref':ref,'x':x,'y':y,'rotation':ang,'side':'B'if back else'F'})
def pad(ref,num):return next(a for a in fps[ref].Pads()if a.GetNumber()==str(num))
def pt(a):return[p.ToMM(a.x),p.ToMM(a.y)]
def track(net,points,w=.65,layer=p.F_Cu,lock=False):
 for a,z in zip(points,points[1:]):
  if math.dist(a,z)<1e-6:continue
  t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(mm(w));t.SetLayer(layer);t.SetNet(nets[net]);t.SetLocked(lock);b.Add(t)
def via(net,x,y,diam=.6):
 v=p.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(mm(diam));v.SetDrill(mm(.3));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(nets[net]);v.SetIsFree(True);v.SetFrontTentingMode(p.TENTING_MODE_TENTED);v.SetBackTentingMode(p.TENTING_MODE_TENTED);v.SetFillingMode(p.FILLING_MODE_NOT_FILLED);v.SetCappingMode(p.CAPPING_MODE_NOT_CAPPED);b.Add(v)
print('Pads ready',flush=True)
# The high-side pull-down also returns locally behind its MOSFET.
for n,sgn in [(1,1),(2,-1)]:
 for num,net in [(1,'GH'+str(n)),(2,'SW'+str(n))]:
  a=pt(pad('RHPD'+str(n),num).GetPosition());end=[40+sgn*6.1,a[1]];track(net,[a,end],.65,p.B_Cu);via(net,*end)
  track(net,[pt(pad('QH'+str(n),4 if num==1 else 3).GetPosition()),end],.65)
# Pull-downs sit behind their own MOSFET source/gate, not across drain copper.
for n,sgn in [(1,1),(2,-1)]:
 for kind in ['A','B']:
  ref='RLPD'+kind+str(n);qref='QL'+kind+str(n)
  for num,net in [(1,'GL'+str(n)+kind),(2,'PGND')]:
   a=pt(pad(ref,num).GetPosition());end=[40+sgn*6,a[1]];track(net,[a,end],.65,p.B_Cu);via(net,*end,.6 if num==1 else .8)
   target=pt(pad(qref,4 if num==1 else 3).GetPosition());track(net,[target,end],.65)
  for num in [1,2]:
   a=pt(pad(qref,num).GetPosition());end=[40+sgn*6,a[1]];track('PGND',[a,end],.65);via('PGND',*end,.8)
# Each local MLCC return goes directly to the adjacent ground plane.
for n in [1,2]:
 for j in range(4):
  ref='CIN'+str(n)if j==0 else'CIN'+str(100+(n-1)*3+j)
  a=pt(pad(ref,2).GetPosition());stem=[a[0],a[1]-1.525];track('PGND',[a,stem],.65)
  for dx in [-.55,.55]:end=[stem[0]+dx,stem[1]];track('PGND',[stem,end],.65);via('PGND',*end,.8)
  if j:
   a=pt(pad(ref,1).GetPosition());stem=[a[0],a[1]+1.525];track('VIN_PROTECTED',[a,stem],.65)
   for dx in [-.55,.55]:end=[stem[0]+dx,stem[1]];track('VIN_PROTECTED',[stem,end],.65);via('VIN_PROTECTED',*end,.8)
for num,net in [(1,'VIN_PROTECTED'),(2,'PGND')]:
 a=pt(pad('CVIN1',num).GetPosition());end=[a[0],a[1]+1.5];track(net,[a,end],.25);via(net,*end)
# Fine-pitch necks diverge before expanding to the 0.65mm trunk width.
fan=[]
for num in [8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23]:
 a=pad('U1',num);x,y=pt(a.GetPosition());cx,cy=40,28;dx,dy=x-cx,y-cy
 if abs(dx)>abs(dy):
  neck=[cx+math.copysign(3.25,dx),y];end=[cx+math.copysign(4.3,dx),cy+2*dy-1.75]
 else:neck=[x,cy+3.25];end=[cx+dx*1.6,cy+5.1]
 track(a.GetNetname(),[[x,y],neck,end],.20);fan.append({'pin':num,'net':a.GetNetname(),'end':end,'neck_width_mm':.20,'trunk_width_mm':.65})
print('Fanout ready',flush=True)
# Quiet-signal through-via ring; leave the lower driver sector free.
for num in [1,2,3,4,5,6,25,26,27,28,29,30,31,32,34,35,36,37,38,40]:
 a=pad('U1',num);x,y=pt(a.GetPosition());dx,dy=x-40,y-28
 if abs(dx)>abs(dy):neck=[40+math.copysign(3.55,dx),y];end=[40+math.copysign(5.0,dx),28+dy*1.6]
 else:neck=[x,28-3.55];end=[40+dx*1.6,23.0]
 track(a.GetNetname(),[[x,y],neck,end],.2);via(a.GetNetname(),*end)
# Off-pad conventional escapes keep LOL accessible without forcing a wide trace between adjacent lead fanouts.
for num,x in [(19,42.8),(12,37.2)]:
 a=pad('U1',num);net=a.GetNetname();track(net,[[x,33.1],[x,34.2]],.20);via(net,x,34.2)
# Four conventional corner thermal vias, outside component solder lands.
for dx in [-1.95,1.95]:
 for dy in [-1.95,1.95]:
  track('PGND',[[40+math.copysign(1.35,dx),28+math.copysign(1.35,dy)],[40+dx,28+dy]],.65);via('PGND',40+dx,28+dy)
# Explicit local analog-return interface: RAG1 is directly behind the IC rather than at an output terminal.
via('AGND',40.25,23.7);track('AGND',[pt(pad('U1',35).GetPosition()),[40.25,23.7]],.25);track('AGND',[[40.25,23.7],pt(pad('RAG1',1).GetPosition())],.4,p.B_Cu);track('PGND',[pt(pad('RAG1',2).GetPosition()),[38.05,26.05]],.4,p.B_Cu)
for a,z in [((0,0),(80,0)),((80,0),(80,60)),((80,60),(0,60)),((0,60),(0,0))]:
 q=p.PCB_SHAPE(b);q.SetShape(p.SHAPE_T_SEGMENT);q.SetStart(xy(*a));q.SetEnd(xy(*z));q.SetLayer(p.Edge_Cuts);q.SetWidth(mm(.05));b.Add(q)
for text,x,y in [('CONTROLLER CELL TRIAL - NOT A STANDALONE CONVERTER',40,3),('Gate / return routing study; full-system integration pending',40,56)]:
 t=p.PCB_TEXT(b);t.SetText(text);t.SetTextSize(xy(.8,.8));t.SetTextThickness(mm(.12));t.SetLayer(p.F_SilkS);t.SetPosition(xy(x,y));b.Add(t)
print('Saving board',flush=True)
p.SaveBoard(str(R/'controller_cell.kicad_pcb'),b)
proj=json.loads((S/'buck_integrated.kicad_pro').read_text());proj['meta']['filename']='controller_cell.kicad_pro';(R/'controller_cell.kicad_pro').write_text(json.dumps(proj,indent=2)+'\n');(R/'controller_cell.kicad_dru').write_text((S/'buck_integrated.kicad_dru').read_text())
(R/'fp-lib-table').write_text((S/'fp-lib-table').read_text().replace('${KIPRJMOD}/Review.pretty','${KIPRJMOD}/../layout_review/Review.pretty'))
(R/'placement.json').write_text(json.dumps(manifest,indent=2)+'\n');(R/'fanout.json').write_text(json.dumps(fan,indent=2)+'\n');print('Placed',len(fps),'footprints; trial fanouts',len(fan))
