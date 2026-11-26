raise SystemExit("Historical initial-placement generator retired: it predates the through-via-only layout. Use the versioned native PCB; see design-history/08-conventional-vias/conventional_vias.md.")
"""Native eight-layer PCB review layout; explicit provisional power copper and locked critical routes."""
from pathlib import Path
import pcbnew as p,xml.etree.ElementTree as E,json,math,re
R=Path(__file__).resolve().parent;LIB=Path('/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints');b=p.BOARD();b.SetCopperLayerCount(8)
def xy(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def mm(x):return p.FromMM(x)
b.GetDesignSettings().SetBoardThickness(mm(2))
e=E.parse(R/'buck_integrated.net').getroot();parts=e.findall('./components/comp');nets={};pn={}
for q in e.findall('./nets/net'):
 n=q.attrib['name'];z=p.NETINFO_ITEM(b,n);b.Add(z);nets[n]=z
 for node in q.findall('node'):pn[(node.attrib['ref'],node.attrib['pin'])]=n
root=json.loads((R/'design_map.json').read_text())['root_uuid']
placements={}
def at(r,x,y,a=0,back=False):placements[r]=(x,y,a,back)
# Six stages: each controller serves the opposing top/bottom pair in its column.
for n in range(1,7):
 col=(n-1)//2;x=44+55*col;bottom=n%2==0
 def put(r,dx,y,a=0,back=False):at(r,x-dx if bottom else x+dx,140-y if bottom else y,(180+a if bottom else a),back)
 put('QH'+str(n),0,64);put('QLA'+str(n),-9,64);put('QLB'+str(n),-9,56.5)
 put('L'+str(n),0,42)
 put('RSA'+str(n),21,47,90);put('RSB'+str(n),21,35,90)
 for k,dx,y,a in [('RGH',-4,68,0),('RGOFFH',1,68,0),('RHPD',7,71,0),('RGLA',-15,66,0),('RGOFFLA',-20,66,0),('RLPDA',-15,69,0),('RGLB',-15,58.5,0),('RGOFFLB',-20,58.5,0),('RLPDB',-15,55.5,0)]:put(k+str(n),dx,y,a)
 put('CBOOT'+str(n),7,68.5,0);put('DBOOT'+str(n),13,69,0)
 for j in range(4):put(('CIN'+str(100+(n-1)*3+j)if j else'CIN'+str(n)),10+4*j,64,90)
 at('CIBULK'+str(n),x+21 if bottom else x+31,95 if bottom else 45)
 put('RVS'+str(n),26,31.5,0)
 put('RCS'+str(n),26,52,0)
# 48 output caps, bank at each long edge. Symmetric rows; pin1 left when viewed from top.
for j in range(48):at('COUT'+str(j+1),27+13*(j%12),[9,22,118,131][j//12])
for ic in range(1,4):
 x=44+55*(ic-1);at('U'+str(ic),x,70,0,True)
 for r,dx,dy,a in [('RRT',-7,1,90),('CRES',-7,5,90),('CVDDA',-7,-4,90),('CVCCA',0,-6,0),('CVCCB',0,6,0),('CVCCX',7,0,90),('CVIN',7,-9,0)]:at(r+str(ic),x+dx,70+dy,a,True)
 for k,n in enumerate([ic*2-1,ic*2]):
  at('CCS'+str(n),x+12,61 if k==0 else 79.5,0,True);at('RPG'+str(n),x+18,58 if k==0 else 81,0,True)
at('RFBV1',182,19,0,True)
# Quiet common analog network placed next to primary controller; Kelvin star between planes.
for r,x,y,a in [('RFBT1',60,56,0),('RFBB1',65,56,0),('RCOMP1',53,80,0),('CCOMP1',63,86,0),('CHF1',53,84,0),('CSS1',63,91,0),('RAG1',182,39,0)]:at(r,x,y,a,True)
# Digital circuitry, back of board; leaves power-stage tops free for cooling/mechanical review.
for r,x,y,a in [('X1',23,102,0),('U10',43,102,0),('U11',62,102,0),('U12',81,102,0),('U13',114,111.5,0),('U14',17,87,0),('U15',23,94,0),('U16',130,102,0),('JCTRL1',184,68,0),('RPOR1',18,91,0),('CPOR1',13,94,0),('RRUN1',130,91,0),('RRUNPD1',136,91,0),('RFAULT1',130,95,0),('RFAULTPD1',136,95,0),('RENPD1',123,88,0)]:at(r,x,y,a,True)
for i,r in enumerate(['X1','U10','U11','U12','U13','U14','U15','U16']):at('CDEC'+r,22+i*16,110,0,True)
at('CDECU15',108,111,0,True)
# Bias corner on back; sourceVIN_RAW is low-current prototype auxiliary input only.
for r,x,y,a in [('U20',20,37,0),('LAUX1',27,37,0),('U21',34,45,0),('CAUXIN1',15,35,0),('CAUXHF1',17,40,0),('CAUXVCC1',21,43,0),('RAUXRT1',16,44,0),('CAUXBOOT1',23,40,0),('CAUXOUT1',29,44,90),('CAUXOUT2',29,50,90),('RAUXTOP1',27,32,0),('RAUXBOT1',21,32,0),('RAUXPG1',15,48,0),('CLDOIN1',35,40,0),('CLDOOUT1',39,45,90)]:at(r,x-3,y+16,a,True)
# LDO and caps use the unobstructed left-center corridor.
at('U21',21,68,0,True);at('CLDOIN1',17,70,90,True);at('CLDOOUT1',18,76,90,True);at('RAUXRT1',10,48,0,True);at('RAUXPG1',17,62,0,True);at('CAUXBOOT1',18,57,0,True)
for r,x,y in [('JIN1',9,62),('JIN2',9,80),('JOUTP1',189,11),('JOUTN1',189,29),('JOUTP2',189,129),('JOUTN2',189,111),('JAUX1',8,36),('JAUX2',8,41)]:at(r,x,y)
assert len(placements)==len(parts),(len(placements),len(parts),set(c.attrib['ref']for c in parts)-placements.keys())
fps={};pads={};manifest=[]
for c in parts:
 r=c.attrib['ref'];lib,name=c.findtext('footprint').split(':');path=R/'Review.pretty'if lib=='Review'else LIB/(lib+'.pretty');f=p.FootprintLoad(str(path),name);assert f is not None,(r,lib,name)
 f.SetFPID(p.LIB_ID(lib,name));f.SetReference(r);f.SetValue(c.findtext('value'));f.SetPath(p.KIID_PATH('/'+root+c.find('sheetpath').attrib['tstamps']+c.findtext('tstamps')));b.Add(f)
 x,y,a,back=placements[r];f.SetPosition(xy(x,y));f.SetOrientationDegrees(a)
 if back:f.Flip(xy(x,y),p.FLIP_DIRECTION_LEFT_RIGHT)
 f.Reference().SetVisible(True);f.Reference().SetLayer(p.B_Fab if back else p.F_Fab);f.Reference().SetTextSize(xy(1,1));f.Reference().SetTextThickness(mm(.12));f.Reference().SetPosition(xy(x,y-3.5 if r.startswith('Q')else y-1.8));f.Value().SetVisible(False)
 # Keep symbols/footprints traceable without changing the physical shape of approved libraries.
 for field in c.findall('./fields/field'):
  if field.attrib['name']=='MPN':f.SetField('MPN',field.text or'TBD');f.GetField('MPN').SetVisible(False)
 for a in f.Pads():
  num=a.GetNumber()
  if not num:continue
  n=pn.get((r,num))
  if n:a.SetNet(nets[n])
  else:
   # Explicit schematic no-connect pins receive isolated named PCB nets, never a ground substitution.
   n='unconnected-('+r+'-Pad'+num+')'
   if n not in nets:z=p.NETINFO_ITEM(b,n);b.Add(z);nets[n]=z
   a.SetNet(nets[n])
  pads.setdefault((r,num),[]).append(a)
 fps[r]=f;manifest.append(dict(ref=r,footprint=lib+':'+name,x_mm=x,y_mm=y,rotation_deg=f.GetOrientationDegrees(),side='B'if back else'F',schematic_path=f.GetPath().AsString()))
# Geometrically closed native outline.
for a,z in [((0,0),(200,0)),((200,0),(200,140)),((200,140),(0,140)),((0,140),(0,0))]:
 s=p.PCB_SHAPE(b);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(xy(*a));s.SetEnd(xy(*z));s.SetLayer(p.Edge_Cuts);s.SetWidth(mm(.05));b.Add(s)
for i,(x,y)in enumerate([(8,8),(8,132),(194,53),(194,70)]):
 f=p.FootprintLoad(str(LIB/'MountingHole.pretty'),'MountingHole_3.2mm_M3');f.SetReference('MH'+str(i+1));f.SetExcludedFromBOM(True);f.SetPosition(xy(x,y));b.Add(f);f.Reference().SetVisible(False)
def pt(r,n):
 v=pads[(r,str(n))][0].GetPosition();return p.ToMM(v.x),p.ToMM(v.y)
def track(n,points,w=.25,l=p.F_Cu,locked=False):
 for a,z in zip(points,points[1:]):
  if math.dist(a,z)<1e-6:continue
  t=p.PCB_TRACK(b);t.SetStart(xy(*a));t.SetEnd(xy(*z));t.SetWidth(mm(w));t.SetLayer(l);t.SetNet(nets[n]);t.SetLocked(locked);b.Add(t)
def via(n,x,y,d=.3,diam=.65):
 v=p.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetWidth(mm(diam));v.SetDrill(mm(d));v.SetViaType(p.VIATYPE_THROUGH);v.SetLayerPair(p.F_Cu,p.B_Cu);v.SetNet(nets[n]);v.SetLocked(True);b.Add(v)
def zone(n,points,l,priority=0,clear=.25):
 z=p.ZONE(b);z.SetLayer(l);z.SetNet(nets[n]);z.SetLocalClearance(mm(clear));z.SetPadConnection(p.ZONE_CONNECTION_FULL);z.SetAssignedPriority(priority);z.SetMinThickness(mm(.2));o=z.Outline();o.NewOutline()
 for x,y in points:o.Append(mm(x),mm(y))
 b.Add(z);return z
def rectzone(n,x1,y1,x2,y2,l,priority=0):return zone(n,[(x1,y1),(x2,y1),(x2,y2),(x1,y2)],l,priority)
# Continuous quiet return layers. Power nets have broad collectors, not skinny autorouter connections.
for l in [p.In1_Cu,p.In5_Cu]:rectzone('PGND',.75,.75,199.25,139.25,l)
rectzone('VIN_PROTECTED',2,51,185,89,p.In2_Cu)
rectzone('VOUT',18,.75,198,28,p.F_Cu);rectzone('VOUT',18,112,198,139.25,p.F_Cu)
zone('VOUT',[(18,.75),(198,.75),(198,139.25),(18,139.25),(18,112),(178,112),(178,28),(18,28)],p.In4_Cu)
# Quiet signal return has a single realRAG1 tie to power return.
rectzone('AGND',30,58,175,86,p.In6_Cu)
# Local power copper, repeated per phase. Gate/source islands remain outside same-net zones.
for n in range(1,7):
 x=44+55*((n-1)//2);bot=n%2==0
 def yy(y):return 140-y if bot else y
 def xx(dx):return x-dx if bot else x+dx
 def poly(points):return[((x-dx if bot else x+dx),yy(y))for dx,y in points]
 # Switch islands join high-side sources, paired low-side drains and one inductor tab.
 zone('SW'+str(n),poly([(-6,54),(-1.3,54),(-1.3,65.2),(-6,65.2)]),p.F_Cu,2)
 # Direct wide neck into through-hole tab; avoid entire gatepad4 atY62.905.
 a=pt('L'+str(n),1);track('SW'+str(n),[a,(xx(-6),yy(48)),(xx(-6),yy(56)),(xx(-4),yy(56))],3,p.F_Cu,True)
 # Inductor output terminal to series shunts; broad after-shunt copper reaches capacitor collector.
 a=pt('L'+str(n),2);z=pt('RSA'+str(n),1);n1=pn[('RSA'+str(n),'1')];track(n1,[a,(a[0],yy(54.5)),(xx(21),yy(54.5)),z],3,p.F_Cu,True)
 a=pt('RSA'+str(n),2);z=pt('RSB'+str(n),1);track(pn[('RSA'+str(n),'2')],[a,z],4,p.F_Cu,True)
 a=pt('RSB'+str(n),2);track('VOUT',[a,(a[0],yy(26))],4,p.F_Cu,True)
 # VIN power plate to HS drain with external vias kept clear of gatepad4.
 for k in [5,6,7,8]:
  a=pt('QH'+str(n),k);track('VIN_PROTECTED',[a,(xx(6), a[1])],.6,p.F_Cu,True)
 for vx in [xx(4.8),xx(5.8)]:
  for y in [62.5,63.5,64.5]:via('VIN_PROTECTED',vx,yy(y),.4,.8)
 # Source pins route to GND via banks; gate4 is kept separate.
 for r in ['QLA'+str(n),'QLB'+str(n)]:
  for k in [1,2,3]:
   a=pt(r,k);zy=(60 if r.startswith('QLA')else 52)+1.2*(k-1);z=(xx(-13.87),yy(zy));track('PGND',[a,z],.65,p.F_Cu,True);via('PGND',*z,.35,.75)
 # Local MLCC:short power via pair at each pad, later reviewed against the filled plane.
 for j in range(4):
  r=('CIN'+str(100+(n-1)*3+j)if j else'CIN'+str(n))
  for k in [1,2]:
   a=pt(r,k);net=pn[(r,str(k))];z=(a[0],a[1]+((-1 if bot else 1)*(1.4 if k==1 else -1.4)));track(net,[a,z],.8,p.F_Cu,True);via(net,*z,.35,.75)
# Stitch controller EPs with offset internal vias; tent/fill requirements remain open.
for ic in range(1,4):
 x,y,_,_=placements['U'+str(ic)]
 for dx in [-.6,.6]:
  for dy in [-.6,.6]:via('PGND',x+dx,y+dy,.2,.45)
track('VOUT',[pt('RFBV1',1),(182.825,18.5),pt('JOUTP1',1)],.25,p.B_Cu,True)
track('PGND',[pt('RAG1',2),(181.175,29),pt('JOUTN1',1)],.25,p.B_Cu,True)
for n in range(1,7):
 track('VOUT',[pt('RVS'+str(n),1),pt('RSB'+str(n),2)],.25,p.F_Cu,True)
 track('CS'+str(n)+'_KELVIN',[pt('RCS'+str(n),1),pt('RSA'+str(n),1)],.25,p.F_Cu,True)
# Visible review notes, no production legend.
for s,x,y,size,layer in [('2kW / 6.25V - LAYOUT REVIEW ONLY',100,3,1.2,p.F_SilkS),('NOT FOR FAB / ENERGIZING',100,137,1.2,p.F_SilkS),('PROTECTED INPUT',10,52,1,p.F_SilkS),('VOUT+',189,3,.9,p.F_SilkS),('RETURN',188,39,.9,p.F_SilkS),('VOUT+',188,137,.9,p.F_SilkS),('RETURN',188,101,.9,p.F_SilkS),('VIN_RAW: AUX ONLY',22,29,.9,p.B_SilkS)]:
 t=p.PCB_TEXT(b);t.SetText(s);t.SetTextSize(xy(size,size));t.SetTextThickness(mm(.15));t.SetPosition(xy(x,y));t.SetLayer(layer);t.SetMirrored(layer==p.B_SilkS);b.Add(t)
b.BuildConnectivity();p.SaveBoard(str(R/'buck_integrated.kicad_pcb'),b)
project=json.loads((R/'buck_integrated.kicad_pro').read_text());project.update({'board':{'design_settings':{'rules':{'min_clearance':.15,'min_track_width':.15,'min_via_diameter':.45,'min_through_hole_diameter':.2,'min_copper_edge_clearance':.5,'min_hole_clearance':.25}}},'net_settings':{'classes':[{'name':'Default','clearance':.15,'track_width':.25,'via_diameter':.65,'via_drill':.3,'microvia_diameter':.3,'microvia_drill':.1,'diff_pair_width':.2,'diff_pair_gap':.2,'diff_pair_via_gap':.25,'bus_width':12,'line_style':0,'pcb_color':'rgba(0,0,0,0)','schematic_color':'rgba(0,0,0,0)','wire_width':6}],'meta':{'version':4}},'meta':{'filename':'buck_integrated.kicad_pro','version':1}})
(R/'buck_integrated.kicad_pro').write_text(json.dumps(project,indent=2)+'\n')
(R/'placement_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PCB:',len(fps),'electrical footprints;',len(list(b.GetTracks())),'power/escape segments+vias;',len(list(b.Zones())),'zones')
p.ExportSpecctraDSN(b,str(R/'route_input.dsn'))
